import shap
import numpy as np
import pandas as pd
from ai.feature_engineering import FEATURE_COLS
import logging

logger = logging.getLogger(__name__)

PLAIN_ENGLISH = {
    "rsi_14": {
        "high": "RSI is overbought — price may be due for a pullback",
        "low": "RSI is oversold — price may be due for a bounce",
        "neutral": "RSI is in neutral territory",
    },
    "macd_cross": {
        "positive": "MACD has crossed bullish — momentum shifting upward",
        "negative": "MACD has crossed bearish — momentum shifting downward",
    },
    "macd_hist": {
        "positive": "MACD histogram is positive — bullish momentum growing",
        "negative": "MACD histogram is negative — bearish momentum growing",
    },
    "ema_9_21_cross": {
        "positive": "Short-term EMA crossed above mid-term EMA — bullish trend",
        "negative": "Short-term EMA below mid-term EMA — bearish pressure",
    },
    "bb_pct": {
        "high": "Price near the upper Bollinger Band — potential resistance",
        "low": "Price near the lower Bollinger Band — potential support",
        "neutral": "Price in the middle of Bollinger Bands",
    },
    "volume_zscore": {
        "high": "Unusually high volume confirms the price move",
        "low": "Low volume — move may lack conviction",
    },
    "adx_14": {
        "high": "ADX is high — strong trending market",
        "low": "ADX is low — market is ranging, signals less reliable",
    },
    "roc_10": {
        "positive": "Price has strong positive momentum over the last 10 bars",
        "negative": "Price has strong negative momentum over the last 10 bars",
    },
    "vwap_dev": {
        "positive": "Price trading above VWAP — institutional buyers active",
        "negative": "Price trading below VWAP — institutional sellers active",
    },
    "atr_pct": {
        "high": "High volatility — use smaller position sizes",
        "low": "Low volatility — potential for a volatility breakout",
    },
    "returns_zscore": {
        "high": "Recent returns are statistically elevated — possible mean reversion ahead",
        "low": "Recent returns are statistically depressed — possible recovery ahead",
    },
    "stoch_k": {
        "high": "Stochastic is overbought — consider taking profits",
        "low": "Stochastic is oversold — potential buying opportunity",
    },
    "price_above_ema50": {
        "positive": "Price is above 50-bar EMA — medium-term trend is up",
        "negative": "Price is below 50-bar EMA — medium-term trend is down",
    },
    "obv_cross": {
        "positive": "On-Balance Volume crossed above its average — accumulation detected",
        "negative": "On-Balance Volume below its average — distribution detected",
    },
    "mfi_14": {
        "high": "Money Flow Index is overbought — selling pressure may increase",
        "low": "Money Flow Index is oversold — buying pressure may increase",
    },
}


def _feature_plain_english(feature: str, value: float, shap_val: float) -> str:
    templates = PLAIN_ENGLISH.get(feature)
    if not templates:
        direction = "above average" if shap_val > 0 else "below average"
        return f"{feature.replace('_', ' ').title()} is {direction} — {'bullish' if shap_val > 0 else 'bearish'} signal"

    if feature == "rsi_14":
        if value > 70:
            return templates["high"]
        elif value < 30:
            return templates["low"]
        return templates["neutral"]
    elif feature in ("macd_cross", "ema_9_21_cross", "price_above_ema50", "obv_cross", "roc_10", "vwap_dev"):
        return templates["positive"] if shap_val > 0 else templates["negative"]
    elif feature == "macd_hist":
        return templates["positive"] if value > 0 else templates["negative"]
    elif feature == "bb_pct":
        if value > 0.8:
            return templates["high"]
        elif value < 0.2:
            return templates["low"]
        return templates["neutral"]
    elif feature in ("volume_zscore", "adx_14", "atr_pct"):
        return templates["high"] if abs(value) > 1.5 else templates["low"]
    elif feature in ("stoch_k", "mfi_14"):
        if value > 80:
            return templates["high"]
        elif value < 20:
            return templates["low"]
        return f"{feature.replace('_', ' ').title()} in neutral territory"
    elif feature == "returns_zscore":
        return templates["high"] if value > 1.5 else templates["low"]
    return f"{feature.replace('_', ' ').title()} contribution: {'bullish' if shap_val > 0 else 'bearish'}"


