from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from app.api.deps import get_current_user
from app.core.database import get_db
from app.models.models import Watchlist, Stock, User
from app.schemas.schemas import WatchlistAdd

router = APIRouter(prefix="/watchlist", tags=["watchlist"])


@router.get("")
def get_watchlist(db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    items = db.query(Watchlist).filter(Watchlist.user_id == user.id).all()
    return [{"symbol": i.stock.symbol, "company_name": i.stock.company_name, "added_at": i.added_at} for i in items]


@router.post("")
def add_to_watchlist(payload: WatchlistAdd, db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    stock = db.query(Stock).filter(Stock.symbol == payload.symbol.upper()).first()
    if not stock:
        raise HTTPException(status_code=404, detail="Stock not found")
    existing = db.query(Watchlist).filter(Watchlist.user_id == user.id, Watchlist.stock_id == stock.id).first()
    if existing:
        raise HTTPException(status_code=400, detail="Already in watchlist")
    item = Watchlist(user_id=user.id, stock_id=stock.id)
    db.add(item)
    db.commit()
    return {"message": "Added to watchlist"}


@router.delete("/{symbol}")
def remove_from_watchlist(symbol: str, db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    stock = db.query(Stock).filter(Stock.symbol == symbol.upper()).first()
    if not stock:
        raise HTTPException(status_code=404, detail="Stock not found")
    item = db.query(Watchlist).filter(Watchlist.user_id == user.id, Watchlist.stock_id == stock.id).first()
    if not item:
        raise HTTPException(status_code=404, detail="Not in watchlist")
    db.delete(item)
    db.commit()
    return {"message": "Removed from watchlist"}
