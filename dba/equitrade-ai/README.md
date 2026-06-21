# EquiTrade AI

**Democratising institutional-grade trading signals for everyone.**

Built for the [Blockchain for Good Alliance (BGA)](https://bgaalliance.org) AI Trading & Strategy Track hackathon. EquiTrade AI gives retail traders access to the same quantitative signals used by professional desks — with full AI explainability and immutable on-chain audit trails.

---

## What It Does

- **AI Signal Engine** — XGBoost ensemble trained on 30 technical features, filtered by a momentum layer and a market regime detector (Bull / Bear / Sideways). Generates BUY / SELL / HOLD signals every 60 seconds for BTC/USDT and ETH/USDT on Bybit Testnet.
- **SHAP Explainability** — Every signal comes with plain-English reasons: *"RSI is oversold — price may bounce"*, *"MACD just crossed bullish"*. No black boxes.
- **On-Chain Audit** — Signals are hashed (SHA-256) and recorded to a Solidity smart contract (`StrategyAudit.sol`) on Ethereum Sepolia. Anyone can verify a signal didn't change after the fact.
- **Risk Management** — Fractional Kelly Criterion position sizing, parametric VaR (95% + 99%), daily loss circuit breaker (2%), and correlation warnings for BTC+ETH long exposure.
- **Walk-Forward Backtest** — TimeSeriesSplit backtesting with Sharpe, Sortino, max drawdown, and win-rate metrics.
- **Real-Time Dashboard** — WebSocket-driven live candlestick chart, signal cards, portfolio tracker, and risk monitor. No page refresh needed.

---

## Architecture

```
equitrade-ai/
├── backend/          # FastAPI + SQLite + XGBoost + SHAP + pybit
├── frontend/         # Next.js 14 + Tailwind CSS + lightweight-charts
└── contracts/        # Hardhat + Solidity (Ethereum Sepolia)
```

| Layer | Stack |
|---|---|
| API | FastAPI, SQLAlchemy, SQLite |
| AI | XGBoost, SHAP, pandas-ta, scikit-learn |
| Trading | pybit (Bybit Testnet) |
| On-chain | Solidity 0.8.20, Hardhat, web3.py, ethers.js v6 |
| Frontend | Next.js 14 App Router, Tailwind CSS, lightweight-charts v5, Recharts |
| Real-time | WebSocket (native FastAPI) |

---

## Quick Start

### 1. Backend

```bash
cd backend
python -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt

cp .env.example .env
# Edit .env — add your Bybit Testnet API key + secret
# Get one free at: https://testnet.bybit.com → Account → API Management

uvicorn main:app --reload --port 8000
```

Models train automatically on startup (~30 s). The API is live at `http://localhost:8000`.

### 2. Smart Contract (optional — enables on-chain audit)

```bash
cd contracts
npm install
npx hardhat test                                      # 7/7 tests pass
npx hardhat run scripts/deploy.js --network sepolia   # deploy to Sepolia
# Set CONTRACT_ADDRESS + DEPLOYER_PRIVATE_KEY in backend/.env
```

### 3. Frontend

```bash
cd frontend
npm install
# Optional: copy .env.local.example → .env.local and set NEXT_PUBLIC_CONTRACT_ADDRESS
npm run dev
```

Open **http://localhost:3000**

---

## Key Endpoints

| Method | Path | Description |
|---|---|---|
| `GET` | `/api/market/klines` | OHLCV candlestick data |
| `GET` | `/api/signals/latest` | Latest AI signal per symbol |
| `GET` | `/api/signals/history` | Paginated signal history |
| `POST` | `/api/signals/generate` | Trigger on-demand signal |
| `GET` | `/api/portfolio` | Positions, balance, P&L |
| `POST` | `/api/trade` | Place paper trade |
| `GET` | `/api/risk` | VaR, Kelly sizes, circuit breaker |
| `GET` | `/api/backtest` | Walk-forward backtest results |
| `GET` | `/api/audit` | Off-chain + on-chain audit log |
| `WS` | `/ws` | Real-time price / signal / portfolio feed |

---

## Judging Criteria

| Criterion | Points | Implementation |
|---|---|---|
| BGA Ethos | 20 | Information Parity Initiative banner, zero-fee retail access to institutional signals, democratised quant tools |
| AI Innovation | 20 | XGBoost ensemble + SHAP TreeExplainer + market regime detector + momentum filter + walk-forward backtester |
| Strategy & Risk | 15 | Fractional Kelly sizing, parametric VaR (95%/99%), 2% daily loss circuit breaker, BTC/ETH correlation warning |
| Transparency | 15 | `StrategyAudit.sol` on Sepolia — every signal hash immutably recorded; in-browser verification via ethers.js |
| Real-World Impact | 10 | Paper trading sandbox for retail learning, plain-English AI explanations, no financial knowledge required |
| UX | 10 | Professional dark terminal UI, live candlestick chart, mobile-responsive, tooltips for every metric |
| Demo Quality | 10 | Live Bybit Testnet feed, WebSocket candle updates, backtest equity curve, Etherscan audit links |

---

## Smart Contract

`StrategyAudit.sol` (Solidity 0.8.20) stores a tamper-proof record of every trading signal:

```solidity
function recordSignal(
    string calldata symbol,
    string calldata direction,
    uint8  confidence,
    string calldata topReasons,
    bytes32 dataHash
) external onlyOwner { ... }

function verifySignal(bytes32 dataHash) external view returns (bool) { ... }
```

The frontend's Audit Log page lets anyone paste a signal hash and verify it on-chain — no trust required.

---

## Environment Variables

```env
# backend/.env
BYBIT_API_KEY=your_testnet_key
BYBIT_API_SECRET=your_testnet_secret
BYBIT_TESTNET=true

# Optional — on-chain audit
SEPOLIA_RPC_URL=https://rpc.sepolia.org
DEPLOYER_PRIVATE_KEY=0x...
CONTRACT_ADDRESS=0x...
```

---

## License

MIT
