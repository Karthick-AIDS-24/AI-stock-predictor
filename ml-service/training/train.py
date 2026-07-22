"""
Trains the prediction ensemble on real historical NIFTY 50 data pulled live
via yfinance (no synthetic/mock data). Run from the backend virtualenv:

    python -m ml_service.training.train

Produces backend/trained_models/ensemble_<version>.joblib consumed by
app.ml.ensemble.PredictionEnsemble.load_latest().
"""
import sys
import os
from datetime import datetime

import pandas as pd

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "..", "backend"))

from app.services.market_data_provider import get_provider  # noqa: E402
from app.services.stock_universe import get_universe, INDICES  # noqa: E402
from app.ml.features import build_features, FEATURE_COLUMNS  # noqa: E402
from app.ml.ensemble import PredictionEnsemble  # noqa: E402


def fetch_index_returns(provider):
    out = {}
    for key, ysym in INDICES.items():
        try:
            df = provider.get_history(ysym, period="2y", interval="1d")
            df["return_1d"] = df["close"].pct_change(1)
            out[key] = df.set_index("date")["return_1d"]
        except Exception as e:
            print(f"Warning: could not fetch index {key}: {e}")
            out[key] = pd.Series(dtype=float)
    return out


def main():
    provider = get_provider()
    universe = get_universe()
    index_returns = fetch_index_returns(provider)

    all_rows = []
    for stock in universe:
        ysym = stock["yahoo_symbol"]
        try:
            price_df = provider.get_history(ysym, period="2y", interval="1d")
        except Exception as e:
            print(f"Skipping {ysym}: {e}")
            continue
        if len(price_df) < 260:
            print(f"Skipping {ysym}: insufficient history ({len(price_df)} rows)")
            continue

        price_df["date"] = pd.to_datetime(price_df["date"]).dt.date
        nifty_ret = index_returns.get("NIFTY50", pd.Series(dtype=float))
        bn_ret = index_returns.get("BANKNIFTY", pd.Series(dtype=float))

        feat = build_features(price_df)
        feat["symbol"] = stock["symbol"]
        feat["sector"] = stock["sector"]
        all_rows.append(feat)
        print(f"Built features for {stock['symbol']} ({len(feat)} rows)")

    full = pd.concat(all_rows, ignore_index=True)
    full = full.dropna(subset=FEATURE_COLUMNS + ["target_direction", "target_return_1d"])
    print(f"Training on {len(full)} pooled rows across {len(universe)} stocks")

    ensemble = PredictionEnsemble()
    ensemble.fit(full, full["target_direction"], full["target_return_1d"])

    version = datetime.utcnow().strftime("%Y%m%d_%H%M%S")
    ensemble.save(version)
    print(f"Saved model version {version}")


if __name__ == "__main__":
    main()
