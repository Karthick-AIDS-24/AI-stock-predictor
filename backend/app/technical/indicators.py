"""
Technical analysis engine. All indicators are computed from real OHLCV
history (no synthetic data) using plain pandas/numpy so the only external
dependency is the data itself.
"""
from __future__ import annotations

import numpy as np
import pandas as pd


def sma(series: pd.Series, window: int) -> pd.Series:
    return series.rolling(window=window, min_periods=window).mean()


def ema(series: pd.Series, span: int) -> pd.Series:
    return series.ewm(span=span, adjust=False).mean()


def rsi(series: pd.Series, period: int = 14) -> pd.Series:
    delta = series.diff()
    gain = delta.clip(lower=0)
    loss = -delta.clip(upper=0)
    avg_gain = gain.ewm(alpha=1 / period, min_periods=period, adjust=False).mean()
    avg_loss = loss.ewm(alpha=1 / period, min_periods=period, adjust=False).mean()
    rs = avg_gain / avg_loss.replace(0, np.nan)
    return 100 - (100 / (1 + rs))


def macd(series: pd.Series, fast: int = 12, slow: int = 26, signal: int = 9):
    ema_fast = ema(series, fast)
    ema_slow = ema(series, slow)
    macd_line = ema_fast - ema_slow
    signal_line = ema(macd_line, signal)
    hist = macd_line - signal_line
    return macd_line, signal_line, hist


def bollinger_bands(series: pd.Series, window: int = 20, num_std: float = 2.0):
    mid = sma(series, window)
    std = series.rolling(window=window, min_periods=window).std()
    upper = mid + num_std * std
    lower = mid - num_std * std
    return upper, mid, lower


def atr(df: pd.DataFrame, period: int = 14) -> pd.Series:
    high, low, close = df["high"], df["low"], df["close"]
    prev_close = close.shift(1)
    tr = pd.concat([
        high - low,
        (high - prev_close).abs(),
        (low - prev_close).abs(),
    ], axis=1).max(axis=1)
    return tr.ewm(alpha=1 / period, min_periods=period, adjust=False).mean()


def adx(df: pd.DataFrame, period: int = 14) -> pd.Series:
    high, low, close = df["high"], df["low"], df["close"]
    up_move = high.diff()
    down_move = -low.diff()
    plus_dm = np.where((up_move > down_move) & (up_move > 0), up_move, 0.0)
    minus_dm = np.where((down_move > up_move) & (down_move > 0), down_move, 0.0)
    tr = pd.concat([
        high - low,
        (high - close.shift(1)).abs(),
        (low - close.shift(1)).abs(),
    ], axis=1).max(axis=1)
    atr_ = tr.ewm(alpha=1 / period, min_periods=period, adjust=False).mean()
    plus_di = 100 * pd.Series(plus_dm, index=df.index).ewm(alpha=1 / period, min_periods=period, adjust=False).mean() / atr_.replace(0, np.nan)
    minus_di = 100 * pd.Series(minus_dm, index=df.index).ewm(alpha=1 / period, min_periods=period, adjust=False).mean() / atr_.replace(0, np.nan)
    dx = 100 * (plus_di - minus_di).abs() / (plus_di + minus_di).replace(0, np.nan)
    return dx.ewm(alpha=1 / period, min_periods=period, adjust=False).mean()


def stochastic(df: pd.DataFrame, k_period: int = 14, d_period: int = 3):
    low_min = df["low"].rolling(window=k_period, min_periods=k_period).min()
    high_max = df["high"].rolling(window=k_period, min_periods=k_period).max()
    k = 100 * (df["close"] - low_min) / (high_max - low_min).replace(0, np.nan)
    d = k.rolling(window=d_period, min_periods=d_period).mean()
    return k, d


def obv(df: pd.DataFrame) -> pd.Series:
    direction = np.sign(df["close"].diff()).fillna(0)
    return (direction * df["volume"]).cumsum()


