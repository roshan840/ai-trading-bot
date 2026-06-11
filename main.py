import asyncio
import logging
from contextlib import asynccontextmanager
from typing import Dict, Any, List
from fastapi import FastAPI, Depends, WebSocket, WebSocketDisconnect, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from sqlalchemy import select, update
from sqlalchemy.ext.asyncio import AsyncSession

# Core imports
from config.settings import settings
from utils.logger import setup_logging
from database.connection import get_db_session, engine, Base
from database.models import Symbol, Order, Position, Signal, Strategy, RiskEvent, Trade
from brokers.kotak_neo.auth import KotakNeoAuth
from brokers.kotak_neo.orders import KotakNeoOrders
from brokers.kotak_neo.positions import KotakNeoPositions
from brokers.kotak_neo.market_data import KotakNeoMarketData
from brokers.kotak_neo.websocket import KotakNeoWebsocket
from market.feed_manager import MarketFeedManager
from market.symbol_manager import SymbolManager
from market.candle_builder import CandleBuilder
from risk.risk_manager import RiskManager
from execution.order_manager import OrderManager
from execution.execution_engine import ExecutionEngine
from paper_trading.simulator import PaperTradingSimulator
from notifications.telegram_bot import TelegramAlertBot
from scheduler.task_scheduler import SessionScheduler
from ai.llm_client import OllamaClient
from ai.market_analyzer import MarketAnalyzer
from ai.trade_explainer import TradeExplainer
from backtesting.backtest_engine import HistoricalBacktester
from strategies.ema_crossover import EMACrossoverStrategy
from strategies.rsi_momentum import RSIMomentumStrategy
from strategies.breakout import BreakoutStrategy
from strategies.supertrend import SuperTrendStrategy

# Initialize Logging
setup_logging()
logger = logging.getLogger("TradingBot")

# Core Engine Globals
auth = KotakNeoAuth()
broker_orders = KotakNeoOrders(auth)
broker_positions = KotakNeoPositions(auth)
market_data = KotakNeoMarketData(auth)
ws_client = KotakNeoWebsocket()
feed_manager = MarketFeedManager(ws_client)
symbol_manager = SymbolManager()
risk_manager = RiskManager()
order_manager = OrderManager()
simulator = PaperTradingSimulator(initial_balance=1000000.0)
telegram_bot = TelegramAlertBot()
llm_client = OllamaClient()
market_analyzer = MarketAnalyzer(llm_client)
trade_explainer = TradeExplainer(llm_client)

execution_engine = ExecutionEngine(
    risk_manager=risk_manager,
    order_manager=order_manager,
    simulator=simulator,
    broker_orders=broker_orders,
    telegram_bot=telegram_bot
)

scheduler = SessionScheduler(auth, execution_engine, symbol_manager, lambda: get_db_session().__anext__())

# Active WebSockets clients tracking
class ConnectionManager:
    def __init__(self):
        self.active_connections: List[WebSocket] = []

    async def connect(self, websocket: WebSocket):
        await websocket.accept()
        self.active_connections.append(websocket)

    def disconnect(self, websocket: WebSocket):
        self.active_connections.remove(websocket)

    async def broadcast(self, message: Dict[str, Any]):
        for connection in self.active_connections:
            try:
                await connection.send_json(message)
            except Exception:
                pass

manager = ConnectionManager()

# Tick handler to route to candle builders and simulator
def handle_incoming_tick(tick: Dict[str, Any]):
    # Update simulator
    simulator.on_tick(tick)
    # Broadcast to frontend websockets
    asyncio.create_task(manager.broadcast({
        "type": "TICK",
        "data": tick
    }))

