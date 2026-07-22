"""Feature engineering for the ML ensemble. Builds a per-day feature vector
from real OHLCV + technical indicator history + market/sentiment context."""
from __future__ import annotations

import numpy as np
import pandas as pd

from app.technical.indicators import compute_all_indicators

FEATURE_COLUMNS = [
    "return_1d", "return_5d", "return_10d",
    "volatility_10d", "volume_change_1d", "relative_volume",
    "gap_pct",
    "rsi_14", "macd", "macd_hist",
    "sma_20_dist", "sma_50_dist", "ema_9_dist", "ema_21_dist",
    "bb_position", "atr_pct", "adx_14", "stoch_k",
    "obv_change",
    "nifty_return_1d", "banknifty_return_1d", "sector_return_1d", "india_vix",
    "sentiment_score",
]


def build_features(price_df: pd.DataFrame, nifty_return_1d: float = 0.0,
                    banknifty_return_1d: float = 0.0, sector_return_1d: float = 0.0,
                    india_vix: float = 15.0, sentiment_score: float = 0.0) -> pd.DataFrame:
    """price_df: ascending-date OHLCV dataframe for a single stock."""
    df = compute_all_indicators(price_df)

    df["return_1d"] = df["close"].pct_change(1)
    df["return_5d"] = df["close"].pct_change(5)
    df["return_10d"] = df["close"].pct_change(10)
    df["volatility_10d"] = df["return_1d"].rolling(10).std()
    df["volume_change_1d"] = df["volume"].pct_change(1)
    avg_vol_20 = df["volume"].rolling(20).mean()
    df["relative_volume"] = df["volume"] / avg_vol_20.replace(0, np.nan)
    df["gap_pct"] = (df["open"] - df["close"].shift(1)) / df["close"].shift(1)

    df["sma_20_dist"] = (df["close"] - df["sma_20"]) / df["sma_20"]
    df["sma_50_dist"] = (df["close"] - df["sma_50"]) / df["sma_50"]
    df["ema_9_dist"] = (df["close"] - df["ema_9"]) / df["ema_9"]
    df["ema_21_dist"] = (df["close"] - df["ema_21"]) / df["ema_21"]
    bb_range = (df["bb_upper"] - df["bb_lower"]).replace(0, np.nan)
    df["bb_position"] = (df["close"] - df["bb_lower"]) / bb_range
    df["atr_pct"] = df["atr_14"] / df["close"]
    df["obv_change"] = df["obv"].pct_change(5)

    df["nifty_return_1d"] = nifty_return_1d
    df["banknifty_return_1d"] = banknifty_return_1d
    df["sector_return_1d"] = sector_return_1d
    df["india_vix"] = india_vix
    df["sentiment_score"] = sentiment_score

    # Label for training: next-day return (only meaningful on historical rows)
    df["target_return_1d"] = df["close"].shift(-1) / df["close"] - 1
    df["target_direction"] = np.where(df["target_return_1d"] > 0.003, "UP",
                                np.where(df["target_return_1d"] < -0.003, "DOWN", "SIDEWAYS"))

    # OBV/volume ratios can divide by a near-zero prior value and blow up to
    # +/-inf; sklearn rejects inf outright, so fold it back into NaN (which
    # the downstream dropna/latest_feature_row already handles).
    df[FEATURE_COLUMNS] = df[FEATURE_COLUMNS].replace([np.inf, -np.inf], np.nan)

    return df


def latest_feature_row(feature_df: pd.DataFrame) -> pd.DataFrame | None:
    valid = feature_df.dropna(subset=FEATURE_COLUMNS)
    if valid.empty:
        return None
    return valid.iloc[[-1]]
