from datetime import date

from jinja2 import Environment, FileSystemLoader
from sqlalchemy.orm import Session
import os

from app.models.models import DailyReport, User, UserPreference
from app.services.email_service import send_daily_report_email
from app.services.market_data_provider import get_provider

_env = Environment(loader=FileSystemLoader(os.path.join(os.path.dirname(__file__), "..", "templates")))


def build_daily_report(db: Session, analysis_results: list[dict]) -> DailyReport:
    provider = get_provider()
    try:
        nifty = provider.get_index_quote("NIFTY50")
        nifty_change = nifty["pct_change"]
    except Exception:
        nifty_change = 0.0
    try:
        sensex = provider.get_index_quote("SENSEX")
        sensex_change = sensex["pct_change"]
    except Exception:
        sensex_change = 0.0

    sorted_by_change = sorted(analysis_results, key=lambda r: r["pct_change"], reverse=True)
    gainers = sorted_by_change[:10]
    losers = sorted_by_change[-10:][::-1]

    def to_row(r):
        return {
            "symbol": r["stock"].symbol,
            "price": round(r["current_price"], 2),
            "pct_change": round(r["pct_change"], 2),
            "volume": r["volume"],
            "ai_direction": r["prediction"].direction,
            "ai_confidence": r["prediction"].confidence,
            "recommendation": r["prediction"].action,
        }

    top_gainers = [to_row(r) for r in gainers]
    top_losers = [to_row(r) for r in losers]

    opportunities = [r for r in analysis_results if r["prediction"].action == "BUY" and r["prediction"].confidence >= 70]
    opportunities.sort(key=lambda r: r["prediction"].confidence, reverse=True)
    ai_opportunities = [{
        "symbol": r["stock"].symbol,
        "ai_confidence": r["prediction"].confidence,
        "reason": r["decision"].reasons[0] if r["decision"].reasons else "",
    } for r in opportunities[:10]]

    risk_alerts = [r for r in analysis_results if r["decision"].risk_level == "High" or (r["prediction"].action == "SELL" and r["prediction"].confidence >= 70)]
    risk_alerts_out = [{
        "symbol": r["stock"].symbol,
        "risk_level": r["decision"].risk_level,
        "reason": r["decision"].risk_factors[0] if r["decision"].risk_factors else "",
    } for r in risk_alerts[:10]]

    watchlist_out = [{
        "symbol": r["stock"].symbol,
        "close": round(r["current_price"], 2),
        "direction": r["prediction"].direction,
        "range_low": r["prediction"].predicted_price_low,
        "range_high": r["prediction"].predicted_price_high,
        "confidence": r["prediction"].confidence,
        "recommendation": r["prediction"].action,
    } for r in sorted(analysis_results, key=lambda r: r["prediction"].confidence, reverse=True)[:15]]

    overall_sentiment = "Bullish" if nifty_change > 0.3 else "Bearish" if nifty_change < -0.3 else "Neutral"

    report_date = date.today()
    template = _env.get_template("daily_report.html")
    html_content = template.render(
        report_date=report_date.isoformat(),
        nifty_change_pct=round(nifty_change, 2),
        sensex_change_pct=round(sensex_change, 2),
        market_sentiment=overall_sentiment,
        top_gainers=top_gainers,
        top_losers=top_losers,
        ai_opportunities=ai_opportunities,
        risk_alerts=risk_alerts_out,
        tomorrow_watchlist=watchlist_out,
    )

    report = DailyReport(
        report_date=report_date,
        nifty_change_pct=nifty_change,
        sensex_change_pct=sensex_change,
        market_sentiment=overall_sentiment,
        top_gainers=top_gainers,
        top_losers=top_losers,
        ai_opportunities=ai_opportunities,
        risk_alerts=risk_alerts_out,
        tomorrow_watchlist=watchlist_out,
        html_content=html_content,
    )
    db.add(report)
    db.commit()
    db.refresh(report)
    return report


def send_report_to_subscribed_users(db: Session, report: DailyReport):
    from app.models.models import EmailLog
    users = (
        db.query(User)
        .join(UserPreference, UserPreference.user_id == User.id)
        .filter(User.is_active == True, User.is_verified == True, UserPreference.daily_email_enabled == True)  # noqa: E712
        .all()
    )
    for user in users:
        success, error = send_daily_report_email(user.email, report.html_content, report.report_date.isoformat())
        db.add(EmailLog(
            user_id=user.id, report_id=report.id, recipient=user.email,
            subject=f"StockPulse AI - Daily Market Report - {report.report_date}",
            status="sent" if success else "failed", error_message=error,
        ))
    db.commit()
