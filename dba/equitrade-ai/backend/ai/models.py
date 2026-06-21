import numpy as np
import pandas as pd
import joblib
import os
from xgboost import XGBClassifier
from sklearn.preprocessing import LabelEncoder
from sklearn.model_selection import TimeSeriesSplit
from ai.feature_engineering import compute_features, FEATURE_COLS, get_regime
import logging

logger = logging.getLogger(__name__)

MODEL_DIR = os.path.join(os.path.dirname(__file__), "..", "models")
os.makedirs(MODEL_DIR, exist_ok=True)


class EnsembleModel:
    """
    Multi-strategy ensemble:
    1. XGBoost trained on 50+ technical features
    2. Momentum filter (ROC + volume z-score confirmation)
    3. Regime gate (reduces signal strength in Sideways markets)
    """

    def __init__(self, symbol: str):
        self.symbol = symbol
        self.model_path = os.path.join(MODEL_DIR, f"xgb_{symbol}.pkl")
        self.xgb: XGBClassifier | None = None
        self.le = LabelEncoder()
        self.le.fit([-1, 0, 1])
        self.trained = False

    def train(self, df: pd.DataFrame):
        features = compute_features(df)
        if len(features) < 100:
            logger.warning(f"{self.symbol}: not enough data to train ({len(features)} rows)")
            return

        X = features[FEATURE_COLS].values
        y = features["target"].values
        y_enc = self.le.transform(y)

        self.xgb = XGBClassifier(
            n_estimators=200,
            max_depth=4,
            learning_rate=0.05,
            subsample=0.8,
            colsample_bytree=0.8,
            eval_metric="mlogloss",
            random_state=42,
            n_jobs=-1,
        )
        tscv = TimeSeriesSplit(n_splits=3)
        train_idx = None
        for train_idx, _ in tscv.split(X):
            pass
        if train_idx is None:
            logger.warning(f"{self.symbol}: TimeSeriesSplit produced no folds, training on full set")
            train_idx = list(range(len(X)))
        self.xgb.fit(X[train_idx], y_enc[train_idx])
        joblib.dump(self.xgb, self.model_path)
        self.trained = True
        logger.info(f"{self.symbol}: model trained on {len(train_idx)} samples")

    def load(self) -> bool:
        if os.path.exists(self.model_path):
            self.xgb = joblib.load(self.model_path)
            self.trained = True
            return True
        return False

    def predict(self, df: pd.DataFrame) -> dict:
        """
        Returns signal dict with direction, confidence, regime, and raw scores.
        """
        features = compute_features(df)
        if features.empty or not self.trained:
            return self._hold_signal("Insufficient data or model not trained")

        regime = get_regime(features)
        last = features.tail(1)
        # Fill any missing feature columns with 0 rather than raising KeyError
        for col in FEATURE_COLS:
            if col not in last.columns:
                last = last.copy()
                last[col] = 0.0
        X = last[FEATURE_COLS].values

        # XGBoost probabilities: [SELL(-1), HOLD(0), BUY(1)]
        proba = self.xgb.predict_proba(X)[0]
        # le.classes_ = [-1, 0, 1]
        sell_p, hold_p, buy_p = proba[0], proba[1], proba[2]

        # Momentum confirmation
        roc = float(last["roc_10"].iloc[0]) if "roc_10" in last else 0
        vol_z = float(last["volume_zscore"].iloc[0]) if "volume_zscore" in last else 0
        momentum_bull = roc > 0 and vol_z > 0.5
        momentum_bear = roc < 0 and vol_z > 0.5

        # Regime gate: in sideways market, require higher confidence
        regime_threshold = 0.45 if regime == "Sideways" else 0.38

        # Ensemble vote
        if buy_p > regime_threshold and (buy_p > sell_p) and (momentum_bull or buy_p > 0.55):
            direction = "BUY"
            confidence = round((buy_p * 0.7 + (0.15 if momentum_bull else 0)) * 100, 1)
        elif sell_p > regime_threshold and (sell_p > buy_p) and (momentum_bear or sell_p > 0.55):
            direction = "SELL"
            confidence = round((sell_p * 0.7 + (0.15 if momentum_bear else 0)) * 100, 1)
        else:
            direction = "HOLD"
            confidence = round(hold_p * 100, 1)

        confidence = min(confidence, 95.0)

        return {
            "direction": direction,
            "confidence": confidence,
            "regime": regime,
            "buy_prob": round(float(buy_p) * 100, 1),
            "sell_prob": round(float(sell_p) * 100, 1),
            "hold_prob": round(float(hold_p) * 100, 1),
            "momentum_confirmed": momentum_bull if direction == "BUY" else (momentum_bear if direction == "SELL" else False),
            "features_snapshot": last[FEATURE_COLS].to_dict(orient="records")[0],
        }

    def _hold_signal(self, reason: str) -> dict:
        return {
            "direction": "HOLD",
            "confidence": 50.0,
            "regime": "Unknown",
            "buy_prob": 0.0,
            "sell_prob": 0.0,
            "hold_prob": 100.0,
            "momentum_confirmed": False,
            "features_snapshot": {},
            "reason": reason,
        }
