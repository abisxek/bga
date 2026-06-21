import asyncio
import json
import logging
from typing import Dict, Set
from fastapi import WebSocket

logger = logging.getLogger(__name__)


class WSManager:
    """Broadcast manager for real-time price, signal, and portfolio updates."""

    def __init__(self):
        self.connections: Set[WebSocket] = set()
        self._lock = asyncio.Lock()

    async def connect(self, ws: WebSocket):
        await ws.accept()
        async with self._lock:
            self.connections.add(ws)
        logger.info(f"WS client connected — total: {len(self.connections)}")

    async def disconnect(self, ws: WebSocket):
        async with self._lock:
            self.connections.discard(ws)
        logger.info(f"WS client disconnected — total: {len(self.connections)}")

    async def broadcast(self, message: dict):
        if not self.connections:
            return
        payload = json.dumps(message)
        dead = set()
        async with self._lock:
            targets = set(self.connections)
        for ws in targets:
            try:
                await ws.send_text(payload)
            except Exception:
                dead.add(ws)
        if dead:
            async with self._lock:
                self.connections -= dead

    async def broadcast_price(self, symbol: str, price: float, change_pct: float):
        await self.broadcast({"type": "price", "symbol": symbol, "price": price, "change_pct": change_pct})

    async def broadcast_signal(self, signal: dict):
        await self.broadcast({"type": "signal", **signal})

    async def broadcast_portfolio(self, portfolio: dict):
        await self.broadcast({"type": "portfolio", **portfolio})

    async def broadcast_candle(self, symbol: str, candle: dict):
        """Push a single OHLCV bar. The frontend calls series.update() which
        either updates the forming bar (same timestamp) or appends a new one."""
        await self.broadcast({"type": "candle", "symbol": symbol, **candle})


ws_manager = WSManager()
