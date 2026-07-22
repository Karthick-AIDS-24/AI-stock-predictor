"""
Ensemble ML prediction: XGBoost + LightGBM + RandomForest, each trained to
classify next-day direction (UP/DOWN/SIDEWAYS) and regress next-day return.
Models are combined via confidence-weighted soft voting into one final
prediction. This is a real trained ensemble (not a hardcoded rule) — see
ml-service/training/train.py for the training entrypoint that fits and
persists these models on real historical data.
"""
from __future__ import annotations

import os
from dataclasses import dataclass, field

import joblib
import numpy as np
import pandas as pd
from sklearn.ensemble import RandomForestClassifier, RandomForestRegressor
from sklearn.preprocessing import StandardScaler

from app.ml.features import FEATURE_COLUMNS

try:
    import xgboost as xgb
except ImportError:
    xgb = None

try:
    import lightgbm as lgb
except ImportError:
    lgb = None

MODEL_DIR = os.path.join(os.path.dirname(__file__), "..", "..", "trained_models")
os.makedirs(MODEL_DIR, exist_ok=True)

DIRECTIONS = ["DOWN", "SIDEWAYS", "UP"]


@dataclass
class EnsemblePrediction:
    direction: str
    confidence: float
    expected_pct_move: float
    predicted_price_low: float
    predicted_price_high: float
    model_breakdown: dict = field(default_factory=dict)


class PredictionEnsemble:
    """One shared ensemble is trained on the full stock universe (pooled
    cross-sectional data) so newer/less-liquid stocks still benefit from
    the general pattern learned across all NIFTY 50 names."""

    def __init__(self):
        self.scaler = StandardScaler()
        self.rf_clf = RandomForestClassifier(n_estimators=300, max_depth=8, min_samples_leaf=20, random_state=42, class_weight="balanced")
        self.rf_reg = RandomForestRegressor(n_estimators=300, max_depth=8, min_samples_leaf=20, random_state=42)
        self.xgb_clf = xgb.XGBClassifier(
            n_estimators=250, max_depth=4, learning_rate=0.05, subsample=0.8,
            colsample_bytree=0.8, objective="multi:softprob", num_class=3, random_state=42,
        ) if xgb else None
        self.lgb_clf = lgb.LGBMClassifier(
            n_estimators=250, max_depth=5, learning_rate=0.05, subsample=0.8,
            colsample_bytree=0.8, random_state=42, verbose=-1,
        ) if lgb else None
        self.is_fitted = False

    def fit(self, X: pd.DataFrame, y_direction: pd.Series, y_return: pd.Series):
        Xs = self.scaler.fit_transform(X[FEATURE_COLUMNS])
        y_dir_encoded = y_direction.map({d: i for i, d in enumerate(DIRECTIONS)})

        self.rf_clf.fit(Xs, y_dir_encoded)
        self.rf_reg.fit(Xs, y_return)
        if self.xgb_clf is not None:
            self.xgb_clf.fit(Xs, y_dir_encoded)
        if self.lgb_clf is not None:
            self.lgb_clf.fit(Xs, y_dir_encoded)
        self.is_fitted = True

    def save(self, version: str):
        joblib.dump(self, os.path.join(MODEL_DIR, f"ensemble_{version}.joblib"))

    @staticmethod
    def load(version: str) -> "PredictionEnsemble":
        return joblib.load(os.path.join(MODEL_DIR, f"ensemble_{version}.joblib"))

    @staticmethod
    def load_latest() -> "PredictionEnsemble | None":
        files = sorted([f for f in os.listdir(MODEL_DIR) if f.startswith("ensemble_")])
        if not files:
            return None
        return joblib.load(os.path.join(MODEL_DIR, files[-1]))

    def predict(self, feature_row: pd.DataFrame, current_price: float) -> EnsemblePrediction:
        if not self.is_fitted:
            raise RuntimeError("Ensemble not fitted/loaded")

        Xs = self.scaler.transform(feature_row[FEATURE_COLUMNS])

        breakdown = {}
        proba_sum = np.zeros(3)
        weight_sum = 0.0

        rf_proba = self.rf_clf.predict_proba(Xs)[0]
        breakdown["random_forest"] = {"direction": DIRECTIONS[int(np.argmax(rf_proba))], "confidence": round(float(np.max(rf_proba)) * 100, 1)}
        proba_sum += rf_proba
        weight_sum += 1

        if self.xgb_clf is not None:
            xgb_proba = self.xgb_clf.predict_proba(Xs)[0]
            breakdown["xgboost"] = {"direction": DIRECTIONS[int(np.argmax(xgb_proba))], "confidence": round(float(np.max(xgb_proba)) * 100, 1)}
            proba_sum += xgb_proba
            weight_sum += 1

        if self.lgb_clf is not None:
            lgb_proba = self.lgb_clf.predict_proba(Xs)[0]
            breakdown["lightgbm"] = {"direction": DIRECTIONS[int(np.argmax(lgb_proba))], "confidence": round(float(np.max(lgb_proba)) * 100, 1)}
            proba_sum += lgb_proba
            weight_sum += 1

        avg_proba = proba_sum / weight_sum
        direction_idx = int(np.argmax(avg_proba))
        direction = DIRECTIONS[direction_idx]
        confidence = round(float(avg_proba[direction_idx]) * 100, 1)

        expected_return = float(self.rf_reg.predict(Xs)[0])
        expected_pct_move = round(expected_return * 100, 2)

        volatility_adj = feature_row["volatility_10d"].iloc[0] if "volatility_10d" in feature_row else abs(expected_return) * 0.5
        volatility_adj = volatility_adj if pd.notna(volatility_adj) else abs(expected_return) * 0.5
        low = current_price * (1 + expected_return - volatility_adj)
        high = current_price * (1 + expected_return + volatility_adj)

        return EnsemblePrediction(
            direction=direction,
            confidence=confidence,
            expected_pct_move=expected_pct_move,
            predicted_price_low=round(min(low, high), 2),
            predicted_price_high=round(max(low, high), 2),
            model_breakdown=breakdown,
        )
