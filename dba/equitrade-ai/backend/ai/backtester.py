import numpy as np
import pandas as pd
from ai.feature_engineering import compute_features, FEATURE_COLS
import logging

logger = logging.getLogger(__name__)


def run_backtest(df: pd.DataFrame, model, initial_capital: float = 10000.0) -> dict:
    """
    Walk-forward backtest using the trained ensemble model.
    Simulates: enter on BUY signal, exit on SELL/opposite signal or 5-bar hold limit.
    Returns performance metrics.
    """
    features = compute_features(df)
    if features.empty or not model.trained:
        return {"error": "Insufficient data or model not trained"}

    X = features[FEATURE_COLS].values
    proba = model.xgb.predict_proba(X)

    capital = initial_capital
    equity_curve = [capital]
    trades = []
    position = None  # {"entry_price", "entry_idx", "side", "qty"}
    hold_limit = 5

    for i in range(len(features)):
        row = features.iloc[i]
        price = float(row["close"])
        sell_p, hold_p, buy_p = proba[i][0], proba[i][1], proba[i][2]

        # Close open position
        if position is not None:
            bars_held = i - position["entry_idx"]
            should_exit = (
                (position["side"] == "long" and sell_p > 0.45)
                or (position["side"] == "short" and buy_p > 0.45)
                or bars_held >= hold_limit
            )
            if should_exit:
                if position["side"] == "long":
                    pnl = (price - position["entry_price"]) * position["qty"]
                else:
                    pnl = (position["entry_price"] - price) * position["qty"]
                capital += pnl
                trades.append({
                    "entry": position["entry_price"],
                    "exit": price,
                    "side": position["side"],
                    "pnl": pnl,
                    "bars": bars_held,
                    "timestamp": str(row["timestamp"]) if "timestamp" in row else str(i),
                })
                position = None

        equity_curve.append(capital)

        # Enter new position
        if position is None and capital > 0:
            pos_size = capital * 0.05  # 5% of capital per trade
            qty = pos_size / price
            if buy_p > 0.45 and buy_p > sell_p:
                position = {"entry_price": price, "entry_idx": i, "side": "long", "qty": qty}
                capital -= pos_size
            elif sell_p > 0.45 and sell_p > buy_p:
                position = {"entry_price": price, "entry_idx": i, "side": "short", "qty": qty}
                capital -= pos_size  # margin

    # Compute metrics
    equity = np.array(equity_curve)
    returns = np.diff(equity) / equity[:-1]
    total_return = (capital - initial_capital) / initial_capital * 100

    if len(returns) > 1:
        sharpe = float(np.mean(returns) / (np.std(returns) + 1e-9) * np.sqrt(252 * 1440))
        downside = returns[returns < 0]
        sortino = float(np.mean(returns) / (np.std(downside) + 1e-9) * np.sqrt(252 * 1440)) if len(downside) > 0 else 0.0
        drawdowns = equity / np.maximum.accumulate(equity) - 1
        max_drawdown = float(np.min(drawdowns)) * 100
    else:
        sharpe, sortino, max_drawdown = 0.0, 0.0, 0.0

    wins = [t for t in trades if t["pnl"] > 0]
    losses = [t for t in trades if t["pnl"] <= 0]
    win_rate = len(wins) / len(trades) * 100 if trades else 0.0
    avg_win = np.mean([t["pnl"] for t in wins]) if wins else 0.0
    avg_loss = np.mean([t["pnl"] for t in losses]) if losses else 0.0

    return {
        "total_return_pct": round(total_return, 2),
        "sharpe_ratio": round(sharpe, 3),
        "sortino_ratio": round(sortino, 3),
        "max_drawdown_pct": round(max_drawdown, 2),
        "win_rate_pct": round(win_rate, 1),
        "total_trades": len(trades),
        "winning_trades": len(wins),
        "losing_trades": len(losses),
        "avg_win_usdt": round(float(avg_win), 2),
        "avg_loss_usdt": round(float(avg_loss), 2),
        "final_capital": round(capital, 2),
        "equity_curve": [round(e, 2) for e in equity_curve[::10]],  # downsample for UI
        "trades": trades[-20:],  # last 20 trades for display
    }
