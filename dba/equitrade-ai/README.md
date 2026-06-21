# EquiTrade AI

AI-powered trading platform with full transparency and on-chain verification. Built for the BGA AI Trading & Strategy Track.

## Quick Start

### 1. Backend
```bash
cd backend
cp .env.example .env
# Fill in BYBIT_API_KEY, BYBIT_API_SECRET from https://testnet.bybit.com
pip install -r requirements.txt
uvicorn main:app --reload --port 8000
```
Models train automatically at startup (~30 seconds).

### 2. Smart Contract (optional, for on-chain audit)
```bash
cd contracts
npm install
npx hardhat test                                    # run tests
npx hardhat run scripts/deploy.js --network sepolia # deploy to Sepolia
# CONTRACT_ADDRESS is auto-written to backend/.env
```

### 3. Frontend
```bash
cd frontend
cp .env.local.example .env.local
# Set NEXT_PUBLIC_CONTRACT_ADDRESS if you deployed the contract
npm install
npm run dev
```

Open http://localhost:3000

## Architecture
- **AI Engine**: XGBoost ensemble + momentum filter + regime detector + SHAP explainability
- **Risk**: Kelly Criterion position sizing + VaR + circuit breakers + correlation warnings
- **Trading**: Bybit Testnet paper trading via `pybit`
- **Audit**: Every signal logged on-chain (Sepolia) via `StrategyAudit.sol` + off-chain SQLite
- **Real-time**: WebSocket feed for live prices, signals, and portfolio updates

## Judging Criteria Coverage
| Criterion | Implementation |
|---|---|
| BGA Ethos (20pts) | Info parity banner, retail-first UX, no-fee access to institutional signals |
| AI Innovation (20pts) | XGBoost + SHAP + regime detector + momentum filter + backtester |
| Strategy & Risk (15pts) | Kelly sizing, VaR, circuit breakers, correlation risk, anti-manipulation |
| Transparency (15pts) | On-chain StrategyAudit.sol + hash verification + full SHAP audit log |
| Real-world Impact (10pts) | Paper trading for retail learning, democratised signal access |
| UX (10pts) | Dark dashboard, plain-English explanations, mobile-responsive |
| Demo Quality (10pts) | Live Bybit testnet, WebSocket updates, backtest engine |
