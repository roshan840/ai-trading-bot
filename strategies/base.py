import pandas as pd
from typing import Dict, Any, Optional
from abc import ABC, abstractmethod

class BaseStrategy(ABC):
    def __init__(self, name: str, parameters: Optional[Dict[str, Any]] = None):
        self.name = name
        self.parameters = parameters or {}

    @abstractmethod
    def generate_signal(self, candles: pd.DataFrame, last_tick: Dict[str, Any]) -> Optional[Dict[str, Any]]:
        """
        Evaluates candles and last tick to generate a signal.
        Returns:
            dict containing: symbol, side, price, stop_loss, target, trend_aligned, volume_confirmed, volatility_ok, ml_confidence, news_risk_low
            or None if no signal generated.
        """
        pass

    def entry(self, signal: Dict[str, Any]) -> Dict[str, Any]:
        """Formats the entry signal parameters."""
        signal["action"] = "ENTRY"
        signal["strategy_name"] = self.name
        return signal

    def exit(self, signal: Dict[str, Any]) -> Dict[str, Any]:
        """Formats the exit signal parameters."""
        signal["action"] = "EXIT"
        signal["strategy_name"] = self.name
        return signal
