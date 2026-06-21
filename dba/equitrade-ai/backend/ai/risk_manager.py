import numpy as np
from config import KELLY_FRACTION, MAX_POSITION_SIZE_PCT
from typing import Dict
import logging

logger = logging.getLogger(__name__)

# High-correlation pairs — don't hold both long simultaneously
CORRELATED_PAIRS = [("BTCUSDT", "ETHUSDT")]


def kelly_position_size(
    win_rate: float,
    avg_win: float,
    avg_loss: float,
    portfolio_value: float,
) -> float:
    """
    Fractional Kelly position sizing (KELLY_FRACTION of full Kelly).
    Capped at MAX_POSITION_SIZE_PCT of portfolio.
    """
    if avg_loss == 0 or win_rate <= 0:
        return portfolio_value * 0.02  # fallback: 2% risk

    odds = avg_win / abs(avg_loss)
    full_kelly = (win_rate * odds - (1 - win_rate)) / odds
    full_kelly = max(full_kelly, 0.0)

    fractional = full_kelly * KELLY_FRACTION
    max_allowed = portfolio_value * MAX_POSITION_SIZE_PCT / 100
    position_value = min(fractional * portfolio_value, max_allowed)
    return round(position_value, 2)


def calculate_var(returns: list, confidence: float = 0.95) -> float:
    """
    Parametric Value at Risk.
    Returns VaR as a positive fraction (e.g., 0.023 = 2.3% loss at confidence level).
    """
    if len(returns) < 10:
        return 0.0
    arr = np.array(returns)
    mean = np.mean(arr)
    std = np.std(arr)
    z = {0.95: 1.645, 0.99: 2.326}.get(confidence, 1.645)
    var = -(mean - z * std)
    return round(float(max(var, 0.0)), 4)


def check_circuit_breakers(
    daily_pnl_pct: float,
    positions: Dict[str, dict],
    max_daily_loss_pct: float = 2.0,
    max_concurrent_positions: int = 3,
) -> dict:
    """
    Returns {blocked: bool, reason: str} if any circuit breaker is triggered.
    """
    if daily_pnl_pct <= -max_daily_loss_pct:
        return {
            "blocked": True,
            "reason": f"Daily loss of {abs(daily_pnl_pct):.2f}% exceeded {max_daily_loss_pct}% limit. Trading paused until next session.",
        }
    if len(positions) >= max_concurrent_positions:
        return {
            "blocked": True,
            "reason": f"Max {max_concurrent_positions} concurrent positions reached. Close a position before opening another.",
        }
    return {"blocked": False, "reason": ""}


def correlation_risk(positions: Dict[str, dict]) -> dict:
    """
    Warn if correlated assets are both held long (amplifies systemic risk).
    """
    warnings = []
    active_longs = {sym for sym, pos in positions.items() if pos.get("side") == "long"}
    for a, b in CORRELATED_PAIRS:
        if a in active_longs and b in active_longs:
            warnings.append(
                f"{a} and {b} are both long — these assets are highly correlated (r≈0.9). "
                f"Your effective BTC exposure is doubled. Consider closing one."
            )
    return {"warnings": warnings, "has_warnings": len(warnings) > 0}


def get_risk_summary(
    portfolio_value: float,
    daily_pnl: float,
    returns_history: list,
    positions: Dict[str, dict],
    win_rate: float = 0.5,
    avg_win: float = 50.0,
    avg_loss: float = 30.0,
) -> dict:
    daily_pnl_pct = (daily_pnl / portfolio_value * 100) if portfolio_value > 0 else 0
    var_95 = calculate_var(returns_history, 0.95)
    var_99 = calculate_var(returns_history, 0.99)
    circuit = check_circuit_breakers(daily_pnl_pct, positions)
    corr = correlation_risk(positions)

    kelly_sizes = {}
    for sym in ["BTCUSDT", "ETHUSDT", "SOLUSDT", "BNBUSDT"]:
        kelly_sizes[sym] = kelly_position_size(win_rate, avg_win, avg_loss, portfolio_value)

    return {
        "var_95_pct": round(var_95 * 100, 2),
        "var_99_pct": round(var_99 * 100, 2),
        "daily_pnl_pct": round(daily_pnl_pct, 2),
        "circuit_breaker": circuit,
        "correlation_risk": corr,
        "kelly_position_sizes": kelly_sizes,
        "open_positions": len(positions),
        "max_positions": 3,
    }
