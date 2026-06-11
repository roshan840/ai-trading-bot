import logging
from typing import List, Callable, Dict, Any, Union
from brokers.kotak_neo.websocket import KotakNeoWebsocket

logger = logging.getLogger(__name__)

class MarketFeedManager:
    def __init__(self, websocket_client: KotakNeoWebsocket):
        self.ws = websocket_client
        self.subscribers: List[Callable[[Dict[str, Any]], None]] = []

    def subscribe_to_ticks(self, callback: Callable[[Dict[str, Any]], None]):
        """Registers a callback to receive incoming ticks."""
        if callback not in self.subscribers:
            self.subscribers.append(callback)
            logger.info(f"Registered tick subscriber: {callback.__name__ if hasattr(callback, '__name__') else str(callback)}")

    def unsubscribe_from_ticks(self, callback: Callable[[Dict[str, Any]], None]):
        """Unregisters a callback."""
        if callback in self.subscribers:
            self.subscribers.remove(callback)
            logger.info("Unregistered tick subscriber.")

    async def start_feed(self, initial_tokens: List[str]):
        """Starts the WebSocket connection and subscribes to initial tokens."""
        await self.ws.subscribe(initial_tokens)
        await self.ws.connect(self._handle_raw_tick)
        logger.info("Market Feed Manager started.")

    async def subscribe_more(self, tokens: List[str]):
        """Dynamically subscribes to additional tokens."""
        await self.ws.subscribe(tokens)

    async def unsubscribe_tokens(self, tokens: List[str]):
        """Dynamically unsubscribes from tokens."""
        await self.ws.unsubscribe(tokens)

    async def _handle_raw_tick(self, tick: Dict[str, Any]):
        """Internal callback to route ticks to all registered subscribers."""
        for sub in self.subscribers:
            try:
                sub(tick)
            except Exception as e:
                logger.error(f"Error executing tick subscriber callback: {e}")
