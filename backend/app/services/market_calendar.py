"""NSE trading-day awareness: weekends + configurable holiday table (seeded
from the DB `market_holidays` table, editable by admins)."""
from __future__ import annotations

from datetime import date, datetime
import pytz

from sqlalchemy.orm import Session

from app.core.config import settings
from app.models.models import MarketHoliday

IST = pytz.timezone(settings.TIMEZONE)


def now_ist() -> datetime:
    return datetime.now(IST)


def is_trading_day(db: Session, check_date: date | None = None) -> bool:
    d = check_date or now_ist().date()
    if d.weekday() >= 5:  # Sat/Sun
        return False
    holiday = db.query(MarketHoliday).filter(MarketHoliday.date == d).first()
    return holiday is None


# 2026 NSE trading holidays (seed data — keep in sync via admin panel each year)
DEFAULT_HOLIDAYS_2026 = [
    ("2026-01-26", "Republic Day"),
    ("2026-03-04", "Holi"),
    ("2026-03-21", "Id-Ul-Fitr"),
    ("2026-04-03", "Good Friday"),
    ("2026-04-14", "Dr. Ambedkar Jayanti"),
    ("2026-05-01", "Maharashtra Day"),
    ("2026-08-15", "Independence Day"),
    ("2026-10-02", "Gandhi Jayanti"),
    ("2026-11-09", "Diwali Laxmi Pujan"),
    ("2026-12-25", "Christmas"),
]


def seed_default_holidays(db: Session):
    for date_str, desc in DEFAULT_HOLIDAYS_2026:
        d = datetime.strptime(date_str, "%Y-%m-%d").date()
        exists = db.query(MarketHoliday).filter(MarketHoliday.date == d).first()
        if not exists:
            db.add(MarketHoliday(date=d, description=desc, exchange="NSE"))
    db.commit()
