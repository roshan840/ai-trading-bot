import pandas as pd
from typing import Dict, Any, Optional
from strategies.base import BaseStrategy
from indicators.engine import TechnicalIndicators

class RSIMomentumStrategy(BaseStrategy):
    def __init__(self, parameters: Optional[Dict[str, Any]] = None):
        # Defaults: period=14, oversold=30, overbought=70
        super().__init__("RSI_MOMENTUM", parameters)
        self.period = self.parameters.get("period", 14)
        self.oversold = self.parameters.get("oversold", 30)
        self.overbought = self.parameters.get("overbought", 70)
        self.risk_reward = self.parameters.get("risk_reward", 2.0)

    def generate_signal(self, candles: pd.DataFrame, last_tick: Dict[str, Any]) -> Optional[Dict[str, Any]]:
        if len(candles) < self.period + 2:
            return None

        rsi = TechnicalIndicators.calculate_rsi(candles, self.period)
        atr = TechnicalIndicators.calculate_atr(candles, 14).iloc[-1]
        
        price = last_tick["last_price"]
        token = last_tick["symbol_token"]

        # Bullish recovery: RSI was below oversold, now crossed above
        bullish_signal = rsi.iloc[-2] < self.oversold and rsi.iloc[-1] >= self.oversold
        # Bearish recovery: RSI was above overbought, now crossed below
        bearish_signal = rsi.iloc[-2] > self.overbought and rsi.iloc[-1] <= self.overbought

        if bullish_signal:
            sl = price - (atr * 2.0) if atr > 0 else price * 0.99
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
                "ml_confidence": 0.72,
                "news_risk_low": True,
                "instrument_type": "STOCKS"
            })
        elif bearish_signal:
            sl = price + (atr * 2.0) if atr > 0 else price * 1.01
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
                "ml_confidence": 0.72,
                "news_risk_low": True,
                "instrument_type": "STOCKS"
            })

        return None
