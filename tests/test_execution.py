import pytest
from unittest.mock import AsyncMock, MagicMock
from execution.execution_engine import ExecutionEngine
from execution.order_manager import OrderManager
from risk.risk_manager import RiskManager
from paper_trading.simulator import PaperTradingSimulator
from brokers.kotak_neo.orders import KotakNeoOrders
from config.settings import settings

@pytest.mark.asyncio
async def test_execution_engine_paper_fill():
    """Verify that a valid signal is successfully routed and filled in PAPER mode."""
    settings.TRADING_MODE = "PAPER"
    settings.EMERGENCY_KILL_SWITCH = False
    
    # Mock database session
    mock_db = AsyncMock()
    mock_result = MagicMock()
    mock_result.scalar.return_value = 0.0
    mock_result.scalar_one_or_none.return_value = None
    mock_db.execute.return_value = mock_result
    
    # Mock dependencies
    risk_mgr = RiskManager()
    order_mgr = MagicMock()
    order_mgr.create_signal_record = AsyncMock(return_value=MagicMock(id=1))
    order_mgr.create_order_record = AsyncMock()
    order_mgr.update_order_status = AsyncMock()
    order_mgr.record_position = AsyncMock()
    order_mgr.record_trade_fill = AsyncMock()
    
    simulator = PaperTradingSimulator(initial_balance=100000.0)
    broker_orders = MagicMock()
    
    engine = ExecutionEngine(
        risk_manager=risk_mgr,
        order_manager=order_mgr,
        simulator=simulator,
        broker_orders=broker_orders
    )
    
    # Valid buy signal
    signal = {
        "symbol": "SBIN",
        "symbol_name": "SBIN EQ",
        "strategy_name": "EMA_CROSSOVER",
        "side": "BUY",
        "price": 600.0,
        "stop_loss": 580.0,
        "target": 640.0,
        "ml_confidence": 0.85,
        "instrument_type": "STOCKS",
        "exchange": "NSE"
    }
    
    res = await engine.execute_trade_signal(
        db=mock_db,
        signal=signal,
        starting_capital=100000.0,
        current_equity=100000.0,
        available_margin=100000.0,
        margin_utilized_pct=0.0,
        volatility_regime="NORMAL",
        market_regime="BULL"
    )
    
    assert res["status"] == "FILLED"
    assert "order_id" in res
    assert res["qty"] > 0
    
    # Verify order manager was called to log the transactions
    order_mgr.create_signal_record.assert_called_once()
    order_mgr.create_order_record.assert_called_once()
    order_mgr.update_order_status.assert_called_once()
