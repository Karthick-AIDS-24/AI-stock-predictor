from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from slowapi import Limiter, _rate_limit_exceeded_handler
from slowapi.util import get_remote_address
from slowapi.errors import RateLimitExceeded

from app.core.config import settings
from app.core.database import Base, engine, SessionLocal
from app.api.v1 import auth, market, stocks, predictions, watchlist, reports, admin
from app.models.models import User
from app.services.market_calendar import seed_default_holidays
from app.services.analysis_service import sync_universe
from app.scheduler import start_scheduler

limiter = Limiter(key_func=get_remote_address)


def _ensure_bootstrap_admin(db):
    """No admin exists on a fresh deploy, and there's no shell access to grant
    one by hand — so promote the earliest-registered user automatically.
    Idempotent no-op once any admin exists."""
    if db.query(User).filter(User.is_admin == True).first():  # noqa: E712
        return
    earliest = db.query(User).order_by(User.created_at.asc()).first()
    if earliest:
        earliest.is_admin = True
        db.commit()


@asynccontextmanager
async def lifespan(app: FastAPI):
    Base.metadata.create_all(bind=engine)
    db = SessionLocal()
    try:
        seed_default_holidays(db)
        sync_universe(db)
        _ensure_bootstrap_admin(db)
    finally:
        db.close()
    scheduler = start_scheduler()
    yield
    scheduler.shutdown()


app = FastAPI(title=settings.APP_NAME, lifespan=lifespan)
app.state.limiter = limiter
app.add_exception_handler(RateLimitExceeded, _rate_limit_exceeded_handler)

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.CORS_ORIGINS,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

API_PREFIX = "/api/v1"
app.include_router(auth.router, prefix=API_PREFIX)
app.include_router(market.router, prefix=API_PREFIX)
app.include_router(stocks.router, prefix=API_PREFIX)
app.include_router(predictions.router, prefix=API_PREFIX)
app.include_router(watchlist.router, prefix=API_PREFIX)
app.include_router(reports.router, prefix=API_PREFIX)
app.include_router(admin.router, prefix=API_PREFIX)


@app.get("/health")
def health():
    return {"status": "ok", "app": settings.APP_NAME}
