import logging
from typing import Dict, Any, Tuple

logger = logging.getLogger(__name__)

class TradeValidator:
    @staticmethod
    def validate_signal(signal: Dict[str, Any]) -> Tuple[bool, str]:
        """
        Validates the structure and parameter ranges of a signal.
        Returns:
            (is_valid, reason)
        """
        required_keys = ["symbol", "side", "price", "stop_loss", "target"]
        for key in required_keys:
            if key not in signal or signal[key] is None:
                return False, f"Missing required key: {key}"

        side = signal["side"].upper()
        if side not in ["BUY", "SELL"]:
            return False, f"Invalid trading side: {side}"

        price = float(signal["price"])
        sl = float(signal["stop_loss"])
        target = float(signal["target"])

        if price <= 0:
            return False, f"Invalid price: {price}"
        if sl <= 0:
            return False, f"Invalid stop loss: {sl}"
        if target <= 0:
            return False, f"Invalid target: {target}"

        # Logic checks
        if side == "BUY":
            if sl >= price:
                return False, f"BUY Stop Loss {sl} must be below Entry Price {price}"
            if target <= price:
                return False, f"BUY Target {target} must be above Entry Price {price}"
        elif side == "SELL":
            if sl <= price:
                return False, f"SELL Stop Loss {sl} must be above Entry Price {price}"
            if target >= price:
                return False, f"SELL Target {target} must be below Entry Price {price}"

        return True, "Valid signal parameters"
