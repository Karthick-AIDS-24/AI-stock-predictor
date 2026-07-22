"""
Pluggable live market data provider.

`MarketDataProvider` is the interface every provider must implement.
`YFinanceProvider` fetches REAL live/delayed NSE & BSE quotes and historical
OHLCV data — no mock data. It talks to Yahoo Finance's public `chart` JSON
endpoint directly over HTTP rather than through the `yfinance` package's
`Ticker`/`download` wrappers: those wrappers additionally hit Yahoo's
`quoteSummary` endpoint, which now requires a signed "crumb" cookie and
returns 401/empty-body errors in a lot of hosting environments. The `chart`
endpoint (which yfinance also ultimately calls for price history) works
without a crumb and exposes everything this app needs — regular price,
OHLCV history, 52-week high/low, company name — from `meta` + the candle
series. News comes from Google News RSS (also crumb-free, no API key).

To switch to a paid low-latency feed (Zerodha Kite Connect, Upstox, Twelve
Data, etc.) later, implement the same `MarketDataProvider` interface and
change `get_provider()` — nothing else in the codebase needs to change.
"""
from __future__ import annotations

import abc
import time
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime
from typing import Optional

import feedparser
import pandas as pd
import requests
from loguru import logger
from tenacity import retry, stop_after_attempt, wait_exponential

from app.core.config import settings
from app.services.stock_universe import INDICES

_HEADERS = {"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36"}
_CHART_URL = "https://query1.finance.yahoo.com/v8/finance/chart/{symbol}"
_NEWS_URL = "https://news.google.com/rss/search"

_RANGE_TO_YF = {
    "5d": "5d", "1mo": "1mo", "3mo": "3mo", "6mo": "6mo",
    "1y": "1y", "2y": "2y", "5y": "5y", "max": "max",
}


class MarketDataProvider(abc.ABC):
    @abc.abstractmethod
    def get_quote(self, yahoo_symbol: str) -> dict:
        ...

    @abc.abstractmethod
    def get_quotes_bulk(self, yahoo_symbols: list[str]) -> dict[str, dict]:
        ...

    @abc.abstractmethod
    def get_history(self, yahoo_symbol: str, period: str = "2y", interval: str = "1d") -> pd.DataFrame:
        ...

    @abc.abstractmethod
    def get_index_quote(self, index_key: str) -> dict:
        ...

    @abc.abstractmethod
    def get_news(self, yahoo_symbol: str, limit: int = 10) -> list[dict]:
        ...


