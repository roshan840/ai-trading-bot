import logging

logger = logging.getLogger(__name__)

class StopLossManager:
    @staticmethod
    def calculate_atr_stop_loss(side: str, entry_price: float, atr: float, multiplier: float = 2.0) -> float:
        """Calculates stop loss based on ATR."""
        if atr <= 0:
            # Fallback to 1% stop loss
            return entry_price * 0.99 if side == "BUY" else entry_price * 1.01
            
        atr_offset = atr * multiplier
        if side == "BUY":
            return entry_price - atr_offset
        else:
            return entry_price + atr_offset

    @staticmethod
    def update_trailing_stop_loss(side: str, current_price: float, current_sl: float, trailing_distance: float) -> float:
        """
        Updates the trailing stop loss price if the current price has moved in favor of the trade.
        Never moves the stop loss in a way that increases trade risk.
        """
        if side == "BUY":
            new_sl = current_price - trailing_distance
            # Stop loss can only move UP for a long position
            if new_sl > current_sl:
                logger.info(f"Trailing Long Stop Loss UP: {current_sl:.2f} -> {new_sl:.2f}")
                return new_sl
        else:
            new_sl = current_price + trailing_distance
            # Stop loss can only move DOWN for a short position
            if new_sl < current_sl:
                logger.info(f"Trailing Short Stop Loss DOWN: {current_sl:.2f} -> {new_sl:.2f}")
                return new_sl
                
        return current_sl
