import pandas as pd
from pybit.unified_trading import HTTP
from config import BYBIT_API_KEY, BYBIT_API_SECRET, BYBIT_TESTNET
import logging

logger = logging.getLogger(__name__)


class BybitClient:
    def __init__(self):
        self.client = HTTP(
            testnet=BYBIT_TESTNET,
            api_key=BYBIT_API_KEY,
            api_secret=BYBIT_API_SECRET,
        )

    def get_klines(self, symbol: str, interval: str = "1", limit: int = 500) -> pd.DataFrame:
        try:
            resp = self.client.get_kline(
                category="linear",
                symbol=symbol,
                interval=interval,
                limit=limit,
            )
            rows = resp["result"]["list"]
            df = pd.DataFrame(rows, columns=["timestamp", "open", "high", "low", "close", "volume", "turnover"])
            df = df.astype({
                "timestamp": "int64",
                "open": "float64",
                "high": "float64",
                "low": "float64",
                "close": "float64",
                "volume": "float64",
            })
            df["timestamp"] = pd.to_datetime(df["timestamp"], unit="ms", utc=True)
            df = df.sort_values("timestamp").reset_index(drop=True)
            return df
        except Exception as e:
            logger.error(f"get_klines error for {symbol}: {e}")
            return pd.DataFrame()

    def get_ticker(self, symbol: str) -> dict:
        try:
            resp = self.client.get_tickers(category="linear", symbol=symbol)
            return resp["result"]["list"][0]
        except Exception as e:
            logger.error(f"get_ticker error for {symbol}: {e}")
            return {}

    def get_balance(self) -> dict:
        try:
            resp = self.client.get_wallet_balance(accountType="UNIFIED")
            coins = resp["result"]["list"][0]["coin"]
            usdt = next((c for c in coins if c["coin"] == "USDT"), None)
            if usdt:
                return {
                    "total": float(usdt.get("walletBalance", 0)),
                    "available": float(usdt.get("availableToWithdraw", 0)),
                }
            return {"total": 0.0, "available": 0.0}
        except Exception as e:
            logger.error(f"get_balance error: {e}")
            return {"total": 0.0, "available": 0.0}

    def place_order(self, symbol: str, side: str, qty: float, order_type: str = "Market") -> dict:
        try:
            resp = self.client.place_order(
                category="linear",
                symbol=symbol,
                side=side,
                orderType=order_type,
                qty=str(qty),
                timeInForce="GTC",
            )
            return resp["result"]
        except Exception as e:
            logger.error(f"place_order error for {symbol}: {e}")
            return {"error": str(e)}

    def get_positions(self) -> list:
        try:
            resp = self.client.get_positions(category="linear", settleCoin="USDT")
            return resp["result"]["list"]
        except Exception as e:
            logger.error(f"get_positions error: {e}")
            return []

    def get_order_history(self, symbol: str, limit: int = 50) -> list:
        try:
            resp = self.client.get_order_history(
                category="linear", symbol=symbol, limit=limit
            )
            return resp["result"]["list"]
        except Exception as e:
            logger.error(f"get_order_history error: {e}")
            return []