class YFinanceProvider(MarketDataProvider):
    """Real, live-ish (Yahoo delayed ~15-20 min for NSE) market data. No mock data."""

    def __init__(self):
        self._session = requests.Session()
        self._session.headers.update(_HEADERS)
        self._company_names: dict[str, str] = {}
        self._bulk_cache: dict[tuple, tuple[float, dict]] = {}
        self._bulk_cache_ttl = 15  # seconds — short enough that the dashboard visibly ticks on each poll

    @retry(stop=stop_after_attempt(3), wait=wait_exponential(multiplier=1, min=1, max=8))
    def _fetch_chart(self, yahoo_symbol: str, range_: str = "1y", interval: str = "1d") -> dict:
        resp = self._session.get(
            _CHART_URL.format(symbol=yahoo_symbol),
            params={"range": range_, "interval": interval},
            timeout=10,
        )
        resp.raise_for_status()
        payload = resp.json()
        result = payload.get("chart", {}).get("result")
        if not result:
            err = payload.get("chart", {}).get("error")
            raise ValueError(f"No chart data for {yahoo_symbol}: {err}")
        return result[0]

    def _chart_to_df(self, chart: dict) -> pd.DataFrame:
        timestamps = chart.get("timestamp") or []
        quote = chart["indicators"]["quote"][0]
        df = pd.DataFrame({
            "date": pd.to_datetime(timestamps, unit="s", utc=True).tz_convert("Asia/Kolkata").tz_localize(None),
            "open": quote.get("open"),
            "high": quote.get("high"),
            "low": quote.get("low"),
            "close": quote.get("close"),
            "volume": quote.get("volume"),
        })
        return df.dropna(subset=["close"]).reset_index(drop=True)

    def get_quote(self, yahoo_symbol: str) -> dict:
        chart = self._fetch_chart(yahoo_symbol, range_="1mo", interval="1d")
        meta = chart.get("meta", {})
        df = self._chart_to_df(chart)
        if df.empty:
            raise ValueError(f"No price data for {yahoo_symbol}")

        last = df.iloc[-1]
        prev_close = float(df.iloc[-2]["close"]) if len(df) > 1 else float(meta.get("chartPreviousClose", last["close"]))
        current_price = float(meta.get("regularMarketPrice", last["close"]))
        change = current_price - prev_close
        pct_change = (change / prev_close * 100) if prev_close else 0.0
        avg_vol_20 = float(df["volume"].tail(20).mean())

        name = meta.get("longName") or meta.get("shortName")
        if name:
            self._company_names[yahoo_symbol] = name

        return {
            "symbol": yahoo_symbol.replace(".NS", "").replace(".BO", ""),
            "current_price": round(current_price, 2),
            "open": round(float(last["open"]), 2),
            "high": round(float(meta.get("regularMarketDayHigh", last["high"])), 2),
            "low": round(float(meta.get("regularMarketDayLow", last["low"])), 2),
            "prev_close": round(prev_close, 2),
            "change": round(change, 2),
            "pct_change": round(pct_change, 2),
            "volume": float(meta.get("regularMarketVolume", last["volume"]) or last["volume"]),
            "avg_volume_20d": avg_vol_20,
            "relative_volume": (float(last["volume"]) / avg_vol_20) if avg_vol_20 else None,
            "market_cap": None,
            "pe_ratio": None,
            "week52_high": meta.get("fiftyTwoWeekHigh"),
            "week52_low": meta.get("fiftyTwoWeekLow"),
            "as_of": datetime.utcnow().isoformat(),
        }

    def get_quotes_bulk(self, yahoo_symbols: list[str]) -> dict[str, dict]:
        """Fetches quotes for many symbols in parallel (small worker pool, well
        under Yahoo's per-IP burst threshold) and caches the combined result
        briefly. Without this, every screener/gainers/losers page load would
        serially re-fetch 50 live quotes and take 15-30+ seconds — which is
        what made the dashboard look "empty"/broken rather than just slow."""
        cache_key = tuple(sorted(yahoo_symbols))
        now = time.monotonic()
        cached = self._bulk_cache.get(cache_key)
        if cached and (now - cached[0]) < self._bulk_cache_ttl:
            return cached[1]

        results: dict[str, dict] = {}

        def _fetch_one(ysym: str):
            for attempt in range(2):
                try:
                    return ysym, self.get_quote(ysym)
                except Exception as e:
                    if attempt == 1:
                        logger.warning(f"No data for {ysym}: {e}")
                    else:
                        time.sleep(0.3)
            return ysym, None

        with ThreadPoolExecutor(max_workers=6) as pool:
            for ysym, quote in pool.map(_fetch_one, yahoo_symbols):
                if quote:
                    results[ysym] = quote

        self._bulk_cache[cache_key] = (now, results)
        return results

    def get_history(self, yahoo_symbol: str, period: str = "2y", interval: str = "1d") -> pd.DataFrame:
        range_ = _RANGE_TO_YF.get(period, period)
        chart = self._fetch_chart(yahoo_symbol, range_=range_, interval=interval)
        return self._chart_to_df(chart)

    def get_index_quote(self, index_key: str) -> dict:
        yahoo_symbol = INDICES.get(index_key)
        if not yahoo_symbol:
            raise ValueError(f"Unknown index {index_key}")
        return self.get_quote(yahoo_symbol)

    def get_news(self, yahoo_symbol: str, limit: int = 10) -> list[dict]:
        company_name = self._company_names.get(yahoo_symbol)
        query = f"{company_name} stock" if company_name else yahoo_symbol.replace(".NS", "").replace(".BO", "") + " stock NSE"
        try:
            resp = self._session.get(
                _NEWS_URL,
                params={"q": query, "hl": "en-IN", "gl": "IN", "ceid": "IN:en"},
                timeout=10,
            )
            resp.raise_for_status()
            feed = feedparser.parse(resp.text)
        except Exception as e:
            logger.error(f"News fetch failed for {yahoo_symbol}: {e}")
            return []

        out = []
        for entry in feed.entries[:limit]:
            source = entry.get("source", {}).get("title") if isinstance(entry.get("source"), dict) else None
            out.append({
                "title": entry.get("title"),
                "summary": entry.get("summary", ""),
                "url": entry.get("link"),
                "published_at": entry.get("published"),
                "source": source or "Google News",
            })
        return out


_provider_instance: Optional[MarketDataProvider] = None


def get_provider() -> MarketDataProvider:
    global _provider_instance
    if _provider_instance is None:
        if settings.DATA_PROVIDER == "yfinance":
            _provider_instance = YFinanceProvider()
        else:
            raise NotImplementedError(f"Provider '{settings.DATA_PROVIDER}' not implemented yet")
    return _provider_instance
