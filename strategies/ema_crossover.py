import pandas as pd
from typing import Dict, Any, Optional
from strategies.base import BaseStrategy
from indicators.engine import TechnicalIndicators

class EMACrossoverStrategy(BaseStrategy):
    def __init__(self, parameters: Optional[Dict[str, Any]] = None):
        # Defaults: fast=20, slow=50
        super().__init__("EMA_CROSSOVER", parameters)
        self.fast_period = self.parameters.get("fast_period", 20)
        self.slow_period = self.parameters.get("slow_period", 50)
        self.atr_multiplier = self.parameters.get("atr_multiplier", 2.0)
        self.risk_reward = self.parameters.get("risk_reward", 2.0)

    def generate_signal(self, candles: pd.DataFrame, last_tick: Dict[str, Any]) -> Optional[Dict[str, Any]]:
        if len(candles) < self.slow_period + 2:
            return None

        # Calculate Indicators
        fast_ema = TechnicalIndicators.calculate_ema(candles, self.fast_period)
        slow_ema = TechnicalIndicators.calculate_ema(candles, self.slow_period)
        atr = TechnicalIndicators.calculate_atr(candles, 14).iloc[-1]
        
        # Crossover logic
        # Buy: fast crossed above slow
        bullish_cross = fast_ema.iloc[-2] <= slow_ema.iloc[-2] and fast_ema.iloc[-1] > slow_ema.iloc[-1]
        # Sell: fast crossed below slow
        bearish_cross = fast_ema.iloc[-2] >= slow_ema.iloc[-2] and fast_ema.iloc[-1] < slow_ema.iloc[-1]

        price = last_tick["last_price"]
        token = last_tick["symbol_token"]

        if bullish_cross:
            sl = price - (atr * self.atr_multiplier) if atr > 0 else price * 0.98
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
                "ml_confidence": 0.75,
                "news_risk_low": True,
                "instrument_type": "STOCKS"
            })
            
        elif bearish_cross:
            sl = price + (atr * self.atr_multiplier) if atr > 0 else price * 1.02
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
                "ml_confidence": 0.75,
                "news_risk_low": True,
                "instrument_type": "STOCKS"
            })

        return None
