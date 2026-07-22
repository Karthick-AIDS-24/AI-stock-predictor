import smtplib
from email.mime.multipart import MIMEMultipart
from email.mime.text import MIMEText

from jinja2 import Environment, FileSystemLoader
from loguru import logger

from app.core.config import settings
import os

_env = Environment(loader=FileSystemLoader(os.path.join(os.path.dirname(__file__), "..", "templates")))


def _send(to_email: str, subject: str, html_body: str) -> tuple[bool, str | None]:
    if not settings.SMTP_USER or not settings.SMTP_PASSWORD:
        logger.warning(f"SMTP not configured; skipping send to {to_email} (subject: {subject})")
        return False, "SMTP not configured"
    msg = MIMEMultipart("alternative")
    msg["Subject"] = subject
    msg["From"] = settings.EMAIL_FROM
    msg["To"] = to_email
    msg.attach(MIMEText(html_body, "html"))
    try:
        with smtplib.SMTP(settings.SMTP_HOST, settings.SMTP_PORT) as server:
            server.starttls()
            server.login(settings.SMTP_USER, settings.SMTP_PASSWORD)
            server.sendmail(settings.EMAIL_FROM, to_email, msg.as_string())
        return True, None
    except Exception as e:
        logger.error(f"Email send failed to {to_email}: {e}")
        return False, str(e)


def send_verification_email(to_email: str, token: str):
    url = f"http://localhost:3000/verify-email?token={token}"
    html = f"""<h2>Welcome to StockPulse AI</h2>
    <p>Please verify your email by clicking the link below:</p>
    <p><a href="{url}">Verify Email</a></p>"""
    return _send(to_email, "StockPulse AI - Verify Your Email", html)


def send_password_reset_email(to_email: str, token: str):
    url = f"http://localhost:3000/reset-password?token={token}"
    html = f"""<h2>Password Reset Requested</h2>
    <p>Click the link below to reset your password (valid for 1 hour):</p>
    <p><a href="{url}">Reset Password</a></p>"""
    return _send(to_email, "StockPulse AI - Password Reset", html)


def send_daily_report_email(to_email: str, report_html: str, report_date: str):
    subject = f"StockPulse AI - Daily Market Report - {report_date}"
    return _send(to_email, subject, report_html)
