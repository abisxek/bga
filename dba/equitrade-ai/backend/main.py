import asyncio
import hashlib
import json
import logging
import os
from contextlib import asynccontextmanager
from datetime import datetime, timezone
from typing import Optional

from fastapi import Depends, FastAPI, WebSocket, WebSocketDisconnect
from fastapi.middleware.cors import CORSMiddleware
from sqlalchemy.orm import Session

import config
from ai.backtester import run_backtest
from ai.explainer import SignalExplainer
from ai.models import EnsembleModel
from ai.risk_manager import get_risk_summary
from database import Signal, Trade, get_db, init_db
from trading.bybit_client import BybitClient
from trading.position_tracker import PositionTracker
from ws.ws_manager import ws_manager

logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(name)s: %(message)s")
logger = logging.getLogger(__name__)

# --- Global state ---
bybit = BybitClient()
tracker = PositionTracker(initial_balance=10000.0)
models: dict[str, EnsembleModel] = {}
explainers: dict[str, SignalExplainer] = {}
returns_history: list[float] = []

# Optional on-chain audit via web3
chain_enabled = bool(config.SEPOLIA_RPC_URL and config.DEPLOYER_PRIVATE_KEY and config.CONTRACT_ADDRESS)
w3 = None
contract = None

if chain_enabled:
    try:
        from web3 import Web3
        w3 = Web3(Web3.HTTPProvider(config.SEPOLIA_RPC_URL))
        with open(os.path.join(os.path.dirname(__file__), "..", "contracts", "artifacts", "contracts", "StrategyAudit.sol", "StrategyAudit.json")) as f:
            ABI = json.load(f)["abi"]
        contract = w3.eth.contract(address=config.CONTRACT_ADDRESS, abi=ABI)
        logger.info("On-chain audit enabled (Sepolia)")
    except Exception as e:
        logger.warning(f"On-chain audit disabled: {e}")
        chain_enabled = False


async def record_signal_on_chain(signal_id: int, data_hash_hex: str, shap_list: list, symbol: str, direction: str, confidence: float):
    """Send signal to Sepolia StrategyAudit contract (no shared DB session — opens its own)."""
    if not chain_enabled:
        return
    from database import SessionLocal
    db = SessionLocal()
    try:
        top_reasons = json.dumps([r["plain_english"] for r in shap_list[:3]])
        # Use the same SHA-256 hash stored in the DB so the audit log and chain agree.
        data_hash_bytes = bytes.fromhex(data_hash_hex)

        # All web3 calls are synchronous — run them in a thread to avoid blocking the event loop.
        loop = asyncio.get_event_loop()
        def _send():
            acct = w3.eth.account.from_key(config.DEPLOYER_PRIVATE_KEY)
            nonce = w3.eth.get_transaction_count(acct.address)
            tx = contract.functions.recordSignal(
                symbol, direction, int(confidence), top_reasons, data_hash_bytes,
            ).build_transaction({
                "from": acct.address,
                "nonce": nonce,
                "gas": 200000,
                "gasPrice": w3.eth.gas_price,
            })
            signed = acct.sign_transaction(tx)
            return w3.eth.send_raw_transaction(signed.raw_transaction)

        tx_hash = await loop.run_in_executor(None, _send)
        sig = db.query(Signal).filter(Signal.id == signal_id).first()
        if sig:
            sig.on_chain_tx = tx_hash.hex()
            db.commit()
        logger.info(f"On-chain signal recorded: {tx_hash.hex()}")
    except Exception as e:
        logger.error(f"On-chain record failed: {e}")
    finally:
        db.close()


