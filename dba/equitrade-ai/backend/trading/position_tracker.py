from datetime import datetime, timezone, date
from typing import Dict, Optional
from config import MAX_DAILY_LOSS_PCT
import logging

logger = logging.getLogger(__name__)


class PositionTracker:
    """In-memory position and P&L tracker with circuit-breaker logic."""

    def __init__(self, initial_balance: float = 10000.0):
        self.initial_balance = initial_balance
        self.balance = initial_balance
        self.positions: Dict[str, dict] = {}
        self.daily_realized_pnl: float = 0.0
        self.daily_reset_date: date = date.today()
        self.circuit_breaker_blocked: bool = False
        self.circuit_breaker_reason: str = ""

    def _check_daily_reset(self):
        today = date.today()
        if today != self.daily_reset_date:
            self.daily_realized_pnl = 0.0
            self.daily_reset_date = today
            self.circuit_breaker_blocked = False
            self.circuit_breaker_reason = ""

    def update_price(self, symbol: str, price: float):
        self._check_daily_reset()
        if symbol in self.positions:
            pos = self.positions[symbol]
            if pos["side"] == "long":
                pos["unrealized_pnl"] = (price - pos["entry_price"]) * pos["qty"]
            else:
                pos["unrealized_pnl"] = (pos["entry_price"] - price) * pos["qty"]
            pos["current_price"] = price

    def open_position(self, symbol: str, side: str, qty: float, price: float) -> bool:
        self._check_daily_reset()
        if self.circuit_breaker_blocked:
            logger.warning(f"Circuit breaker active — refusing to open {symbol}")
            return False
        if symbol in self.positions:
            logger.warning(f"Position already open for {symbol} — close it first")
            return False
        cost = qty * price
        if cost > self.balance:
            logger.warning(f"Insufficient balance for {symbol}")
            return False
        self.positions[symbol] = {
            "symbol": symbol,
            "side": side,
            "qty": qty,
            "entry_price": price,
            "current_price": price,
            "unrealized_pnl": 0.0,
            "opened_at": datetime.now(timezone.utc).isoformat(),
        }
        self.balance -= cost
        return True

    def close_position(self, symbol: str, price: float) -> Optional[float]:
        self._check_daily_reset()
        if symbol not in self.positions:
            return None
        pos = self.positions.pop(symbol)
        if pos["side"] == "long":
            pnl = (price - pos["entry_price"]) * pos["qty"]
        else:
            pnl = (pos["entry_price"] - price) * pos["qty"]
        self.balance += pos["qty"] * price
        self.daily_realized_pnl += pnl
        self._check_circuit_breaker()
        return pnl

    def _check_circuit_breaker(self):
        if self.initial_balance <= 0 or MAX_DAILY_LOSS_PCT <= 0:
            return
        loss_pct = (-self.daily_realized_pnl / self.initial_balance) * 100
        if loss_pct >= MAX_DAILY_LOSS_PCT and not self.circuit_breaker_blocked:
            self.circuit_breaker_blocked = True
            self.circuit_breaker_reason = (
                f"Daily loss of {loss_pct:.2f}% exceeded limit of {MAX_DAILY_LOSS_PCT}%"
            )
            logger.warning(f"CIRCUIT BREAKER: {self.circuit_breaker_reason}")

    def get_portfolio_summary(self) -> dict:
        self._check_daily_reset()
        unrealized = sum(p["unrealized_pnl"] for p in self.positions.values())
        total_value = self.balance + sum(
            p["qty"] * p["current_price"] for p in self.positions.values()
        )
        return {
            "balance": round(self.balance, 2),
            "total_value": round(total_value, 2),
            "daily_realized_pnl": round(self.daily_realized_pnl, 2),
            "unrealized_pnl": round(unrealized, 2),
            "total_pnl": round(self.daily_realized_pnl + unrealized, 2),
            "positions": list(self.positions.values()),
            "circuit_breaker": {
                "blocked": self.circuit_breaker_blocked,
                "reason": self.circuit_breaker_reason,
            },
        }
