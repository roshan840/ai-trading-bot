from datetime import datetime
from sqlalchemy import (
    Column, Integer, String, Float, DateTime, Boolean, JSON, ForeignKey, Index, Text
)
from sqlalchemy.orm import relationship
from database.connection import Base

class User(Base):
    __tablename__ = "users"
    
    id = Column(Integer, primary_key=True, index=True)
    username = Column(String(50), unique=True, nullable=False, index=True)
    hashed_password = Column(String(255), nullable=False)
    is_active = Column(Boolean, default=True)
    created_at = Column(DateTime, default=datetime.utcnow)

class Symbol(Base):
    __tablename__ = "symbols"
    
    id = Column(Integer, primary_key=True, index=True)
    token = Column(String(20), unique=True, nullable=False, index=True)  # Kotak Neo symbol token
    symbol = Column(String(50), nullable=False, index=True)              # e.g., NIFTY26JUNFUT
    trading_symbol = Column(String(100), nullable=False)                 # Broker trading symbol
    exchange = Column(String(10), nullable=False)                       # NSE, BSE, NFO, etc.
    lot_size = Column(Integer, default=1)
    instrument_type = Column(String(20))                                 # EQ, FUTSTK, OPTIDX, etc.
    expiry = Column(DateTime, nullable=True)
    strike = Column(Float, nullable=True)
    option_type = Column(String(5), nullable=True)                      # CE, PE
    created_at = Column(DateTime, default=datetime.utcnow)

class Candle(Base):
    __tablename__ = "candles"
    
    id = Column(Integer, primary_key=True, index=True)
    symbol_token = Column(String(20), ForeignKey("symbols.token"), nullable=False, index=True)
    timestamp = Column(DateTime, nullable=False, index=True)
    interval = Column(String(5), nullable=False, index=True)             # 1m, 5m, 15m, 1d
    open = Column(Float, nullable=False)
    high = Column(Float, nullable=False)
    low = Column(Float, nullable=False)
    close = Column(Float, nullable=False)
    volume = Column(Float, default=0.0)
    open_interest = Column(Float, default=0.0)
    created_at = Column(DateTime, default=datetime.utcnow)
    
    __table_args__ = (
        Index("idx_candle_token_time", "symbol_token", "timestamp", "interval", unique=True),
    )

class Strategy(Base):
    __tablename__ = "strategies"
    
    id = Column(Integer, primary_key=True, index=True)
    name = Column(String(50), unique=True, nullable=False, index=True)
    description = Column(Text)
    is_active = Column(Boolean, default=True)
    allocation_pct = Column(Float, default=20.0)  # Allocated capital %
    parameters = Column(JSON, default=dict)       # Strategy configs
    created_at = Column(DateTime, default=datetime.utcnow)

class Signal(Base):
    __tablename__ = "signals"
    
    id = Column(Integer, primary_key=True, index=True)
    strategy_name = Column(String(50), ForeignKey("strategies.name"), nullable=False, index=True)
    symbol_token = Column(String(20), ForeignKey("symbols.token"), nullable=False, index=True)
    timestamp = Column(DateTime, default=datetime.utcnow, index=True)
    side = Column(String(10), nullable=False)                            # BUY, SELL
    price = Column(Float, nullable=False)
    target = Column(Float, nullable=True)
    stop_loss = Column(Float, nullable=True)
    confidence_score = Column(Float, default=0.0)                        # From ML
    risk_score = Column(Float, default=0.0)                              # Out of 100
    status = Column(String(20), default="PENDING")                       # PENDING, APPROVED, REJECTED
    reason = Column(String(255))
    
    strategy = relationship("Strategy")

class Order(Base):
    __tablename__ = "orders"
    
    id = Column(Integer, primary_key=True, index=True)
    signal_id = Column(Integer, ForeignKey("signals.id"), nullable=True)
    broker_order_id = Column(String(50), unique=True, nullable=True, index=True)
    symbol_token = Column(String(20), ForeignKey("symbols.token"), nullable=False)
    side = Column(String(10), nullable=False)                            # BUY, SELL
    order_type = Column(String(10), nullable=False)                      # LMT, MKT, SL-LMT, SL-MKT
    quantity = Column(Integer, nullable=False)
    price = Column(Float, nullable=False)
    trigger_price = Column(Float, default=0.0)
    status = Column(String(20), default="PENDING")                       # PENDING, SUBMITTED, FILLED, REJECTED, CANCELLED
    average_price = Column(Float, default=0.0)
    filled_quantity = Column(Integer, default=0)
    rejection_reason = Column(String(255))
    trading_mode = Column(String(10), default="PAPER")                   # PAPER, LIVE
    created_at = Column(DateTime, default=datetime.utcnow, index=True)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

class Trade(Base):
    __tablename__ = "trades"
    
    id = Column(Integer, primary_key=True, index=True)
    strategy_name = Column(String(50), ForeignKey("strategies.name"), nullable=False)
    symbol_token = Column(String(20), ForeignKey("symbols.token"), nullable=False)
    side = Column(String(10), nullable=False)                            # BUY, SELL (entry side)
    entry_time = Column(DateTime, nullable=False, index=True)
    entry_price = Column(Float, nullable=False)
    entry_quantity = Column(Integer, nullable=False)
    exit_time = Column(DateTime, nullable=True, index=True)
    exit_price = Column(Float, nullable=True)
    exit_quantity = Column(Integer, default=0)
    status = Column(String(20), default="OPEN")                          # OPEN, CLOSED
    pnl = Column(Float, default=0.0)                                     # Realized P&L
    risk_reward_ratio = Column(Float, nullable=True)
    llm_commentary = Column(Text, nullable=True)                         # DeepSeek explanation
    created_at = Column(DateTime, default=datetime.utcnow)

class Position(Base):
    __tablename__ = "positions"
    
    id = Column(Integer, primary_key=True, index=True)
    symbol_token = Column(String(20), ForeignKey("symbols.token"), unique=True, nullable=False, index=True)
    symbol = Column(String(50), nullable=False)
    quantity = Column(Integer, default=0)                                # Net quantity (positive for long, negative for short)
    average_price = Column(Float, default=0.0)
    current_price = Column(Float, default=0.0)
    unrealized_pnl = Column(Float, default=0.0)
    realized_pnl = Column(Float, default=0.0)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

class RiskEvent(Base):
    __tablename__ = "risk_events"
    
    id = Column(Integer, primary_key=True, index=True)
    timestamp = Column(DateTime, default=datetime.utcnow, index=True)
    event_type = Column(String(50), nullable=False)                      # e.g., DAILY_LOSS_BREACH, DRAWDOWN_BREACH, MAX_POSITIONS_BREACH, KILL_SWITCH
    message = Column(Text, nullable=False)
    severity = Column(String(20), default="HIGH")                        # INFO, WARNING, CRITICAL
    action_taken = Column(String(100))                                   # e.g., LOCKED_TRADING, SQUARED_OFF_POSITIONS

class DailyMetric(Base):
    __tablename__ = "daily_metrics"
    
    id = Column(Integer, primary_key=True, index=True)
    date = Column(DateTime, unique=True, nullable=False, index=True)
    capital_start = Column(Float, nullable=False)
    capital_end = Column(Float, nullable=False)
    realized_pnl = Column(Float, default=0.0)
    unrealized_pnl = Column(Float, default=0.0)
    total_trades = Column(Integer, default=0)
    win_rate = Column(Float, default=0.0)
    max_drawdown = Column(Float, default=0.0)
    created_at = Column(DateTime, default=datetime.utcnow)