# Lifespan Handler
@asynccontextmanager
async def lifespan(app: FastAPI):
    # 1. Initialize DB tables
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)
    logger.info("Database schema initialized.")

    # 2. Populate Symbol cache
    async with async_session_factory() as db:
        await symbol_manager.load_symbols_cache(db)
        # Register default strategies in database if not exist
        for strat_name in ["EMA_CROSSOVER", "RSI_MOMENTUM", "BREAKOUT", "SUPERTREND", "NIFTY_OPTIONS"]:
            stmt = select(Strategy).where(Strategy.name == strat_name)
            result = await db.execute(stmt)
            if not result.scalar():
                db.add(Strategy(name=strat_name, description=f"{strat_name} strategy automated engine"))
        await db.commit()

    # 3. Connect Market Data stream
    tokens = await symbol_manager.get_all_tokens()
    feed_manager.subscribe_to_ticks(handle_incoming_tick)
    await feed_manager.start_feed(tokens)

    # 4. Start telegram updates polling
    async def kill_switch_action(activate: bool):
        settings.EMERGENCY_KILL_SWITCH = activate
        if activate:
            simulator.square_off_all()
            # Square off database positions
            async with async_session_factory() as db:
                await db.execute(update(Position).values(quantity=0, unrealized_pnl=0.0))
                await db.commit()
            logger.critical("EMERGENCY KILL SWITCH TRIGGERED.")

    async def status_action() -> str:
        eq = simulator.get_equity()
        margin = simulator.get_margin_utilization()
        pos = len(simulator.get_positions())
        return f"Mode: {settings.TRADING_MODE}\nEquity: {eq:.2f} INR\nActive Positions: {pos}\nMargin Utilized: {margin:.2f}%\nKill Switch: {settings.EMERGENCY_KILL_SWITCH}"

    telegram_bot.start_polling(kill_switch_action, status_action)

    # 5. Start scheduler routines
    await scheduler.start()

    yield
    
    # Shutdown steps
    await feed_manager.ws.stop()
    await telegram_bot.stop_polling()
    await scheduler.stop()

# Helper session factory
from database.connection import async_session_factory

app = FastAPI(title="AI Quantitative Trading Bot", version="1.0.0", lifespan=lifespan)

# CORS
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# API ENDPOINTS
@app.get("/api/status")
async def get_status():
    return {
        "trading_mode": settings.TRADING_MODE,
        "emergency_kill_switch": settings.EMERGENCY_KILL_SWITCH,
        "max_daily_loss_pct": settings.MAX_DAILY_LOSS_PCT,
        "max_drawdown_pct": settings.MAX_DRAWDOWN_PCT,
        "max_open_positions": settings.MAX_OPEN_POSITIONS,
        "consecutive_loss_limit": settings.CONSECUTIVE_LOSS_LIMIT,
        "margin_utilization_pct": simulator.get_margin_utilization()
    }

@app.post("/api/kill")
async def activate_kill_switch():
    settings.EMERGENCY_KILL_SWITCH = True
    simulator.square_off_all()
    async with async_session_factory() as db:
        await db.execute(update(Position).values(quantity=0, unrealized_pnl=0.0))
        await db.commit()
        await order_manager.log_risk_event(db, "KILL_SWITCH", "Emergency kill switch triggered by user.", "CRITICAL", "SQUARED_OFF_POSITIONS")
    return {"status": "SUCCESS", "message": "Emergency Kill Switch Activated."}

@app.post("/api/resume")
async def deactivate_kill_switch():
    settings.EMERGENCY_KILL_SWITCH = False
    return {"status": "SUCCESS", "message": "Trading resumed. Safety parameters re-enabled."}

@app.get("/api/positions")
async def get_positions(db: AsyncSession = Depends(get_db_session)):
    if settings.TRADING_MODE == "PAPER":
        return simulator.get_positions()
    else:
        # Load from DB for live mode
        stmt = select(Position).where(Position.quantity != 0)
        result = await db.execute(stmt)
        return result.scalars().all()

@app.get("/api/orders")
async def get_orders(db: AsyncSession = Depends(get_db_session)):
    if settings.TRADING_MODE == "PAPER":
        return simulator.get_orders()
    else:
        stmt = select(Order).order_by(Order.created_at.desc()).limit(50)
        result = await db.execute(stmt)
        return result.scalars().all()

