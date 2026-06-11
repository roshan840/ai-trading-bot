# 🤖 AI-Powered Automated Trading Bot — Kotak Neo API

<div align="center">

![Python](https://img.shields.io/badge/Python-3.12+-blue?logo=python)
![FastAPI](https://img.shields.io/badge/FastAPI-0.110-green?logo=fastapi)
![PostgreSQL](https://img.shields.io/badge/PostgreSQL-15-blue?logo=postgresql)
![XGBoost](https://img.shields.io/badge/XGBoost-ML-orange?logo=xgboost)
![DeepSeek](https://img.shields.io/badge/DeepSeek--R1-LLM-purple)
![Docker](https://img.shields.io/badge/Docker-Compose-blue?logo=docker)
![License](https://img.shields.io/badge/License-MIT-green)

**Enterprise-grade, modular, AI-powered algorithmic trading system for Indian markets.**

</div>

---

## 🏗 Architecture

```
Market Data (Kotak Neo WebSocket)
        │
        ▼
  Strategy Engine  ──→  ML Model (XGBoost)
        │
        ▼
  Risk Engine  ◄── [Highest Authority — Deterministic Rules + Scoring]
        │
        ▼
  Order Execution  ──→  Paper Simulator / Kotak Neo REST API
        
LLM (DeepSeek-R1 via Ollama)
  ├─ Market Analysis & Trend Classification
  ├─ Trade Post-Mortems & Explanations
  └─ Risk Suggestions Only (never executes orders)
```

---

## ✨ Features

| Module | Description |
|--------|-------------|
| 🏦 **Kotak Neo Integration** | Auth, WebSocket feed, historical candles, orders, positions |
| 📊 **Market Data Engine** | Tick ingestion, OHLCV candle builder, symbol manager |
| 📈 **Technical Indicators** | EMA, RSI, MACD, ATR, VWAP, Bollinger Bands, SuperTrend |
| ⚡ **Strategy Engine** | EMA Crossover, RSI Momentum, Breakout, SuperTrend, Nifty Options |
| 🛡 **Deterministic Risk Engine** | Scoring (out of 100), kill switch rules, regime-aware blocking |
| 📚 **Risk Knowledge Base** | JSON rules for stocks, futures, options, psychology |
| 🤖 **XGBoost ML Layer** | Predicts buy/sell probability with confidence scores |
| 🧠 **DeepSeek-R1 LLM** | Market analysis, trade explanations, journal summaries |
| 📄 **Experience Database** | Post-trade lessons stored in `knowledge/experience/` |
| 🧪 **Backtesting Engine** | CAGR, Sharpe/Sortino, Win Rate, Profit Factor |
| 📝 **Paper Trading** | Full virtual matching engine with P&L tracking |
| 🎛 **Trading Dashboard** | Dark-mode HTML/React UI with TradingView Lightweight Charts |
| 📲 **Telegram Bot** | Alerts + remote `/kill`, `/resume`, `/status`, `/pnl` commands |
| 🐳 **Docker Deployment** | One-command stack with Postgres, Redis, Ollama, FastAPI |
| 📡 **Prometheus Metrics** | Equity gauge, position count, risk breach counters |

---

## 🗂 Project Structure

```
ai-trading-bot/
├── config/          # Pydantic settings
├── database/        # SQLAlchemy models + connection
├── brokers/
│   └── kotak_neo/   # Auth, WebSocket, market data, orders, positions
├── market/          # Feed manager, candle builder, symbol manager, scanner
├── indicators/      # Technical indicators engine
├── strategies/      # EMA, RSI, Breakout, SuperTrend, Nifty Options
├── ai/              # XGBoost predictor, trainer, DeepSeek-R1 LLM client
├── knowledge/       # JSON rules: stocks, futures, options, risk, psychology
│   └── experience/  # Auto-generated trade post-mortems
├── risk/            # Risk manager, position sizer, stop loss, regime mapper, scoring
├── execution/       # Execution engine, order manager, trade validator, retry handler
├── backtesting/     # Backtest engine, metrics, reports
├── paper_trading/   # Paper trading simulator
├── notifications/   # Telegram bot
├── monitoring/      # Prometheus metrics
├── scheduler/       # SOD/EOD task scheduler
├── utils/           # Logger, datetime helpers
├── tests/           # pytest test suite (13 tests)
├── dashboard/       # React/TypeScript + TradingView dashboard
├── main.py          # FastAPI application entry point
├── Dockerfile
└── docker-compose.yml
```

---

## 🚀 Quick Start

### 1. Clone & Install
```bash
git clone https://github.com/roshan317/ai-trading-bot.git
cd ai-trading-bot

pip install -r requirements.txt
```

### 2. Configure Environment
```bash
copy .env.example .env
# Edit .env with your Kotak Neo credentials and Telegram token
```

### 3. Run (Paper Trading Mode — Safe by Default)
```bash
# Start Postgres & Redis (or use Docker):
docker-compose up -d postgres redis

# Run the trading bot
uvicorn main:app --reload --host 0.0.0.0 --port 8000
```

### 4. Open Dashboard
Open [`dashboard/index.html`](dashboard/index.html) in your browser — it auto-connects to `http://localhost:8000`.

### 5. Full Docker Stack
```bash
docker-compose up -d --build
# Pull DeepSeek-R1 into Ollama
docker exec -it trading_ollama ollama pull deepseek-r1:8b
```

---

## 🛡 Risk Architecture

Every trade signal flows through:

```
Signal Generated
      ↓
1.  Global Kill Switch Check
2.  Market Hours Validation
3.  Margin Utilization Limit
4.  Daily Loss Limit (2%)
5.  Max Drawdown Check (10%)
6.  Consecutive Loss Limit (3)
7.  Market Regime Validation
8.  Trade Scoring (out of 100)
      ↓
   Score < 60 → REJECTED
   Score 60-80 → SMALL POSITION (50%)
   Score > 80 → NORMAL POSITION (100%)
      ↓
Position Sizing (ATR-based, lot-rounded)
      ↓
Order Execution (Paper or Live)
```

### Kill Switch Conditions
| Condition | Action |
|---|---|
| Daily Loss > 2% | Lock trading + square off |
| 3 Consecutive Losses | Halt active strategy |
| Drawdown > 10% | Deactivate until manual review |
| Margin Utilization > 80% | Block new entries |
| Broker API Failure | Emergency pause |

---

## 🧪 Testing

```bash
python -m pytest
# 13 passed in ~24s
```

Covers: Broker auth, market data mocks, indicator calculations, strategy signal generation, risk scoring, position sizing, regime mapping, execution pipeline, ML feature engineering, and LLM fallbacks.

---

## ⚠️ Important Safety Notes

- **Default mode is PAPER TRADING** — no real orders are placed.
- Set `TRADING_MODE=LIVE` in `.env` **only** when broker is connected and all risk checks are validated.
- The LLM (DeepSeek-R1) is **strictly read-only** — it cannot place orders, modify stop losses, or override risk controls.
- Never commit your real `.env` file with credentials.

---

## 📜 License

MIT License — see [LICENSE](LICENSE)

---

<div align="center">
Built with ❤️ for Indian Markets | Kotak Neo API | Python 3.12 | FastAPI | XGBoost | DeepSeek-R1
</div>
