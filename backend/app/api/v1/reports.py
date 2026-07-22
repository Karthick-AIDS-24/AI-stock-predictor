from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from app.api.deps import get_current_user
from app.core.database import get_db
from app.models.models import DailyReport, User

router = APIRouter(prefix="/reports", tags=["reports"])


@router.get("/daily")
def latest_daily_report(db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    report = db.query(DailyReport).order_by(DailyReport.report_date.desc()).first()
    if not report:
        raise HTTPException(status_code=404, detail="No report generated yet")
    return {
        "report_date": report.report_date.isoformat(),
        "nifty_change_pct": report.nifty_change_pct,
        "sensex_change_pct": report.sensex_change_pct,
        "market_sentiment": report.market_sentiment,
        "top_gainers": report.top_gainers,
        "top_losers": report.top_losers,
        "ai_opportunities": report.ai_opportunities,
        "risk_alerts": report.risk_alerts,
        "tomorrow_watchlist": report.tomorrow_watchlist,
    }
