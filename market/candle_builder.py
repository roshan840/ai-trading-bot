import logging
from datetime import datetime, timedelta
from typing import Dict, Any, Callable, List, Optional

logger = logging.getLogger(__name__)

class CandleBuilder:
    def __init__(self, interval_minutes: int = 5, on_candle_close: Optional[Callable[[Dict[str, Any]], None]] = None):
        self.interval_minutes = interval_minutes
        self.on_candle_close = on_candle_close
        # State stored by symbol: {symbol_token: active_candle_dict}
        self.active_candles: Dict[str, Dict[str, Any]] = {}

    def get_candle_boundary(self, timestamp_seconds: float) -> datetime:
        """Determines the floored starting time for the current candle interval."""
        dt = datetime.fromtimestamp(timestamp_seconds)
        # Floor to interval minutes
        discard = timedelta(
            minutes=dt.minute % self.interval_minutes,
            seconds=dt.second,
            microseconds=dt.microsecond
        )
        return dt - discard

    def process_tick(self, tick: Dict[str, Any]):
        """Processes an incoming tick and updates or closes the active candle."""
        token = tick["symbol_token"]
        price = tick["last_price"]
        volume = tick["volume"]
        oi = tick.get("open_interest", 0.0)
        tick_time = tick["timestamp"] # Epoch timestamp (seconds)

        boundary_start = self.get_candle_boundary(tick_time)
        active = self.active_candles.get(token)

        if not active:
            # Initialize first candle
            self.active_candles[token] = {
                "symbol_token": token,
                "timestamp": boundary_start,
                "open": price,
                "high": price,
                "low": price,
                "close": price,
                "volume": volume,
                "open_interest": oi,
                "interval": f"{self.interval_minutes}m"
            }
            return

        # If tick belongs to current candle
        if active["timestamp"] == boundary_start:
            active["high"] = max(active["high"], price)
            active["low"] = min(active["low"], price)
            active["close"] = price
            active["volume"] += volume
            active["open_interest"] = oi
        else:
            # Tick belongs to a new candle window. Close old candle.
            closed_candle = active.copy()
            
            # Reset active candle to new tick data
            self.active_candles[token] = {
                "symbol_token": token,
                "timestamp": boundary_start,
                "open": price,
                "high": price,
                "low": price,
                "close": price,
                "volume": volume,
                "open_interest": oi,
                "interval": f"{self.interval_minutes}m"
            }
            
            # Fire callback
            if self.on_candle_close:
                try:
                    self.on_candle_close(closed_candle)
                except Exception as e:
                    logger.error(f"Error executing candle close callback: {e}")
