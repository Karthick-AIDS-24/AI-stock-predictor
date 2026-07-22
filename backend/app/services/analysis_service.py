"""Core orchestration: pulls live data -> indicators -> ML ensemble ->
decision engine -> persists Prediction rows. Used both by the on-demand
API (`/admin/run-analysis`, stock detail) and the scheduled daily job."""
from __future__ import annotations

from datetime import date, datetime, timedelta

import pandas as pd
from loguru import logger
from sqlalchemy.orm import Session

from app.ml.ensemble import PredictionEnsemble
from app.ml.features import build_features, latest_feature_row
from app.models.models import (
    Stock, HistoricalPrice, DailyMarketData, TechnicalIndicatorRecord,
    Prediction, News, SentimentAnalysis,
)
from app.sentiment.analyzer import aggregate_sentiment
from app.services.market_data_provider import get_provider
from app.services.decision_engine import evaluate
from app.services.stock_universe import get_universe, INDICES
from app.technical.indicators import compute_all_indicators, technical_signal, technical_summary_text

_ensemble_cache: PredictionEnsemble | None = None


def _get_ensemble() -> PredictionEnsemble | None:
    global _ensemble_cache
    if _ensemble_cache is None:
        _ensemble_cache = PredictionEnsemble.load_latest()
        if _ensemble_cache is None:
            logger.warning("No trained ensemble found — run ml-service/training/train.py first")
    return _ensemble_cache


def ensure_stock(db: Session, symbol: str, yahoo_symbol: str, company_name: str, sector: str) -> Stock:
    stock = db.query(Stock).filter(Stock.symbol == symbol).first()
    if not stock:
        stock = Stock(symbol=symbol, yahoo_symbol=yahoo_symbol, company_name=company_name, sector=sector)
        db.add(stock)
        db.commit()
        db.refresh(stock)
    return stock


def sync_universe(db: Session):
    for s in get_universe():
        ensure_stock(db, s["symbol"], s["yahoo_symbol"], s["company_name"], s["sector"])


def analyze_stock(db: Session, stock: Stock, index_context: dict) -> dict | None:
    provider = get_provider()
    try:
        price_df = provider.get_history(stock.yahoo_symbol, period="1y", interval="1d")
    except Exception as e:
        logger.error(f"History fetch failed for {stock.symbol}: {e}")
        return None
    if len(price_df) < 60:
        logger.warning(f"Insufficient history for {stock.symbol}")
        return None
    price_df["date"] = pd.to_datetime(price_df["date"]).dt.date

    try:
        news = provider.get_news(stock.yahoo_symbol, limit=8)
    except Exception:
        news = []
    sentiment = aggregate_sentiment(news)

    feat = build_features(
        price_df,
        nifty_return_1d=index_context.get("nifty_return_1d", 0.0),
        banknifty_return_1d=index_context.get("banknifty_return_1d", 0.0),
        sector_return_1d=index_context.get("sector_return_1d", 0.0),
        india_vix=index_context.get("india_vix", 15.0),
        sentiment_score=sentiment["sentiment_score"],
    )
    latest_row_df = latest_feature_row(feat)
    if latest_row_df is None:
        logger.warning(f"No valid feature row for {stock.symbol} (insufficient warm-up history)")
        return None
    latest_row = latest_row_df.iloc[0]
    current_price = float(latest_row["close"])

    sig = technical_signal(latest_row)
    summary_text = technical_summary_text(latest_row, sig)

    ensemble = _get_ensemble()
    if ensemble is None:
        return None
    pred = ensemble.predict(latest_row_df, current_price)
    decision = evaluate(pred, latest_row, sentiment["sentiment_score"], sig)

    today = price_df["date"].iloc[-1]
    target_date = _next_trading_day(today)

    # Re-running analysis for a stock already covered today (manual admin
    # trigger, then the scheduled job) should replace that day's call, not
    # pile up duplicate rows that make "latest prediction" queries ambiguous.
    existing = db.query(Prediction).filter(
        Prediction.stock_id == stock.id, Prediction.prediction_date == today
    ).first()
    if existing:
        db.delete(existing)
        db.flush()

    prediction = Prediction(
        stock_id=stock.id,
        prediction_date=today,
        target_date=target_date,
        direction=pred.direction,
        predicted_price_low=pred.predicted_price_low,
        predicted_price_high=pred.predicted_price_high,
        expected_pct_move=pred.expected_pct_move,
        confidence=pred.confidence,
        model_breakdown=pred.model_breakdown,
        action=decision.action,
        reasons=decision.reasons,
        positive_factors=decision.positive_factors,
        negative_factors=decision.negative_factors,
        risk_level=decision.risk_level,
        risk_factors=decision.risk_factors,
        sentiment_score=sentiment["sentiment_score"],
        model_version="ensemble_v1",
    )
    db.add(prediction)
    db.commit()
    db.refresh(prediction)

    return {
        "stock": stock,
        "current_price": current_price,
        "pct_change": float(latest_row.get("return_1d", 0) * 100),
        "volume": float(latest_row.get("volume", 0)),
        "relative_volume": float(latest_row.get("relative_volume") or 0),
        "technical_signal": sig,
        "technical_summary": summary_text,
        "sentiment": sentiment,
        "prediction": prediction,
        "decision": decision,
        "ai_explanation": decision.ai_explanation,
    }


def _next_trading_day(d: date) -> date:
    nd = d + timedelta(days=1)
    while nd.weekday() >= 5:
        nd += timedelta(days=1)
    return nd


def run_full_market_analysis(db: Session) -> list[dict]:
    """Runs the full pipeline for every stock in the universe. This is the
    core job invoked by the 4:35-4:55 PM IST scheduled step and by
    POST /admin/run-analysis."""
    sync_universe(db)
    provider = get_provider()

    index_context = {}
    try:
        nifty = provider.get_index_quote("NIFTY50")
        index_context["nifty_return_1d"] = nifty["pct_change"] / 100
    except Exception as e:
        logger.error(f"NIFTY fetch failed: {e}")
        index_context["nifty_return_1d"] = 0.0
    try:
        banknifty = provider.get_index_quote("BANKNIFTY")
        index_context["banknifty_return_1d"] = banknifty["pct_change"] / 100
    except Exception as e:
        logger.error(f"BANKNIFTY fetch failed: {e}")
        index_context["banknifty_return_1d"] = 0.0
    try:
        vix = provider.get_index_quote("INDIAVIX")
        index_context["india_vix"] = vix["current_price"]
    except Exception:
        index_context["india_vix"] = 15.0
    index_context["sector_return_1d"] = index_context["nifty_return_1d"]

    stocks = db.query(Stock).filter(Stock.is_active == True).all()  # noqa: E712
    results = []
    for stock in stocks:
        res = analyze_stock(db, stock, index_context)
        if res:
            results.append(res)
    logger.info(f"Analysis complete for {len(results)}/{len(stocks)} stocks")
    return results
