import enum
import uuid
from datetime import datetime

from sqlalchemy import (
    Column, String, Float, Integer, Boolean, DateTime, Date, ForeignKey,
    Enum, Text, UniqueConstraint, JSON
)
from sqlalchemy.orm import relationship

# Portable "UUID" column: plain String(36) works identically on SQLite
# (used for zero-install local/dev deployment) and PostgreSQL (production),
# unlike sqlalchemy.dialects.postgresql.UUID which only exists on Postgres.
def UUID(as_uuid=False):
    return String(36)

from app.core.database import Base


def gen_uuid():
    return str(uuid.uuid4())


class RiskProfile(str, enum.Enum):
    conservative = "conservative"
    moderate = "moderate"
    aggressive = "aggressive"


class Action(str, enum.Enum):
    BUY = "BUY"
    SELL = "SELL"
    HOLD = "HOLD"


class Direction(str, enum.Enum):
    UP = "UP"
    DOWN = "DOWN"
    SIDEWAYS = "SIDEWAYS"


class User(Base):
    __tablename__ = "users"

    id = Column(UUID(as_uuid=False), primary_key=True, default=gen_uuid)
    email = Column(String(255), unique=True, nullable=False, index=True)
    full_name = Column(String(255))
    hashed_password = Column(String(255), nullable=False)
    is_active = Column(Boolean, default=True)
    is_verified = Column(Boolean, default=False)
    is_admin = Column(Boolean, default=False)
    verification_token = Column(String(255), nullable=True)
    reset_token = Column(String(255), nullable=True)
    reset_token_expires = Column(DateTime, nullable=True)
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

    preferences = relationship("UserPreference", back_populates="user", uselist=False, cascade="all, delete-orphan")
    watchlist_items = relationship("Watchlist", back_populates="user", cascade="all, delete-orphan")


class UserPreference(Base):
    __tablename__ = "user_preferences"

    id = Column(UUID(as_uuid=False), primary_key=True, default=gen_uuid)
    user_id = Column(UUID(as_uuid=False), ForeignKey("users.id"), unique=True, nullable=False)
    risk_profile = Column(Enum(RiskProfile), default=RiskProfile.moderate)
    daily_email_enabled = Column(Boolean, default=True)
    report_delivery_time = Column(String(5), default="17:00")
    preferred_market = Column(String(50), default="NIFTY50")
    preferred_sectors = Column(JSON, default=list)
    min_confidence_level = Column(Float, default=60.0)

    user = relationship("User", back_populates="preferences")


class Stock(Base):
    __tablename__ = "stocks"

    id = Column(UUID(as_uuid=False), primary_key=True, default=gen_uuid)
    symbol = Column(String(30), unique=True, nullable=False, index=True)
    yahoo_symbol = Column(String(30), nullable=False)
    company_name = Column(String(255))
    exchange = Column(String(10), default="NSE")
    sector = Column(String(100))
    industry = Column(String(100))
    index_membership = Column(JSON, default=list)
    is_active = Column(Boolean, default=True)


class HistoricalPrice(Base):
    __tablename__ = "historical_prices"
    __table_args__ = (UniqueConstraint("stock_id", "date", name="uq_hist_stock_date"),)

    id = Column(UUID(as_uuid=False), primary_key=True, default=gen_uuid)
    stock_id = Column(UUID(as_uuid=False), ForeignKey("stocks.id"), nullable=False, index=True)
    date = Column(Date, nullable=False, index=True)
    open = Column(Float)
    high = Column(Float)
    low = Column(Float)
    close = Column(Float)
    volume = Column(Float)


class DailyMarketData(Base):
    __tablename__ = "daily_market_data"
    __table_args__ = (UniqueConstraint("stock_id", "date", name="uq_daily_stock_date"),)

    id = Column(UUID(as_uuid=False), primary_key=True, default=gen_uuid)
    stock_id = Column(UUID(as_uuid=False), ForeignKey("stocks.id"), nullable=False, index=True)
    date = Column(Date, nullable=False, index=True)
    open = Column(Float)
    high = Column(Float)
    low = Column(Float)
    close = Column(Float)
    prev_close = Column(Float)
    change = Column(Float)
    pct_change = Column(Float)
    volume = Column(Float)
    avg_volume_20d = Column(Float)
    relative_volume = Column(Float)
    market_cap = Column(Float)
    pe_ratio = Column(Float)
    week52_high = Column(Float)
    week52_low = Column(Float)


class TechnicalIndicatorRecord(Base):
    __tablename__ = "technical_indicators"
    __table_args__ = (UniqueConstraint("stock_id", "date", name="uq_tech_stock_date"),)

    id = Column(UUID(as_uuid=False), primary_key=True, default=gen_uuid)
    stock_id = Column(UUID(as_uuid=False), ForeignKey("stocks.id"), nullable=False, index=True)
    date = Column(Date, nullable=False, index=True)
    sma_20 = Column(Float)
    sma_50 = Column(Float)
    sma_100 = Column(Float)
    sma_200 = Column(Float)
    ema_9 = Column(Float)
    ema_21 = Column(Float)
    rsi_14 = Column(Float)
    macd = Column(Float)
    macd_signal = Column(Float)
    macd_hist = Column(Float)
    bb_upper = Column(Float)
    bb_middle = Column(Float)
    bb_lower = Column(Float)
    atr_14 = Column(Float)
    adx_14 = Column(Float)
    stoch_k = Column(Float)
    stoch_d = Column(Float)
    obv = Column(Float)
    vwap = Column(Float)
    pivot = Column(Float)
    resistance_1 = Column(Float)
    resistance_2 = Column(Float)
    support_1 = Column(Float)
    support_2 = Column(Float)
    signal = Column(String(20))


