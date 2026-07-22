from pydantic_settings import BaseSettings
from typing import List


class Settings(BaseSettings):
    APP_NAME: str = "StockPulse AI"
    ENV: str = "development"
    DEBUG: bool = True

    DATABASE_URL: str = "postgresql+psycopg2://marketmind:marketmind@localhost:5432/marketmind"
    REDIS_URL: str = "redis://localhost:6379/0"

    JWT_SECRET_KEY: str = "CHANGE_ME_IN_PRODUCTION"
    JWT_ALGORITHM: str = "HS256"
    ACCESS_TOKEN_EXPIRE_MINUTES: int = 60 * 24
    REFRESH_TOKEN_EXPIRE_DAYS: int = 30

    SMTP_HOST: str = "smtp.gmail.com"
    SMTP_PORT: int = 587
    SMTP_USER: str = ""
    SMTP_PASSWORD: str = ""
    EMAIL_FROM: str = "StockPulse AI <no-reply@stockpulse.ai>"

    TIMEZONE: str = "Asia/Kolkata"
    MARKET_CLOSE_TIME: str = "15:30"
    DATA_COLLECTION_START: str = "15:35"
    DATA_COLLECTION_END: str = "16:15"
    ANALYSIS_START: str = "16:35"
    ANALYSIS_END: str = "16:55"
    REPORT_SEND_TIME: str = "17:00"

    DATA_PROVIDER: str = "yfinance"

    CORS_ORIGINS: List[str] = ["http://localhost:3000"]

    MIN_CONFIDENCE_FOR_ACTION: float = 60.0

    class Config:
        env_file = ".env"
        case_sensitive = True


settings = Settings()
