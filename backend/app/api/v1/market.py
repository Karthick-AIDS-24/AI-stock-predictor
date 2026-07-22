from fastapi import APIRouter, Depends, HTTPException
from loguru import logger

from app.api.deps import get_current_user
from app.models.models import User
from app.services.market_data_provider import get_provider
from app.services.stock_universe import INDICES

router = APIRouter(prefix="/market", tags=["market"])


@router.get("/overview")
def market_overview(user: User = Depends(get_current_user)):
    provider = get_provider()
    out = {}
    for key in INDICES:
        try:
            out[key] = provider.get_index_quote(key)
        except Exception as e:
            logger.error(f"Failed to fetch {key}: {e}")
            out[key] = None
    sentiment = "Neutral"
    nifty = out.get("NIFTY50")
    if nifty:
        if nifty["pct_change"] > 0.3:
            sentiment = "Bullish"
        elif nifty["pct_change"] < -0.3:
            sentiment = "Bearish"
    return {"indices": out, "market_sentiment": sentiment}
