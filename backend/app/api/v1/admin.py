from fastapi import APIRouter, Depends, BackgroundTasks
from sqlalchemy.orm import Session

from app.api.deps import get_current_admin
from app.core.database import get_db
from app.models.models import User, EmailLog, ModelVersion, MarketHoliday
from app.services.analysis_service import run_full_market_analysis
from app.services.report_service import build_daily_report, send_report_to_subscribed_users
from app.tasks.prediction_evaluation import evaluate_due_predictions

router = APIRouter(prefix="/admin", tags=["admin"])


def _run_analysis_job(db: Session):
    results = run_full_market_analysis(db)
    if results:
        report = build_daily_report(db, results)
        send_report_to_subscribed_users(db, report)
    evaluate_due_predictions(db)


@router.post("/run-analysis")
def trigger_analysis(background_tasks: BackgroundTasks, db: Session = Depends(get_db), admin: User = Depends(get_current_admin)):
    background_tasks.add_task(_run_analysis_job, db)
    return {"message": "Analysis job started in background"}


@router.get("/users")
def list_users(db: Session = Depends(get_db), admin: User = Depends(get_current_admin)):
    users = db.query(User).all()
    return [{"id": u.id, "email": u.email, "is_active": u.is_active, "is_verified": u.is_verified, "created_at": u.created_at} for u in users]


@router.get("/email-logs")
def email_logs(db: Session = Depends(get_db), admin: User = Depends(get_current_admin), limit: int = 100):
    logs = db.query(EmailLog).order_by(EmailLog.sent_at.desc()).limit(limit).all()
    return [{"recipient": l.recipient, "subject": l.subject, "status": l.status, "sent_at": l.sent_at, "error": l.error_message} for l in logs]


@router.get("/model-performance")
def model_performance(db: Session = Depends(get_db), admin: User = Depends(get_current_admin)):
    versions = db.query(ModelVersion).order_by(ModelVersion.trained_at.desc()).all()
    return [{
        "version": v.version, "trained_at": v.trained_at, "accuracy_30d": v.accuracy_30d,
        "accuracy_90d": v.accuracy_90d, "directional_accuracy": v.directional_accuracy,
        "is_active": v.is_active,
    } for v in versions]


@router.get("/market-holidays")
def list_holidays(db: Session = Depends(get_db), admin: User = Depends(get_current_admin)):
    holidays = db.query(MarketHoliday).order_by(MarketHoliday.date).all()
    return [{"date": h.date.isoformat(), "description": h.description, "exchange": h.exchange} for h in holidays]


@router.post("/market-holidays")
def add_holiday(date: str, description: str, db: Session = Depends(get_db), admin: User = Depends(get_current_admin)):
    from datetime import datetime
    h = MarketHoliday(date=datetime.strptime(date, "%Y-%m-%d").date(), description=description)
    db.add(h)
    db.commit()
    return {"message": "Holiday added"}
