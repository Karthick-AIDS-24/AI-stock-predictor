from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from app.api.deps import get_current_user
from app.core.database import get_db
from app.models.models import Stock, Prediction, PredictionResult, User

router = APIRouter(prefix="/predictions", tags=["predictions"])


@router.get("/tomorrow")
def tomorrow_predictions(db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    latest_date_row = db.query(Prediction.prediction_date).order_by(Prediction.prediction_date.desc()).first()
    if not latest_date_row:
        return []
    latest_date = latest_date_row[0]
    preds = db.query(Prediction).filter(Prediction.prediction_date == latest_date).all()
    stocks = {s.id: s for s in db.query(Stock).all()}
    return [
        {
            "symbol": stocks[p.stock_id].symbol,
            "company_name": stocks[p.stock_id].company_name,
            "direction": p.direction,
            "confidence": p.confidence,
            "action": p.action,
            "predicted_price_low": p.predicted_price_low,
            "predicted_price_high": p.predicted_price_high,
            "expected_pct_move": p.expected_pct_move,
            "target_date": p.target_date.isoformat(),
            "reasons": p.reasons,
            "risk_level": p.risk_level,
        }
        for p in preds if p.stock_id in stocks
    ]


@router.get("/{symbol}")
def prediction_history(symbol: str, db: Session = Depends(get_db), user: User = Depends(get_current_user), limit: int = 30):
    stock = db.query(Stock).filter(Stock.symbol == symbol.upper()).first()
    if not stock:
        raise HTTPException(status_code=404, detail="Stock not found")
    preds = (
        db.query(Prediction)
        .filter(Prediction.stock_id == stock.id)
        .order_by(Prediction.prediction_date.desc(), Prediction.created_at.desc())
        .limit(limit)
        .all()
    )
    out = []
    for p in preds:
        result = db.query(PredictionResult).filter(PredictionResult.prediction_id == p.id).first()
        out.append({
            "prediction_date": p.prediction_date.isoformat(),
            "target_date": p.target_date.isoformat(),
            "direction": p.direction,
            "confidence": p.confidence,
            "action": p.action,
            "predicted_price_low": p.predicted_price_low,
            "predicted_price_high": p.predicted_price_high,
            "actual_close": result.actual_close if result else None,
            "direction_correct": result.direction_correct if result else None,
        })
    return out


@router.get("/accuracy/dashboard")
def accuracy_dashboard(db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    from datetime import date, timedelta
    from sqlalchemy import func

    def accuracy_for_window(days: int):
        cutoff = date.today() - timedelta(days=days)
        rows = (
            db.query(PredictionResult)
            .join(Prediction, Prediction.id == PredictionResult.prediction_id)
            .filter(Prediction.prediction_date >= cutoff)
            .all()
        )
        if not rows:
            return {"accuracy": None, "sample_size": 0, "mae": None, "rmse": None}
        correct = sum(1 for r in rows if r.direction_correct)
        errors = [abs(r.error_pct) for r in rows if r.error_pct is not None]
        mae = sum(errors) / len(errors) if errors else None
        rmse = (sum(e ** 2 for e in errors) / len(errors)) ** 0.5 if errors else None
        return {
            "accuracy": round(correct / len(rows) * 100, 1),
            "sample_size": len(rows),
            "mae": round(mae, 3) if mae is not None else None,
            "rmse": round(rmse, 3) if rmse is not None else None,
        }

    return {
        "last_30_days": accuracy_for_window(30),
        "last_90_days": accuracy_for_window(90),
    }
