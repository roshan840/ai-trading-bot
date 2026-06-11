import httpx
import logging
import pandas as pd
from datetime import datetime, timedelta
from typing import Dict, List, Optional, Any
from brokers.kotak_neo.auth import KotakNeoAuth
from config.settings import settings

logger = logging.getLogger(__name__)

class KotakNeoMarketData:
    def __init__(self, auth: KotakNeoAuth):
        self.auth = auth

    async def get_quote(self, symbol_token: str, exchange: str = "NSE") -> Dict[str, Any]:
        """Gets real-time price quote for a symbol."""
        if settings.TRADING_MODE == "PAPER":
            # Return mock quote
            return {
                "symbol_token": symbol_token,
                "last_price": 22500.0,  # Mock Nifty price
                "bid": 22495.0,
                "ask": 22505.0,
                "volume": 100000,
                "open_interest": 50000.0,
                "timestamp": datetime.now().isoformat()
            }

        try:
            headers = await self.auth.get_headers()
            url = f"https://neotradeapi.kotaksecurities.com/v1/marketdata/quote/{exchange}/{symbol_token}"
            
            async with httpx.AsyncClient() as client:
                response = await client.get(url, headers=headers, timeout=10.0)
                if response.status_code == 200:
                    data = response.json().get("data", {})
                    return {
                        "symbol_token": symbol_token,
                        "last_price": float(data.get("lastPrice", 0)),
                        "bid": float(data.get("bidPrice", 0)),
                        "ask": float(data.get("askPrice", 0)),
                        "volume": int(data.get("volume", 0)),
                        "open_interest": float(data.get("oi", 0)),
                        "timestamp": datetime.now().isoformat()
                    }
                else:
                    logger.error(f"Failed to get quote: {response.text}")
                    return {}
        except Exception as e:
            logger.error(f"Error in get_quote: {e}")
            return {}

    async def get_historical_candles(self, 
                                     symbol_token: str, 
                                     exchange: str, 
                                     interval: str = "5m", 
                                     days_back: int = 5) -> List[Dict[str, Any]]:
        """
        Fetches historical candles for backtesting or model feature feeding.
        Returns candles as a list of dicts with keys: timestamp, open, high, low, close, volume.
        """
        if settings.TRADING_MODE == "PAPER":
            # Generate simulated candles for testing
            candles = []
            current_time = datetime.now() - timedelta(days=days_back)
            base_price = 22000.0 if "NIFTY" in symbol_token or symbol_token == "26000" else 2500.0
            
            # Create candles at interval
            minutes_step = 1 if interval == "1m" else (5 if interval == "5m" else 15)
            steps = max((days_back * 375) // minutes_step, 50)
            
            import random
            for i in range(steps):
                current_time += timedelta(minutes=minutes_step)
                change = random.normalvariate(0, 5.0)
                open_p = base_price
                close_p = base_price + change
                high_p = max(open_p, close_p) + abs(random.normalvariate(0, 3.0))
                low_p = min(open_p, close_p) - abs(random.normalvariate(0, 3.0))
                volume = random.randint(1000, 50000)
                
                candles.append({
                    "timestamp": current_time.isoformat(),
                    "open": open_p,
                    "high": high_p,
                    "low": low_p,
                    "close": close_p,
                    "volume": volume,
                    "open_interest": 10000 + i * 10
                })
                base_price = close_p
            return candles

        try:
            headers = await self.auth.get_headers()
            to_date = datetime.now().strftime("%d-%m-%Y")
            from_date = (datetime.now() - timedelta(days=days_back)).strftime("%d-%m-%Y")
            
            # Kotak Neo historical API URL
            url = f"https://neotradeapi.kotaksecurities.com/v1/marketdata/historical/{exchange}/{symbol_token}/{interval}"
            params = {
                "fromDate": from_date,
                "toDate": to_date
            }
            
            async with httpx.AsyncClient() as client:
                response = await client.get(url, headers=headers, params=params, timeout=15.0)
                if response.status_code == 200:
                    raw_candles = response.json().get("data", {}).get("candles", [])
                    candles = []
                    for c in raw_candles:
                        # Raw format mapping based on Neo API response
                        candles.append({
                            "timestamp": c[0], # "2026-06-11T09:15:00+05:30"
                            "open": float(c[1]),
                            "high": float(c[2]),
                            "low": float(c[3]),
                            "close": float(c[4]),
                            "volume": int(c[5]),
                            "open_interest": float(c[6]) if len(c) > 6 else 0.0
                        })
                    return candles
                else:
                    logger.error(f"Failed to fetch historical candles: {response.text}")
                    return []
        except Exception as e:
            logger.error(f"Error in get_historical_candles: {e}")
            return []
