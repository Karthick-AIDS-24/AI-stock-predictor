from typing import Optional

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session

from app.api.deps import get_current_user
from app.core.database import get_db
from app.models.models import Stock, Prediction, User
from app.services.market_data_provider import get_provider
from app.services.stock_universe import get_universe
from app.technical.indicators import compute_all_indicators, technical_signal
import pandas as pd

router = APIRouter(prefix="/stocks", tags=["stocks"])


def _latest_prediction(db: Session, stock_id: str) -> Optional[Prediction]:
    return (
        db.query(Prediction)
        .filter(Prediction.stock_id == stock_id)
        .order_by(Prediction.prediction_date.desc(), Prediction.created_at.desc())
        .first()
    )


def _enrich_quote(db: Session, stock: Stock, quote: dict) -> dict:
    pred = _latest_prediction(db, stock.id)
    quote.update({
        "company_name": stock.company_name,
        "sector": stock.sector,
        "ai_direction": pred.direction if pred else None,
        "ai_confidence": pred.confidence if pred else None,
        "recommendation": pred.action if pred else None,
        "ai_reason": (pred.reasons[0] if pred and pred.reasons else None),
        "risk_level": pred.risk_level if pred else None,
    })
    return quote


def _get_enriched_quotes(db: Session) -> list[dict]:
    provider = get_provider()
    stocks = db.query(Stock).filter(Stock.is_active == True).all()  # noqa: E712
    if not stocks:
        return []
    quotes = provider.get_quotes_bulk([s.yahoo_symbol for s in stocks])
    out = []
    for s in stocks:
        q = quotes.get(s.yahoo_symbol)
        if q:
            out.append(_enrich_quote(db, s, q))
    return out


@router.get("")
def list_stocks(db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    return _get_enriched_quotes(db)


@router.get("/screener")
def screener(
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
    sector: Optional[str] = None,
    min_price: Optional[float] = None,
    max_price: Optional[float] = None,
    min_pct_change: Optional[float] = None,
    max_pct_change: Optional[float] = None,
    min_confidence: Optional[float] = None,
    recommendation: Optional[str] = Query(None, description="BUY, SELL, or HOLD"),
):
    quotes = _get_enriched_quotes(db)
    stocks_by_symbol = {q["symbol"]: q for q in quotes}
    sectors_by_symbol = {s.symbol: s.sector for s in db.query(Stock).all()}

    results = []
    for symbol, q in stocks_by_symbol.items():
        if sector and sectors_by_symbol.get(symbol) != sector:
            continue
        if min_price is not None and q["current_price"] < min_price:
            continue
        if max_price is not None and q["current_price"] > max_price:
            continue
        if min_pct_change is not None and q["pct_change"] < min_pct_change:
            continue
        if max_pct_change is not None and q["pct_change"] > max_pct_change:
            continue
        if min_confidence is not None and (q["ai_confidence"] or 0) < min_confidence:
            continue
        if recommendation and q["recommendation"] != recommendation.upper():
            continue
        results.append(q)
    return results


@router.get("/gainers")
def top_gainers(db: Session = Depends(get_db), user: User = Depends(get_current_user), limit: int = 10):
    quotes = _get_enriched_quotes(db)
    ranked = sorted(quotes, key=lambda q: q["pct_change"], reverse=True)[:limit]
    for i, r in enumerate(ranked, 1):
        r["rank"] = i
    return ranked


@router.get("/losers")
def top_losers(db: Session = Depends(get_db), user: User = Depends(get_current_user), limit: int = 10):
    quotes = _get_enriched_quotes(db)
    ranked = sorted(quotes, key=lambda q: q["pct_change"])[:limit]
    for i, r in enumerate(ranked, 1):
        r["rank"] = i
    return ranked


@router.get("/{symbol}")
def stock_detail(symbol: str, db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    stock = db.query(Stock).filter(Stock.symbol == symbol.upper()).first()
    if not stock:
        raise HTTPException(status_code=404, detail="Stock not found")

    provider = get_provider()
    quote = provider.get_quote(stock.yahoo_symbol)
    history = provider.get_history(stock.yahoo_symbol, period="1y", interval="1d")
    history["date"] = pd.to_datetime(history["date"]).dt.date
    indicators = compute_all_indicators(history)
    latest = indicators.iloc[-1]
    sig = technical_signal(latest)

    pred = _latest_prediction(db, stock.id)
    news = provider.get_news(stock.yahoo_symbol, limit=10)

    candles = history.tail(180)[["date", "open", "high", "low", "close", "volume"]].to_dict("records")
    candles = [{**c, "date": c["date"].isoformat()} for c in candles]

    return {
        "symbol": stock.symbol,
        "company_name": stock.company_name,
        "sector": stock.sector,
        "quote": quote,
        "technical_signal": sig,
        "indicators": {
            "rsi_14": round(float(latest["rsi_14"]), 1) if pd.notna(latest["rsi_14"]) else None,
            "macd": round(float(latest["macd"]), 2) if pd.notna(latest["macd"]) else None,
            "macd_signal": round(float(latest["macd_signal"]), 2) if pd.notna(latest["macd_signal"]) else None,
            "sma_20": round(float(latest["sma_20"]), 2) if pd.notna(latest["sma_20"]) else None,
            "sma_50": round(float(latest["sma_50"]), 2) if pd.notna(latest["sma_50"]) else None,
            "sma_200": round(float(latest["sma_200"]), 2) if pd.notna(latest["sma_200"]) else None,
            "bb_upper": round(float(latest["bb_upper"]), 2) if pd.notna(latest["bb_upper"]) else None,
            "bb_lower": round(float(latest["bb_lower"]), 2) if pd.notna(latest["bb_lower"]) else None,
            "atr_14": round(float(latest["atr_14"]), 2) if pd.notna(latest["atr_14"]) else None,
            "adx_14": round(float(latest["adx_14"]), 1) if pd.notna(latest["adx_14"]) else None,
        },
        "candles": candles,
        "news": news,
        "prediction": {
            "direction": pred.direction if pred else None,
            "confidence": pred.confidence if pred else None,
            "action": pred.action if pred else None,
            "predicted_price_low": pred.predicted_price_low if pred else None,
            "predicted_price_high": pred.predicted_price_high if pred else None,
            "reasons": pred.reasons if pred else [],
            "positive_factors": pred.positive_factors if pred else [],
            "negative_factors": pred.negative_factors if pred else [],
            "risk_level": pred.risk_level if pred else None,
            "risk_factors": pred.risk_factors if pred else [],
            "model_breakdown": pred.model_breakdown if pred else None,
            "prediction_date": pred.prediction_date.isoformat() if pred else None,
            "target_date": pred.target_date.isoformat() if pred else None,
        } if pred else None,
    }
