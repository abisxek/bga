import pandas as pd
import numpy as np
import pandas_ta as ta


def compute_features(df: pd.DataFrame) -> pd.DataFrame:
    """
    Convert raw OHLCV dataframe into 50+ technical features.
    Input df must have columns: open, high, low, close, volume
    Returns df with added feature columns (NaN rows dropped).
    """
    df = df.copy()
    c = df["close"]
    h = df["high"]
    l = df["low"]
    # Replace zero volume with a tiny epsilon so volume-based indicators
    # (OBV, MFI, volume z-score) don't produce all-NaN columns on
    # low-liquidity testnet pairs like SOLUSDT / BNBUSDT.
    v = df["volume"].replace(0, 1e-8)

    # --- Momentum ---
    df["rsi_14"] = ta.rsi(c, length=14)
    macd = ta.macd(c, fast=12, slow=26, signal=9)
    if macd is not None:
        df["macd"] = macd["MACD_12_26_9"]
        df["macd_signal"] = macd["MACDs_12_26_9"]
        df["macd_hist"] = macd["MACDh_12_26_9"]
        df["macd_cross"] = (df["macd"] > df["macd_signal"]).astype(int)
    df["roc_10"] = ta.roc(c, length=10)
    stoch = ta.stoch(h, l, c, k=14, d=3)
    if stoch is not None:
        df["stoch_k"] = stoch["STOCHk_14_3_3"]
        df["stoch_d"] = stoch["STOCHd_14_3_3"]
    df["cci_20"] = ta.cci(h, l, c, length=20)
    df["willr_14"] = ta.willr(h, l, c, length=14)
    df["mfi_14"] = ta.mfi(h, l, c, v, length=14)

    # --- Trend ---
    df["adx_14"] = ta.adx(h, l, c, length=14)["ADX_14"]
    df["ema_9"] = ta.ema(c, length=9)
    df["ema_21"] = ta.ema(c, length=21)
    df["ema_50"] = ta.ema(c, length=50)
    df["ema_9_21_cross"] = (df["ema_9"] > df["ema_21"]).astype(int)
    df["ema_21_50_cross"] = (df["ema_21"] > df["ema_50"]).astype(int)
    df["price_above_ema50"] = (c > df["ema_50"]).astype(int)
    df["sma_20"] = ta.sma(c, length=20)
    df["price_vs_sma20"] = (c - df["sma_20"]) / df["sma_20"]

    # --- Volatility ---
    df["atr_14"] = ta.atr(h, l, c, length=14)
    bb = ta.bbands(c, length=20, std=2)
    if bb is not None:
        bb_cols = bb.columns.tolist()
        upper_col = next((c for c in bb_cols if c.startswith("BBU")), None)
        lower_col = next((c for c in bb_cols if c.startswith("BBL")), None)
        mid_col = next((c for c in bb_cols if c.startswith("BBM")), None)
        df["bb_upper"] = bb[upper_col] if upper_col else float("nan")
        df["bb_lower"] = bb[lower_col] if lower_col else float("nan")
        df["bb_mid"] = bb[mid_col] if mid_col else float("nan")
        df["bb_width"] = (df["bb_upper"] - df["bb_lower"]) / df["bb_mid"]
        df["bb_pct"] = (c - df["bb_lower"]) / (df["bb_upper"] - df["bb_lower"] + 1e-9)
    df["atr_pct"] = df["atr_14"] / c

    # --- Volume ---
    df["obv"] = ta.obv(c, v)
    df["obv_ema"] = ta.ema(df["obv"], length=21)
    df["obv_cross"] = (df["obv"] > df["obv_ema"]).astype(int)
    df["volume_sma_20"] = ta.sma(v, length=20)
    df["volume_zscore"] = (v - df["volume_sma_20"]) / (v.rolling(20).std() + 1e-9)
    vwap = (c * v).cumsum() / v.cumsum()
    df["vwap_dev"] = (c - vwap) / (vwap + 1e-9)

    # --- Regime features ---
    df["returns"] = c.pct_change()
    df["returns_20_mean"] = df["returns"].rolling(20).mean()
    df["returns_20_std"] = df["returns"].rolling(20).std()
    df["returns_zscore"] = df["returns"] / (df["returns_20_std"] + 1e-9)
    df["log_return"] = np.log(c / c.shift(1))
    df["realized_vol_20"] = df["log_return"].rolling(20).std() * np.sqrt(252 * 1440)

    # --- Price patterns ---
    df["high_low_range"] = (h - l) / c
    df["body_size"] = abs(c - df["open"]) / (h - l + 1e-9)
    df["upper_shadow"] = (h - c.clip(upper=df["open"].values)) / (h - l + 1e-9)

    # Target: forward return label (used for training)
    df["fwd_return"] = c.shift(-1) / c - 1
    df["target"] = 0
    df.loc[df["fwd_return"] > 0.001, "target"] = 1   # BUY
    df.loc[df["fwd_return"] < -0.001, "target"] = -1  # SELL

    # Replace any inf/-inf that volume z-score or vwap can produce when
    # std == 0 (zero-volume testnet pairs), then fill remaining NaN in
    # volume-derived columns with 0 (neutral / no-signal value).
    df.replace([np.inf, -np.inf], np.nan, inplace=True)
    vol_cols = ["obv_cross", "volume_zscore", "vwap_dev", "mfi_14",
                "obv", "obv_ema", "volume_sma_20"]
    for col in vol_cols:
        if col in df.columns:
            df[col] = df[col].fillna(0)

    # Drop rows only where price-based (non-volume) features are NaN.
    price_core = ["rsi_14", "macd", "ema_9_21_cross", "atr_14", "bb_width",
                  "roc_10", "adx_14", "returns_20_mean", "target"]
    df.dropna(subset=price_core, inplace=True)
    return df


FEATURE_COLS = [
    "rsi_14", "macd", "macd_signal", "macd_hist", "macd_cross",
    "roc_10", "stoch_k", "stoch_d", "cci_20", "willr_14", "mfi_14",
    "adx_14", "ema_9_21_cross", "ema_21_50_cross", "price_above_ema50", "price_vs_sma20",
    "atr_14", "bb_width", "bb_pct", "atr_pct",
    "obv_cross", "volume_zscore", "vwap_dev",
    "returns_20_mean", "returns_20_std", "returns_zscore", "realized_vol_20",
    "high_low_range", "body_size", "upper_shadow",
]


def get_regime(df: pd.DataFrame) -> str:
    """Classify current market regime from last 20 bars."""
    if len(df) < 20:
        return "Unknown"
    recent = df.tail(20)
    mean_ret = recent["returns"].mean()
    vol = recent["returns"].std()
    zscore = mean_ret / (vol + 1e-9)
    if zscore > 0.5:
        return "Bull"
    elif zscore < -0.5:
        return "Bear"
    return "Sideways"
