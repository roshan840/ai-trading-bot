import asyncio
import json
import logging
import random
from typing import Callable, List, Dict, Any
import websockets
from config.settings import settings

logger = logging.getLogger(__name__)

class KotakNeoWebsocket:
    def __init__(self):
        self.subscribed_tokens: List[str] = []
        self.callback: Optional[Callable[[Dict[str, Any]], None]] = None
        self.is_running = False
        self.ws_url = "wss://neotradeapi.kotaksecurities.com/apimarketdata/lhs.v1"

    async def connect(self, callback: Callable[[Dict[str, Any]], None]):
        """Connects to the market feed and listens for ticks."""
        self.callback = callback
        self.is_running = True
        
        if settings.TRADING_MODE == "PAPER":
            logger.info("Starting Paper Trading WebSocket Simulation.")
            asyncio.create_task(self._run_simulation())
            return

        # Live websocket implementation
        asyncio.create_task(self._connect_live_loop())

    async def subscribe(self, tokens: List[str]):
        """Subscribes to market ticks for specified symbols."""
        for t in tokens:
            if t not in self.subscribed_tokens:
                self.subscribed_tokens.append(t)
                
        logger.info(f"Subscribed to tokens: {tokens}")
        
        # If live, send subscription payload
        if settings.TRADING_MODE != "PAPER" and self.is_running:
            # Code to send subscription payload over WS
            pass

    async def unsubscribe(self, tokens: List[str]):
        """Unsubscribes from market ticks."""
        self.subscribed_tokens = [t for t in self.subscribed_tokens if t not in tokens]
        logger.info(f"Unsubscribed from tokens: {tokens}")

    async def stop(self):
        """Stops the WebSocket listener."""
        self.is_running = False
        logger.info("WebSocket listener stopped.")

    async def _run_simulation(self):
        """Simulates tick generation for paper trading."""
        prices = {}
        while self.is_running:
            if not self.subscribed_tokens:
                await asyncio.sleep(0.5)
                continue
                
            for token in self.subscribed_tokens:
                if token not in prices:
                    prices[token] = 22500.0 if token in ["NIFTY", "26000"] else 2500.0
                    
                # Walk price randomly
                change = random.normalvariate(0, 1.5)
                prices[token] += change
                
                tick = {
                    "symbol_token": token,
                    "last_price": prices[token],
                    "volume": random.randint(10, 500),
                    "bid": prices[token] - 0.05,
                    "ask": prices[token] + 0.05,
                    "open_interest": 1200000.0 + random.randint(-1000, 1000),
                    "timestamp": asyncio.get_event_loop().time()
                }
                
                if self.callback:
                    if asyncio.iscoroutinefunction(self.callback):
                        await self.callback(tick)
                    else:
                        self.callback(tick)
                        
            await asyncio.sleep(1.0) # Tick interval: 1s

    async def _connect_live_loop(self):
        """Asynchronous reconnect loop for Kotak Neo live feed."""
        retry_delay = 1.0
        while self.is_running:
            try:
                async with websockets.connect(self.ws_url) as ws:
                    logger.info("Connected to Kotak Neo WebSocket Market Feed.")
                    retry_delay = 1.0  # Reset retry delay
                    
                    # 1. Send authentication payload if required
                    # 2. Resubscribe to self.subscribed_tokens
                    
                    while self.is_running:
                        message = await ws.recv()
                        tick = self._parse_live_tick(message)
                        if tick and self.callback:
                            if asyncio.iscoroutinefunction(self.callback):
                                await self.callback(tick)
                            else:
                                self.callback(tick)
            except Exception as e:
                logger.error(f"WebSocket connection error: {e}. Reconnecting in {retry_delay}s...")
                await asyncio.sleep(retry_delay)
                retry_delay = min(retry_delay * 2, 60.0)

    def _parse_live_tick(self, message: Any) -> Optional[Dict[str, Any]]:
        """Parses raw binary/text Kotak Neo packet into a standard dictionary."""
        try:
            # Map Neo binary/JSON message format
            data = json.loads(message)
            return {
                "symbol_token": data.get("tk"),
                "last_price": float(data.get("ltp", 0.0)),
                "volume": int(data.get("v", 0)),
                "bid": float(data.get("bp", 0.0)),
                "ask": float(data.get("sp", 0.0)),
                "open_interest": float(data.get("oi", 0.0)),
                "timestamp": data.get("t")
            }
        except Exception as e:
            logger.error(f"Error parsing live tick: {e}")
            return None
