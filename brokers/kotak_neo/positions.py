import httpx
import logging
from typing import Dict, List, Any
from brokers.kotak_neo.auth import KotakNeoAuth
from config.settings import settings

logger = logging.getLogger(__name__)

class KotakNeoPositions:
    def __init__(self, auth: KotakNeoAuth):
        self.auth = auth

    async def get_positions(self) -> List[Dict[str, Any]]:
        """Fetches net positions (active trades)."""
        if settings.TRADING_MODE == "PAPER":
            # Return empty or mock list (actual paper positions tracked in DB/Simulator)
            return []

        try:
            headers = await self.auth.get_headers()
            url = "https://neotradeapi.kotaksecurities.com/v1/positions"
            
            async with httpx.AsyncClient() as client:
                response = await client.get(url, headers=headers, timeout=10.0)
                if response.status_code == 200:
                    return response.json().get("data", [])
                else:
                    logger.error(f"Failed to fetch positions: {response.text}")
                    return []
        except Exception as e:
            logger.error(f"Error in get_positions: {e}")
            return []

    async def get_holdings(self) -> List[Dict[str, Any]]:
        """Fetches stock holdings (long term portfolio)."""
        if settings.TRADING_MODE == "PAPER":
            return []

        try:
            headers = await self.auth.get_headers()
            url = "https://neotradeapi.kotaksecurities.com/v1/holdings"
            
            async with httpx.AsyncClient() as client:
                response = await client.get(url, headers=headers, timeout=10.0)
                if response.status_code == 200:
                    return response.json().get("data", [])
                else:
                    logger.error(f"Failed to fetch holdings: {response.text}")
                    return []
        except Exception as e:
            logger.error(f"Error in get_holdings: {e}")
            return []

    async def get_order_book(self) -> List[Dict[str, Any]]:
        """Fetches the broker's current order book status."""
        if settings.TRADING_MODE == "PAPER":
            return []

        try:
            headers = await self.auth.get_headers()
            url = "https://neotradeapi.kotaksecurities.com/v1/orders"
            
            async with httpx.AsyncClient() as client:
                response = await client.get(url, headers=headers, timeout=10.0)
                if response.status_code == 200:
                    return response.json().get("data", [])
                else:
                    logger.error(f"Failed to fetch order book: {response.text}")
                    return []
        except Exception as e:
            logger.error(f"Error in get_order_book: {e}")
            return []