class SignalExplainer:
    def __init__(self, model):
        self._explainer = None
        self.model = model

    def _get_explainer(self):
        if self._explainer is None and self.model.xgb is not None:
            self._explainer = shap.TreeExplainer(self.model.xgb)
        return self._explainer

    def explain(self, features_snapshot: dict, direction: str, top_n: int = 5) -> list:
        """
        Returns list of top_n SHAP attribution dicts for the signal.
        Falls back to rule-based explanations if SHAP unavailable.
        """
        explainer = self._get_explainer()
        if explainer is None or not features_snapshot:
            return self._rule_based_explain(features_snapshot, direction, top_n)

        try:
            available = {k: v for k, v in features_snapshot.items() if k in FEATURE_COLS}
            X = pd.DataFrame([available])[FEATURE_COLS].values
            shap_vals = explainer.shap_values(X)

            # SHAP multi-class output varies by version:
            #   list of arrays  → (n_classes,)[n_samples, n_features]  (older SHAP)
            #   3-D ndarray     → (n_samples, n_features, n_classes)   (newer SHAP)
            class_idx = {"BUY": 2, "HOLD": 1, "SELL": 0}.get(direction, 1)
            arr = np.array(shap_vals)
            if arr.ndim == 3:
                # (n_samples, n_features, n_classes)
                vals = arr[0, :, class_idx]
            elif arr.ndim == 2 and isinstance(shap_vals, list):
                # list of (n_samples, n_features) — pick class
                vals = np.array(shap_vals[class_idx])[0]
            else:
                # fallback: just use first row
                vals = arr.reshape(arr.shape[-2], arr.shape[-1])[0] if arr.ndim > 1 else arr

            top_idx = np.argsort(np.abs(vals))[::-1][:top_n]
            results = []
            for i in top_idx:
                feat = FEATURE_COLS[i]
                val = available.get(feat, 0.0)
                sv = float(vals[i])
                results.append({
                    "feature": feat,
                    "value": round(float(val), 4),
                    "shap_impact": round(sv, 4),
                    "impact_direction": "bullish" if sv > 0 else "bearish",
                    "plain_english": _feature_plain_english(feat, float(val), sv),
                })
            return results
        except Exception as e:
            logger.warning(f"SHAP failed, falling back to rule-based: {e}")
            return self._rule_based_explain(features_snapshot, direction, top_n)

    def _rule_based_explain(self, snapshot: dict, direction: str, top_n: int) -> list:
        """Heuristic explanations when SHAP is unavailable."""
        reasons = []
        rsi = snapshot.get("rsi_14", 50)
        macd_cross = snapshot.get("macd_cross", 0)
        vol_z = snapshot.get("volume_zscore", 0)
        bb_pct = snapshot.get("bb_pct", 0.5)
        adx = snapshot.get("adx_14", 20)
        vwap_dev = snapshot.get("vwap_dev", 0)

        if direction == "BUY":
            if rsi < 40:
                reasons.append({"feature": "rsi_14", "value": round(rsi, 2), "shap_impact": 0.3,
                                 "impact_direction": "bullish", "plain_english": _feature_plain_english("rsi_14", rsi, 0.3)})
            if macd_cross == 1:
                reasons.append({"feature": "macd_cross", "value": 1, "shap_impact": 0.25,
                                 "impact_direction": "bullish", "plain_english": _feature_plain_english("macd_cross", 1, 0.25)})
            if vol_z > 1:
                reasons.append({"feature": "volume_zscore", "value": round(vol_z, 2), "shap_impact": 0.2,
                                 "impact_direction": "bullish", "plain_english": _feature_plain_english("volume_zscore", vol_z, 0.2)})
            if vwap_dev > 0:
                reasons.append({"feature": "vwap_dev", "value": round(vwap_dev, 4), "shap_impact": 0.15,
                                 "impact_direction": "bullish", "plain_english": _feature_plain_english("vwap_dev", vwap_dev, 0.15)})
        elif direction == "SELL":
            if rsi > 65:
                reasons.append({"feature": "rsi_14", "value": round(rsi, 2), "shap_impact": -0.3,
                                 "impact_direction": "bearish", "plain_english": _feature_plain_english("rsi_14", rsi, -0.3)})
            if macd_cross == 0:
                reasons.append({"feature": "macd_cross", "value": 0, "shap_impact": -0.25,
                                 "impact_direction": "bearish", "plain_english": _feature_plain_english("macd_cross", 0, -0.25)})
            if bb_pct > 0.85:
                reasons.append({"feature": "bb_pct", "value": round(bb_pct, 2), "shap_impact": -0.2,
                                 "impact_direction": "bearish", "plain_english": _feature_plain_english("bb_pct", bb_pct, -0.2)})

        if not reasons:
            reasons.append({"feature": "ensemble", "value": 0, "shap_impact": 0,
                             "impact_direction": "neutral", "plain_english": "Multiple indicators in agreement"})
        return reasons[:top_n]
