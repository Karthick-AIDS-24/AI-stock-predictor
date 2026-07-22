"""
Daily automated workflow, scheduled in IST, skipping non-trading days
(weekends + market_holidays table):

  15:35 IST -> data collection window opens (handled inline inside the job)
  16:35 IST -> AI analysis + predictions
  17:00 IST -> email report dispatch + web dashboard report cached

Everything runs as a single pipeline job at ANALYSIS trigger time since the
live provider fetch (yfinance) is fast enough to combine collection +
analysis in one pass; the times below still mirror the spec's staged
workflow for clarity and for future staged/parallel execution.
"""
from __future__ import annotations

from apscheduler.schedulers.background import BackgroundScheduler
from apscheduler.triggers.cron import CronTrigger
from loguru import logger
import pytz

from app.core.config import settings
from app.core.database import SessionLocal
from app.services.market_calendar import is_trading_day
from app.services.analysis_service import run_full_market_analysis
from app.services.report_service import build_daily_report, send_report_to_subscribed_users
from app.tasks.prediction_evaluation import evaluate_due_predictions

IST = pytz.timezone(settings.TIMEZONE)


def daily_pipeline_job():
    db = SessionLocal()
    try:
        if not is_trading_day(db):
            logger.info("Not a trading day — skipping daily pipeline")
            return
        logger.info("Starting daily market analysis pipeline")
        results = run_full_market_analysis(db)
        if not results:
            logger.warning("No analysis results produced — skipping report generation")
            return
        report = build_daily_report(db, results)
        send_report_to_subscribed_users(db, report)
        evaluate_due_predictions(db)
        logger.info("Daily pipeline complete")
    except Exception:
        logger.exception("Daily pipeline failed")
    finally:
        db.close()


def start_scheduler() -> BackgroundScheduler:
    scheduler = BackgroundScheduler(timezone=IST)
    hour, minute = map(int, settings.REPORT_SEND_TIME.split(":"))
    scheduler.add_job(
        daily_pipeline_job,
        trigger=CronTrigger(day_of_week="mon-fri", hour=hour, minute=minute, timezone=IST),
        id="daily_pipeline",
        replace_existing=True,
    )
    scheduler.start()
    logger.info(f"Scheduler started: daily pipeline runs {settings.REPORT_SEND_TIME} IST on trading days")
    return scheduler
