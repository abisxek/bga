from dotenv import load_dotenv
import os

load_dotenv()

BYBIT_API_KEY = os.getenv("BYBIT_API_KEY", "")
BYBIT_API_SECRET = os.getenv("BYBIT_API_SECRET", "")
BYBIT_TESTNET = os.getenv("BYBIT_TESTNET", "true").lower() == "true"

SEPOLIA_RPC_URL = os.getenv("SEPOLIA_RPC_URL", "")
DEPLOYER_PRIVATE_KEY = os.getenv("DEPLOYER_PRIVATE_KEY", "")
CONTRACT_ADDRESS = os.getenv("CONTRACT_ADDRESS", "")

DATABASE_URL = os.getenv("DATABASE_URL", "sqlite:///./equitrade.db")
SIGNAL_INTERVAL_SECONDS = int(os.getenv("SIGNAL_INTERVAL_SECONDS", "60"))
MAX_DAILY_LOSS_PCT = float(os.getenv("MAX_DAILY_LOSS_PCT", "2.0"))
MAX_POSITION_SIZE_PCT = float(os.getenv("MAX_POSITION_SIZE_PCT", "10.0"))
KELLY_FRACTION = float(os.getenv("KELLY_FRACTION", "0.25"))

# Bybit testnet only has liquid price data for BTC and ETH.
# SOL/BNB have flat prices on testnet (no real traders), causing models to fail.
# Switch to all 4 on mainnet: ["BTCUSDT", "ETHUSDT", "SOLUSDT", "BNBUSDT"]
TRADING_SYMBOLS = ["BTCUSDT", "ETHUSDT"] if BYBIT_TESTNET else ["BTCUSDT", "ETHUSDT", "SOLUSDT", "BNBUSDT"]
KLINE_INTERVAL = "1"  # 1-minute candles
HISTORY_LIMIT = 500   # bars for model training