async def signal_loop():
    """Background task: generate signals for all symbols every SIGNAL_INTERVAL_SECONDS."""
    await asyncio.sleep(5)  # wait for app startup
    while True:
        from database import SessionLocal
        db = SessionLocal()
        try:
            for symbol in config.TRADING_SYMBOLS:
                try:
                    df = bybit.get_klines(symbol, config.KLINE_INTERVAL, config.HISTORY_LIMIT)
                    if df.empty:
                        continue

                    model = models.get(symbol)
                    if model is None:
                        continue

                    result = model.predict(df)
                    shap_list = explainers[symbol].explain(
                        result.get("features_snapshot", {}), result["direction"]
                    )

                    # Compute data hash for verification
                    top_reasons_str = json.dumps([r["plain_english"] for r in shap_list[:3]])
                    raw = f"{symbol}{result['direction']}{result['confidence']}{top_reasons_str}"
                    data_hash = hashlib.sha256(raw.encode()).hexdigest()

                    sig = Signal(
                        symbol=symbol,
                        direction=result["direction"],
                        confidence=result["confidence"],
                        regime=result["regime"],
                        shap_json=json.dumps(shap_list),
                        data_hash=data_hash,
                    )
                    db.add(sig)
                    db.commit()
                    db.refresh(sig)

                    asyncio.create_task(record_signal_on_chain(
                        sig.id, data_hash, shap_list, symbol,
                        result["direction"], result["confidence"],
                    ))

                    # Update price
                    ticker = bybit.get_ticker(symbol)
                    price = float(ticker.get("lastPrice", 0))
                    change = float(ticker.get("price24hPcnt", 0)) * 100
                    tracker.update_price(symbol, price)

                    # Track returns — skip NaN (can occur on first bar or flat prices)
                    if price > 0:
                        ret = df["close"].pct_change().iloc[-1]
                        if ret == ret:  # NaN != NaN
                            returns_history.append(float(ret))
                            if len(returns_history) > 500:
                                returns_history.pop(0)

                    # Broadcast live candle updates so the chart updates in real-time.
                    # We send the last two bars: the closed bar (index -2) to
                    # finalise it, then the forming bar (index -1) as the new tip.
                    for bar in df.iloc[-2:].itertuples():
                        await ws_manager.broadcast_candle(symbol, {
                            "time": int(bar.timestamp.timestamp()),
                            "open": float(bar.open),
                            "high": float(bar.high),
                            "low": float(bar.low),
                            "close": float(bar.close),
                        })

                    # Broadcast via WebSocket
                    await ws_manager.broadcast_price(symbol, price, round(change, 2))
                    await ws_manager.broadcast_signal({
                        "symbol": symbol,
                        "direction": result["direction"],
                        "confidence": result["confidence"],
                        "regime": result["regime"],
                        "shap": shap_list,
                        "signal_id": sig.id,
                        "data_hash": data_hash,
                        "timestamp": sig.timestamp.isoformat(),
                    })

                except Exception as e:
                    logger.error(f"Signal loop error for {symbol}: {e}")

            # Broadcast portfolio
            portfolio = tracker.get_portfolio_summary()
            await ws_manager.broadcast_portfolio(portfolio)

        finally:
            db.close()

        await asyncio.sleep(config.SIGNAL_INTERVAL_SECONDS)


async def train_models():
    """Train/load models for all symbols at startup."""
    for symbol in config.TRADING_SYMBOLS:
        model = EnsembleModel(symbol)
        if not model.load():
            logger.info(f"Training model for {symbol}...")
            df = bybit.get_klines(symbol, config.KLINE_INTERVAL, config.HISTORY_LIMIT)
            if not df.empty:
                model.train(df)
            else:
                logger.warning(f"No data for {symbol}, model untrained")
        models[symbol] = model
        explainers[symbol] = SignalExplainer(model)
        logger.info(f"Model ready for {symbol} (trained={model.trained})")


@asynccontextmanager
async def lifespan(app: FastAPI):
    init_db()
    await train_models()
    loop_task = asyncio.create_task(signal_loop())
    yield
    loop_task.cancel()


app = FastAPI(title="EquiTrade AI", version="1.0.0", lifespan=lifespan)
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)


# --- REST endpoints ---

@app.get("/api/market/klines")
def get_klines(symbol: str = "BTCUSDT", interval: str = "1", limit: int = 200):
    df = bybit.get_klines(symbol, interval, limit)
    if df.empty:
        return {"candles": []}
    records = df[["timestamp", "open", "high", "low", "close", "volume"]].copy()
    records["timestamp"] = records["timestamp"].astype(str)
    return {"candles": records.to_dict(orient="records")}


@app.get("/api/signals/latest")
def get_latest_signals(db: Session = Depends(get_db)):
    results = []
    for symbol in config.TRADING_SYMBOLS:
        sig = (
            db.query(Signal)
            .filter(Signal.symbol == symbol)
            .order_by(Signal.timestamp.desc())
            .first()
        )
        if sig:
            results.append({
                "id": sig.id,
                "symbol": sig.symbol,
                "direction": sig.direction,
                "confidence": sig.confidence,
                "regime": sig.regime,
                "shap": json.loads(sig.shap_json) if sig.shap_json else [],
                "timestamp": sig.timestamp.isoformat(),
                "data_hash": sig.data_hash,
                "on_chain_tx": sig.on_chain_tx,
            })
    return {"signals": results}


@app.get("/api/signals/history")
def get_signal_history(
    symbol: Optional[str] = None,
    limit: int = 50,
    offset: int = 0,
    db: Session = Depends(get_db),
):
    q = db.query(Signal)
    if symbol:
        q = q.filter(Signal.symbol == symbol)
    total = q.count()
    sigs = q.order_by(Signal.timestamp.desc()).offset(offset).limit(limit).all()
    return {
        "total": total,
        "signals": [
            {
                "id": s.id,
                "symbol": s.symbol,
                "direction": s.direction,
                "confidence": s.confidence,
                "regime": s.regime,
                "shap": json.loads(s.shap_json) if s.shap_json else [],
                "timestamp": s.timestamp.isoformat(),
                "data_hash": s.data_hash,
                "on_chain_tx": s.on_chain_tx,
            }
            for s in sigs
        ],
    }


