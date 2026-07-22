from datetime import date, datetime
from typing import Optional, List, Any

from pydantic import BaseModel, EmailStr, Field


class UserRegister(BaseModel):
    email: EmailStr
    password: str = Field(min_length=8)
    full_name: Optional[str] = None


class UserLogin(BaseModel):
    email: EmailStr
    password: str


class ForgotPassword(BaseModel):
    email: EmailStr


class ResetPassword(BaseModel):
    token: str
    new_password: str = Field(min_length=8)


class TokenResponse(BaseModel):
    access_token: str
    token_type: str = "bearer"


class UserOut(BaseModel):
    id: str
    email: str
    full_name: Optional[str]
    is_verified: bool
    is_admin: bool

    class Config:
        from_attributes = True


class UserPreferenceUpdate(BaseModel):
    risk_profile: Optional[str] = None
    daily_email_enabled: Optional[bool] = None
    report_delivery_time: Optional[str] = None
    preferred_market: Optional[str] = None
    preferred_sectors: Optional[List[str]] = None
    min_confidence_level: Optional[float] = None


class WatchlistAdd(BaseModel):
    symbol: str


class StockQuote(BaseModel):
    symbol: str
    company_name: Optional[str] = None
    sector: Optional[str] = None
    current_price: float
    open: Optional[float] = None
    high: Optional[float] = None
    low: Optional[float] = None
    prev_close: Optional[float] = None
    change: float
    pct_change: float
    volume: float
    avg_volume_20d: Optional[float] = None
    relative_volume: Optional[float] = None
    market_cap: Optional[float] = None
    pe_ratio: Optional[float] = None
    week52_high: Optional[float] = None
    week52_low: Optional[float] = None
    rsi_14: Optional[float] = None
    macd_signal: Optional[str] = None
    ai_direction: Optional[str] = None
    ai_confidence: Optional[float] = None
    recommendation: Optional[str] = None


class PredictionOut(BaseModel):
    symbol: str
    prediction_date: date
    target_date: date
    direction: str
    predicted_price_low: float
    predicted_price_high: float
    expected_pct_move: float
    confidence: float
    action: str
    reasons: List[str]
    positive_factors: List[str]
    negative_factors: List[str]
    risk_level: str
    risk_factors: List[str]
    ai_explanation: str
    model_breakdown: Any
    sentiment_score: Optional[float]


class GainerLoserOut(BaseModel):
    rank: int
    symbol: str
    company_name: Optional[str]
    price: float
    pct_change: float
    volume: float
    relative_volume: Optional[float]
    sector: Optional[str]
    reason: str
    ai_direction: str
    ai_confidence: float
    recommendation: str
    risk_level: Optional[str] = None
    support_level: Optional[float] = None
    resistance_level: Optional[float] = None
