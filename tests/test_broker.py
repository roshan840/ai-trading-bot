import pytest
import time
from brokers.kotak_neo.auth import KotakNeoAuth
from brokers.kotak_neo.market_data import KotakNeoMarketData
from config.settings import settings

@pytest.mark.asyncio
async def test_kotak_neo_paper_auth():
    """Verify auth helper runs with mock tokens in paper trading mode."""
    settings.TRADING_MODE = "PAPER"
    auth = KotakNeoAuth()
    success = await auth.login()
    assert success is True
    assert auth.access_token == "mock_paper_access_token_12345"
    
    headers = await auth.get_headers()
    assert "Authorization" in headers
    assert headers["Authorization"] == "Bearer mock_paper_access_token_12345"

@pytest.mark.asyncio
async def test_kotak_neo_market_data_paper():
    """Verify historical data mocks fetch correctly in paper mode."""
    settings.TRADING_MODE = "PAPER"
    auth = KotakNeoAuth()
    await auth.login()
    
    md = KotakNeoMarketData(auth)
    # Fetch 1 day back of 5m candles
    candles = await md.get_historical_candles("26000", "NSE", "5m", 1)
    
    assert len(candles) > 0
    assert "open" in candles[0]
    assert "close" in candles[0]
    assert "high" in candles[0]
    assert "low" in candles[0]
    assert "volume" in candles[0]

@pytest.mark.asyncio
async def test_kotak_neo_quote_paper():
    """Verify live quote mocks fetch correctly in paper mode."""
    settings.TRADING_MODE = "PAPER"
    auth = KotakNeoAuth()
    await auth.login()
    
    md = KotakNeoMarketData(auth)
    quote = await md.get_quote("26000", "NSE")
    
    assert quote["symbol_token"] == "26000"
    assert quote["last_price"] > 0
    assert "bid" in quote
    assert "ask" in quote
