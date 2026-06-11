import pytest
from sqlalchemy.ext.asyncio import create_async_engine, async_sessionmaker, AsyncSession
from database.connection import Base
from risk.risk_manager import RiskManager
from risk.position_sizer import PositionSizer
from risk.scoring import TradeScoringEngine
from risk.regime_mapper import RegimeMapper

@pytest.mark.asyncio
async def test_risk_scoring_logic():
    """Verify that scoring maps correctly to position multipliers and rejections."""
    # Low score: Trend not aligned, no volume, no news, etc.
    score_rejected = TradeScoringEngine.score_trade(
        trend_aligned=False,
        volume_confirmed=False,
        volatility_ok=False,
        ml_confidence=0.4,
        regime_aligned=False,
        news_risk_low=False
    )
    assert score_rejected < 60.0
    assert TradeScoringEngine.get_position_multiplier(score_rejected) == 0.0

    # High score
    score_normal = TradeScoringEngine.score_trade(
        trend_aligned=True,
        volume_confirmed=True,
        volatility_ok=True,
        ml_confidence=0.9,
        regime_aligned=True,
        news_risk_low=True
    )
    assert score_normal > 80.0
    assert TradeScoringEngine.get_position_multiplier(score_normal) == 1.0

def test_position_sizer_lots():
    """Verify sizer rounds down to nearest lot size for options and futures."""
    sizer = PositionSizer()
    equity = 100000.0  # 1 Lakh capital
    entry_price = 100.0
    # Stop loss at 90.0 (risk per share = 10.0)
    # Risk per trade is 1% of 100k = 1000 INR
    # Allowed shares = 1000 / 10 = 100 shares
    
    # Check Stocks (No lot roundings)
    qty_stocks = sizer.calculate_quantity(equity, entry_price, 90.0, "STOCKS", lot_size=1)
    assert qty_stocks == 100

    # Check Options with lot size 75 (Should round down to 1 lot = 75 shares)
    qty_options = sizer.calculate_quantity(equity, entry_price, 90.0, "OPTIONS", lot_size=75)
    # Note: options risk limit is 0.5% = 500 INR. Max shares = 500 / 10 = 50.
    # 50 shares is less than 75, so lot rounding down yields 0 shares.
    assert qty_options == 0

    # Test options with higher capital to permit 1 lot
    qty_options_high = sizer.calculate_quantity(1000000.0, entry_price, 90.0, "OPTIONS", lot_size=75)
    # 0.5% of 1M = 5000 INR. Max shares = 5000 / 10 = 500.
    # 500 / 75 = 6.66. Rounds down to 6 lots = 450 shares.
    assert qty_options_high == 450

def test_regime_mapper():
    """Verify strategy blocks during sideways markets."""
    assert RegimeMapper.is_strategy_allowed("MEAN_REVERSION", "SIDEWAYS") is True
    assert RegimeMapper.is_strategy_allowed("BREAKOUT", "SIDEWAYS") is False
    assert RegimeMapper.is_strategy_allowed("EMA_CROSSOVER", "BULL") is True