@app.post("/api/signals/generate")
async def trigger_signal(symbol: str = "BTCUSDT", db: Session = Depends(get_db)):
    if symbol not in config.TRADING_SYMBOLS:
        return {"error": f"Symbol {symbol} not supported"}
    model = models.get(symbol)
    if not model:
        return {"error": "Model not ready"}
    df = bybit.get_klines(symbol, config.KLINE_INTERVAL, config.HISTORY_LIMIT)
    result = model.predict(df)
    shap_list = explainers[symbol].explain(result.get("features_snapshot", {}), result["direction"])
    top_reasons_str = json.dumps([r["plain_english"] for r in shap_list[:3]])
    raw = f"{symbol}{result['direction']}{result['confidence']}{top_reasons_str}"
    data_hash = hashlib.sha256(raw.encode()).hexdigest()
    sig = Signal(
        symbol=symbol, direction=result["direction"],
        confidence=result["confidence"], regime=result["regime"],
        shap_json=json.dumps(shap_list), data_hash=data_hash,
    )
    db.add(sig)
    db.commit()
    db.refresh(sig)
    asyncio.create_task(record_signal_on_chain(
        sig.id, data_hash, shap_list, symbol, result["direction"], result["confidence"],
    ))
    return {"signal": {**result, "shap": shap_list, "signal_id": sig.id, "data_hash": data_hash}}


@app.get("/api/portfolio")
def get_portfolio():
    return tracker.get_portfolio_summary()


@app.post("/api/trade")
def place_trade(symbol: str, side: str, qty: float, db: Session = Depends(get_db)):
    if side not in ("Buy", "Sell"):
        return {"error": f"Invalid side '{side}' — must be 'Buy' or 'Sell'"}
    portfolio = tracker.get_portfolio_summary()
    cb = portfolio["circuit_breaker"]
    if cb["blocked"]:
        return {"error": cb["reason"]}
    ticker = bybit.get_ticker(symbol)
    price = float(ticker.get("lastPrice", 0))
    if price == 0:
        return {"error": "Could not fetch price"}
    tracker_side = "long" if side == "Buy" else "short"
    ok = tracker.open_position(symbol, tracker_side, qty, price)
    if not ok:
        return {"error": "Could not open position (insufficient balance or circuit breaker)"}
    trade = Trade(symbol=symbol, side=side, qty=qty, price=price, status="open")
    db.add(trade)
    db.commit()
    result = bybit.place_order(symbol, side, qty)
    return {"trade_id": trade.id, "price": price, "bybit_result": result}


@app.get("/api/risk")
def get_risk():
    portfolio = tracker.get_portfolio_summary()
    return get_risk_summary(
        portfolio_value=portfolio["total_value"],
        daily_pnl=portfolio["daily_realized_pnl"],
        returns_history=returns_history,
        positions={p["symbol"]: p for p in portfolio["positions"]},
    )


@app.get("/api/backtest")
def get_backtest(symbol: str = "BTCUSDT"):
    model = models.get(symbol)
    if not model or not model.trained:
        return {"error": "Model not ready for " + symbol}
    df = bybit.get_klines(symbol, config.KLINE_INTERVAL, 500)
    if df.empty:
        return {"error": "No data available"}
    return run_backtest(df, model)


@app.get("/api/audit")
def get_audit(limit: int = 100, offset: int = 0, db: Session = Depends(get_db)):
    total = db.query(Signal).count()
    sigs = db.query(Signal).order_by(Signal.timestamp.desc()).offset(offset).limit(limit).all()
    return {
        "total": total,
        "chain_enabled": chain_enabled,
        "entries": [
            {
                "id": s.id,
                "timestamp": s.timestamp.isoformat(),
                "symbol": s.symbol,
                "direction": s.direction,
                "confidence": s.confidence,
                "regime": s.regime,
                "top_reason": (json.loads(s.shap_json)[0]["plain_english"] if s.shap_json and json.loads(s.shap_json) else ""),
                "data_hash": s.data_hash,
                "on_chain_tx": s.on_chain_tx,
                "etherscan_url": (f"https://sepolia.etherscan.io/tx/{s.on_chain_tx}" if s.on_chain_tx else None),
            }
            for s in sigs
        ],
    }


@app.get("/api/health")
def health():
    return {
        "status": "ok",
        "models": {sym: models[sym].trained for sym in models},
        "chain_enabled": chain_enabled,
        "bybit_testnet": config.BYBIT_TESTNET,
    }


# --- WebSocket ---

@app.websocket("/ws")
async def websocket_endpoint(ws: WebSocket):
    await ws_manager.connect(ws)
    try:
        while True:
            await ws.receive_text()
    except WebSocketDisconnect:
        await ws_manager.disconnect(ws)
