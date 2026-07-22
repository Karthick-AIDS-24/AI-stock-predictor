# StockPulse AI

AI-powered stock market analysis and next-day prediction platform for the Indian market (NSE/BSE, NIFTY 50/100/500, Bank NIFTY, sectoral indices). Analyzes data after market close, predicts the next trading day's likely direction, generates BUY/SELL/HOLD calls with explanations, tracks its own accuracy, and emails a daily report.

**Not financial advice. No guaranteed returns.** Every prediction ships with a confidence score, supporting reasons, risk factors, and this disclaimer.

## What's real vs. what's next

This build is wired to **live data** — no hardcoded/demo stock rows anywhere in the UI or API. `backend/app/services/market_data_provider.py` pulls real NSE/BSE quotes and history via Yahoo Finance (`yfinance`, free, no API key, ~15-20 min delayed). Swap in a paid low-latency feed (Zerodha Kite Connect, Upstox, Twelve Data) later by implementing the same `MarketDataProvider` interface — nothing else in the codebase changes.

Implemented now (Phases 1–11 from the spec):
- JWT auth: register, email verification, login, forgot/reset password, user preferences, watchlist
- Live market data service (pluggable provider), NSE trading-day/holiday calendar
- Full technical analysis engine (SMA/EMA/RSI/MACD/Bollinger/ATR/ADX/Stochastic/OBV/VWAP/pivots)
- ML ensemble (RandomForest + XGBoost + LightGBM) with a real training pipeline on pooled NIFTY 50 history
- Explainable BUY/SELL/HOLD decision engine (reasons, positive/negative factors, risk level)
- News + VADER sentiment analysis
- Stock screener, gainers/losers, stock detail with candlestick data, watchlist
- Prediction tracking + accuracy dashboard (30d/90d, MAE/RMSE, directional accuracy)
- Daily HTML email report + APScheduler job at 17:00 IST on trading days only
- Admin endpoints (users, email logs, model performance, holiday management, manual analysis trigger)
- Dark-themed Next.js dashboard: overview, screener, stock detail, watchlist, auth

Not yet built (call these out explicitly before considering this "done"):
- Celery/Celery Beat worker split (the scheduler currently runs in-process via APScheduler — fine for a single instance, not for horizontal scaling)
- LSTM/temporal model in the ensemble (RF+XGBoost+LightGBM only for now)
- Admin panel **frontend** UI (the APIs exist; no admin screens in Next.js yet)
- Alembic migrations (tables are created via `Base.metadata.create_all` on startup — fine for dev, add Alembic before any schema change in production)
- CI/CD (GitHub Actions)
- Portfolio simulation UI, historical prediction-accuracy charts in the dashboard (API exists, chart UI doesn't yet)

## Running locally

1. Copy `.env.example` to `.env` and fill in `JWT_SECRET_KEY` and SMTP credentials (email sending silently no-ops if left blank — everything else still works).
2. `docker compose up --build`
3. Backend: http://localhost:8000/docs (Swagger). Frontend: http://localhost:3000
4. On first boot the backend seeds the NIFTY 50 stock universe and 2026 NSE holiday calendar automatically, but **no predictions exist until a model is trained**:

```bash
docker compose exec backend python -m ml-service.training.train
```

This pulls 2 years of real history for all 50 stocks from Yahoo Finance, trains the ensemble, and saves it to `backend/trained_models/`. Then trigger a manual analysis run as an admin (`POST /api/v1/admin/run-analysis`, requires an admin user — set `is_admin=true` directly in the `users` table for your first admin) or just wait for the 17:00 IST scheduled job on the next trading day.

## Project layout

```
marketmind-ai/
├── backend/        FastAPI app (auth, market data, technical analysis, ML, decision engine, scheduler)
├── ml-service/      Training entrypoint for the prediction ensemble
├── frontend/        Next.js dashboard
├── database/        (reserved for SQL seed/migration scripts)
└── docker-compose.yml
```