@app.get("/api/pnl")
async def get_pnl():
    if settings.TRADING_MODE == "PAPER":
        positions = simulator.get_positions()
        unrealized = sum(p["unrealized_pnl"] for p in positions)
        realized = sum(p["realized_pnl"] for p in positions)
        equity = simulator.get_equity()
        return {
            "unrealized_pnl": unrealized,
            "realized_pnl": realized,
            "equity": equity,
            "balance": simulator.balance
        }
    return {
        "unrealized_pnl": 0.0,
        "realized_pnl": 0.0,
        "equity": 1000000.0,
        "balance": 1000000.0
    }

@app.get("/api/strategies")
async def list_strategies(db: AsyncSession = Depends(get_db_session)):
    stmt = select(Strategy)
    result = await db.execute(stmt)
    return result.scalars().all()

@app.post("/api/strategies/{strategy_id}/toggle")
async def toggle_strategy(strategy_id: int, db: AsyncSession = Depends(get_db_session)):
    stmt = select(Strategy).where(Strategy.id == strategy_id)
    result = await db.execute(stmt)
    strat = result.scalar_one_or_none()
    if not strat:
        raise HTTPException(status_code=404, detail="Strategy not found")
        
    strat.is_active = not strat.is_active
    await db.commit()
    return {"status": "SUCCESS", "is_active": strat.is_active}

@app.get("/api/risk-events")
async def get_risk_events(db: AsyncSession = Depends(get_db_session)):
    stmt = select(RiskEvent).order_by(RiskEvent.timestamp.desc()).limit(20)
    result = await db.execute(stmt)
    return result.scalars().all()

@app.get("/api/market-analysis/{token}")
async def fetch_market_analysis(token: str, db: AsyncSession = Depends(get_db_session)):
    # Fetch recent candles from DB to feed LLM
    symbol = await symbol_manager.get_symbol(token)
    if not symbol:
        raise HTTPException(status_code=404, detail="Symbol not found")
        
    # Generate mock df for candles
    raw_candles = await market_data.get_historical_candles(token, symbol.exchange, "5m", 2)
    if not raw_candles:
        return {"commentary": "No candle data available for analysis."}
        
    df = pd.DataFrame(raw_candles)
    analysis = await market_analyzer.analyze_market_regime(symbol.symbol, df)
    return analysis

@app.post("/api/backtest")
async def run_backtest_endpoint(strategy_name: str, days: int = 5):
    # Map strategies
    strats = {
        "EMA_CROSSOVER": EMACrossoverStrategy(),
        "RSI_MOMENTUM": RSIMomentumStrategy(),
        "BREAKOUT": BreakoutStrategy(),
        "SUPERTREND": SuperTrendStrategy()
    }
    
    if strategy_name not in strats:
        raise HTTPException(status_code=400, detail="Invalid strategy name")
        
    strat = strats[strategy_name]
    
    # 1. Fetch candles
    raw_candles = await market_data.get_historical_candles("26000", "NSE", "5m", days)
    if not raw_candles:
        raise HTTPException(status_code=500, detail="Failed to fetch historical backtest candles")
        
    df = pd.DataFrame(raw_candles)
    df["timestamp"] = pd.to_datetime(df["timestamp"])
    df.set_index("timestamp", inplace=True)
    
    # 2. Run Backtest
    tester = HistoricalBacktester(initial_capital=100000.0)
    result = tester.run_backtest(strat, df)
    
    return result

# WEBSOCKET FOR DASHBOARD LIVE STREAMS
@app.websocket("/api/ws")
async def websocket_endpoint(websocket: WebSocket):
    await manager.connect(websocket)
    try:
        while True:
            # Receive instructions from frontend (e.g. subscribe to custom symbol quotes)
            data = await websocket.receive_json()
            if data.get("action") == "SUBSCRIBE":
                tokens = data.get("tokens", [])
                await feed_manager.subscribe_more(tokens)
    except WebSocketDisconnect:
        manager.disconnect(websocket)
