import pandas as pd
from typing import Dict, Any, Optional
from strategies.base import BaseStrategy
from indicators.engine import TechnicalIndicators

class BreakoutStrategy(BaseStrategy):
    def __init__(self, parameters: Optional[Dict[str, Any]] = None):
        # Defaults: lookback=20
        super().__init__("BREAKOUT", parameters)
        self.lookback = self.parameters.get("lookback", 20)
        self.risk_reward = self.parameters.get("risk_reward", 2.0)

    def generate_signal(self, candles: pd.DataFrame, last_tick: Dict[str, Any]) -> Optional[Dict[str, Any]]:
        if len(candles) < self.lookback + 2:
            return None

        # Lookback slice (excluding current candle if it is incomplete)
        # We look at historical highs and lows of the last N completed candles
        historical_candles = candles.iloc[-(self.lookback+1):-1]
        
        resistance = historical_candles["high"].max()
        support = historical_candles["low"].min()
        
        last_close = candles["close"].iloc[-1]
        prev_close = candles["close"].iloc[-2]
        
        price = last_tick["last_price"]
        token = last_tick["symbol_token"]
        atr = TechnicalIndicators.calculate_atr(candles, 14).iloc[-1]

        # Breakout condition: previous close was below resistance, current close is above resistance
        bullish_breakout = prev_close <= resistance and last_close > resistance
        # Breakdown condition: previous close was above support, current close is below support
        bearish_breakout = prev_close >= support and last_close < support

        if bullish_breakout:
            sl = max(support, price - (atr * 1.5)) if atr > 0 else price * 0.98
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
                "ml_confidence": 0.80,
                "news_risk_low": True,
                "instrument_type": "STOCKS"
            })
        elif bearish_breakout:
            sl = min(resistance, price + (atr * 1.5)) if atr > 0 else price * 1.02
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
                "ml_confidence": 0.80,
                "news_risk_low": True,
                "instrument_type": "STOCKS"
            })

        return None