class Prediction(Base):
    __tablename__ = "predictions"

    id = Column(UUID(as_uuid=False), primary_key=True, default=gen_uuid)
    stock_id = Column(UUID(as_uuid=False), ForeignKey("stocks.id"), nullable=False, index=True)
    prediction_date = Column(Date, nullable=False, index=True)
    target_date = Column(Date, nullable=False, index=True)
    direction = Column(Enum(Direction), nullable=False)
    predicted_price_low = Column(Float)
    predicted_price_high = Column(Float)
    expected_pct_move = Column(Float)
    confidence = Column(Float)
    model_breakdown = Column(JSON)
    action = Column(Enum(Action))
    reasons = Column(JSON)
    positive_factors = Column(JSON)
    negative_factors = Column(JSON)
    risk_level = Column(String(20))
    risk_factors = Column(JSON)
    sentiment_score = Column(Float)
    model_version = Column(String(50))
    created_at = Column(DateTime, default=datetime.utcnow)

    result = relationship("PredictionResult", back_populates="prediction", uselist=False, cascade="all, delete-orphan")


class PredictionResult(Base):
    __tablename__ = "prediction_results"

    id = Column(UUID(as_uuid=False), primary_key=True, default=gen_uuid)
    prediction_id = Column(UUID(as_uuid=False), ForeignKey("predictions.id"), unique=True, nullable=False)
    actual_close = Column(Float)
    actual_direction = Column(Enum(Direction))
    direction_correct = Column(Boolean)
    error_pct = Column(Float)
    evaluated_at = Column(DateTime)

    prediction = relationship("Prediction", back_populates="result")


class News(Base):
    __tablename__ = "news"

    id = Column(UUID(as_uuid=False), primary_key=True, default=gen_uuid)
    stock_id = Column(UUID(as_uuid=False), ForeignKey("stocks.id"), nullable=True, index=True)
    title = Column(Text)
    summary = Column(Text)
    source = Column(String(255))
    url = Column(Text)
    published_at = Column(DateTime)
    category = Column(String(50))
    created_at = Column(DateTime, default=datetime.utcnow)


class SentimentAnalysis(Base):
    __tablename__ = "sentiment_analysis"

    id = Column(UUID(as_uuid=False), primary_key=True, default=gen_uuid)
    stock_id = Column(UUID(as_uuid=False), ForeignKey("stocks.id"), nullable=True, index=True)
    news_id = Column(UUID(as_uuid=False), ForeignKey("news.id"), nullable=True)
    date = Column(Date, index=True)
    sentiment_score = Column(Float)
    sentiment_label = Column(String(20))
    positive = Column(Float)
    negative = Column(Float)
    neutral = Column(Float)


class Watchlist(Base):
    __tablename__ = "watchlists"
    __table_args__ = (UniqueConstraint("user_id", "stock_id", name="uq_watchlist_user_stock"),)

    id = Column(UUID(as_uuid=False), primary_key=True, default=gen_uuid)
    user_id = Column(UUID(as_uuid=False), ForeignKey("users.id"), nullable=False)
    stock_id = Column(UUID(as_uuid=False), ForeignKey("stocks.id"), nullable=False)
    added_at = Column(DateTime, default=datetime.utcnow)

    user = relationship("User", back_populates="watchlist_items")
    stock = relationship("Stock")


class DailyReport(Base):
    __tablename__ = "daily_reports"

    id = Column(UUID(as_uuid=False), primary_key=True, default=gen_uuid)
    report_date = Column(Date, nullable=False, index=True)
    nifty_change_pct = Column(Float)
    sensex_change_pct = Column(Float)
    market_sentiment = Column(String(20))
    top_gainers = Column(JSON)
    top_losers = Column(JSON)
    ai_opportunities = Column(JSON)
    risk_alerts = Column(JSON)
    tomorrow_watchlist = Column(JSON)
    html_content = Column(Text)
    created_at = Column(DateTime, default=datetime.utcnow)


class EmailLog(Base):
    __tablename__ = "email_logs"

    id = Column(UUID(as_uuid=False), primary_key=True, default=gen_uuid)
    user_id = Column(UUID(as_uuid=False), ForeignKey("users.id"), nullable=True)
    report_id = Column(UUID(as_uuid=False), ForeignKey("daily_reports.id"), nullable=True)
    recipient = Column(String(255))
    subject = Column(String(255))
    status = Column(String(20))
    error_message = Column(Text, nullable=True)
    sent_at = Column(DateTime, default=datetime.utcnow)


class ModelVersion(Base):
    __tablename__ = "model_versions"

    id = Column(UUID(as_uuid=False), primary_key=True, default=gen_uuid)
    version = Column(String(50), unique=True)
    model_type = Column(String(50))
    trained_at = Column(DateTime, default=datetime.utcnow)
    accuracy_30d = Column(Float)
    accuracy_90d = Column(Float)
    directional_accuracy = Column(Float)
    mae = Column(Float)
    rmse = Column(Float)
    precision_score = Column(Float)
    recall_score = Column(Float)
    is_active = Column(Boolean, default=False)
    metadata_json = Column(JSON)


class MarketHoliday(Base):
    __tablename__ = "market_holidays"

    id = Column(UUID(as_uuid=False), primary_key=True, default=gen_uuid)
    date = Column(Date, unique=True, nullable=False)
    description = Column(String(255))
    exchange = Column(String(10), default="NSE")