def vwap(df: pd.DataFrame) -> pd.Series:
    typical_price = (df["high"] + df["low"] + df["close"]) / 3
    cum_vol = df["volume"].cumsum()
    return (typical_price * df["volume"]).cumsum() / cum_vol.replace(0, np.nan)


def pivot_points(prev_high: float, prev_low: float, prev_close: float) -> dict:
    pivot = (prev_high + prev_low + prev_close) / 3
    r1 = 2 * pivot - prev_low
    s1 = 2 * pivot - prev_high
    r2 = pivot + (prev_high - prev_low)
    s2 = pivot - (prev_high - prev_low)
    return {"pivot": pivot, "r1": r1, "r2": r2, "s1": s1, "s2": s2}


def compute_all_indicators(df: pd.DataFrame) -> pd.DataFrame:
    """df must have columns: open, high, low, close, volume, indexed/sorted ascending by date."""
    out = df.copy()
    out["sma_20"] = sma(out["close"], 20)
    out["sma_50"] = sma(out["close"], 50)
    out["sma_100"] = sma(out["close"], 100)
    out["sma_200"] = sma(out["close"], 200)
    out["ema_9"] = ema(out["close"], 9)
    out["ema_21"] = ema(out["close"], 21)
    out["rsi_14"] = rsi(out["close"], 14)
    macd_line, signal_line, hist = macd(out["close"])
    out["macd"] = macd_line
    out["macd_signal"] = signal_line
    out["macd_hist"] = hist
    bb_u, bb_m, bb_l = bollinger_bands(out["close"])
    out["bb_upper"] = bb_u
    out["bb_middle"] = bb_m
    out["bb_lower"] = bb_l
    out["atr_14"] = atr(out)
    out["adx_14"] = adx(out)
    stoch_k, stoch_d = stochastic(out)
    out["stoch_k"] = stoch_k
    out["stoch_d"] = stoch_d
    out["obv"] = obv(out)
    out["vwap"] = vwap(out)
    return out


def technical_signal(row: pd.Series) -> str:
    """Simple aggregate bullish/bearish/neutral signal from the latest indicator row."""
    score = 0
    if pd.notna(row.get("ema_9")) and pd.notna(row.get("ema_21")) and row["close"] > row["ema_9"] > row["ema_21"]:
        score += 1
    if pd.notna(row.get("sma_50")) and row["close"] > row["sma_50"]:
        score += 1
    if pd.notna(row.get("macd_hist")) and row["macd_hist"] > 0:
        score += 1
    if pd.notna(row.get("rsi_14")):
        if row["rsi_14"] > 70:
            score -= 0.5
        elif row["rsi_14"] > 50:
            score += 1
        elif row["rsi_14"] < 30:
            score += 0.5  # oversold bounce potential
        else:
            score -= 1
    if pd.notna(row.get("adx_14")) and row["adx_14"] > 25:
        score += 0.5 if score > 0 else -0.5

    if score >= 2:
        return "Bullish"
    elif score <= -1:
        return "Bearish"
    return "Neutral"


def technical_summary_text(row: pd.Series, signal: str) -> str:
    parts = []
    if pd.notna(row.get("rsi_14")):
        parts.append(f"RSI {row['rsi_14']:.0f}")
    if pd.notna(row.get("macd_hist")):
        parts.append("MACD bullish crossover" if row["macd_hist"] > 0 else "MACD bearish crossover")
    if pd.notna(row.get("ema_9")) and pd.notna(row.get("ema_21")):
        parts.append("price above short/medium EMAs" if row["close"] > row["ema_9"] > row["ema_21"] else "price below key EMAs")
    detail = ", ".join(parts)
    verdict = {
        "Bullish": "Strong bullish momentum with supportive technical structure.",
        "Bearish": "Weak/bearish momentum with technical structure deteriorating.",
        "Neutral": "Mixed/neutral technical structure, no clear directional edge.",
    }[signal]
    return f"{detail}. {verdict}"
