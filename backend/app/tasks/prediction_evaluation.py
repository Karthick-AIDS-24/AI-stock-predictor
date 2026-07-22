"""Compares yesterday's predictions to today's actual close price — this is
what feeds the Prediction Accuracy Dashboard and prevents unrealistic
claims about model performance."""
from __future__ import annotations

from datetime import date

from loguru import logger
from sqlalchemy.orm import Session

from app.models.models import Prediction, PredictionResult, Stock
from app.services.market_data_provider import get_provider


def evaluate_due_predictions(db: Session):
    today = date.today()
    due = (
        db.query(Prediction)
        .outerjoin(PredictionResult, PredictionResult.prediction_id == Prediction.id)
        .filter(Prediction.target_date <= today, PredictionResult.id.is_(None))
        .all()
    )
    if not due:
        logger.info("No predictions due for evaluation")
        return

    provider = get_provider()
    stocks = {s.id: s for s in db.query(Stock).all()}
    evaluated = 0
    for pred in due:
        stock = stocks.get(pred.stock_id)
        if not stock:
            continue
        try:
            hist = provider.get_history(stock.yahoo_symbol, period="5d", interval="1d")
        except Exception as e:
            logger.error(f"Could not fetch actuals for {stock.symbol}: {e}")
            continue
        row = hist[hist["date"].dt.date == pred.target_date] if not hist.empty else None
        if row is None or row.empty:
            continue
        actual_close = float(row.iloc[0]["close"])
        prev_close_row = hist[hist["date"].dt.date < pred.target_date]
        if prev_close_row.empty:
            continue
        prev_close = float(prev_close_row.iloc[-1]["close"])
        actual_pct = (actual_close - prev_close) / prev_close * 100
        actual_direction = "UP" if actual_pct > 0.3 else "DOWN" if actual_pct < -0.3 else "SIDEWAYS"
        direction_correct = actual_direction == pred.direction
        error_pct = actual_pct - pred.expected_pct_move

        result = PredictionResult(
            prediction_id=pred.id,
            actual_close=actual_close,
            actual_direction=actual_direction,
            direction_correct=direction_correct,
            error_pct=error_pct,
        )
        db.add(result)
        evaluated += 1

    db.commit()
    logger.info(f"Evaluated {evaluated}/{len(due)} due predictions")
