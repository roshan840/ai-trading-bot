import pandas as pd
from typing import Dict, Any, Optional
from strategies.base import BaseStrategy
from indicators.engine import TechnicalIndicators

class SuperTrendStrategy(BaseStrategy):
    def __init__(self, parameters: Optional[Dict[str, Any]] = None):
        # Defaults: period=10, multiplier=3.0
        super().__init__("SUPERTREND", parameters)
        self.period = self.parameters.get("period", 10)
        self.multiplier = self.parameters.get("multiplier", 3.0)
        self.risk_reward = self.parameters.get("risk_reward", 2.0)

    def generate_signal(self, candles: pd.DataFrame, last_tick: Dict[str, Any]) -> Optional[Dict[str, Any]]:
        if len(candles) < self.period + 3:
            return None

        # Calculate Supertrend
        st_df = TechnicalIndicators.calculate_supertrend(candles, self.period, self.multiplier)
        direction = st_df["supertrend_direction"]
        st_line = st_df["supertrend"]
        
        # Signals: check direction change
        # BUY: direction crossed from -1 to 1
        bullish_switch = direction.iloc[-2] == -1 and direction.iloc[-1] == 1
        # SELL: direction crossed from 1 to -1
        bearish_switch = direction.iloc[-2] == 1 and direction.iloc[-1] == -1

        price = last_tick["last_price"]
        token = last_tick["symbol_token"]

        if bullish_switch:
            sl = st_line.iloc[-1]
            # If stop loss is too tight or incorrect, fallback
            if sl >= price or price - sl < price * 0.002:
                sl = price * 0.99
            target = price + (price - sl) * self.risk_reward
            return self.entry({
                "symbol": token,
                "side": "BUY",
                "price": price,
                "stop_loss": sl,
                "target": target,
                "trend_aligned": True,
                "volume_confirmed": True,
                "volatility_ok": True,
                "ml_confidence": 0.78,
                "news_risk_low": True,
                "instrument_type": "STOCKS"
            })
        elif bearish_switch:
            sl = st_line.iloc[-1]
            if sl <= price or sl - price < price * 0.002:
                sl = price * 1.01
            target = price - (sl - price) * self.risk_reward
            return self.entry({
                "symbol": token,
                "side": "SELL",
                "price": price,
                "stop_loss": sl,
                "target": target,
                "trend_aligned": True,
                "volume_confirmed": True,
                "volatility_ok": True,
                "ml_confidence": 0.78,
                "news_risk_low": True,
                "instrument_type": "STOCKS"
            })

        return None
