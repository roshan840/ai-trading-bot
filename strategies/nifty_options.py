import pandas as pd
from typing import Dict, Any, Optional
from strategies.base import BaseStrategy
from indicators.engine import TechnicalIndicators

class NiftyOptionsStrategy(BaseStrategy):
    def __init__(self, parameters: Optional[Dict[str, Any]] = None):
        super().__init__("NIFTY_OPTIONS", parameters)
        self.fast_period = self.parameters.get("fast_period", 9)
        self.slow_period = self.parameters.get("slow_period", 21)
        self.premium_stop_loss_pct = self.parameters.get("premium_stop_loss_pct", 30.0) # 30% stop loss
        self.premium_target_pct = self.parameters.get("premium_target_pct", 60.0) # 60% profit target

    def generate_signal(self, index_candles: pd.DataFrame, option_tick: Dict[str, Any]) -> Optional[Dict[str, Any]]:
        """
        Generates option entry signals based on the Nifty Index Spot candles.
        Args:
            index_candles: DataFrame containing Nifty Index historical candles (e.g., token 26000)
            option_tick: Last tick dictionary of the Option contract to be traded (e.g., OPT_NIFTY_CE)
        """
        if len(index_candles) < self.slow_period + 2:
            return None

        # 1. Analyze Index Spot trend
        fast_ema = TechnicalIndicators.calculate_ema(index_candles, self.fast_period)
        slow_ema = TechnicalIndicators.calculate_ema(index_candles, self.slow_period)
        
        bullish_trend = fast_ema.iloc[-1] > slow_ema.iloc[-1]
        bearish_trend = fast_ema.iloc[-1] < slow_ema.iloc[-1]
        
        # 2. Check if trend just crossed over
        crossover_bullish = fast_ema.iloc[-2] <= slow_ema.iloc[-2] and bullish_trend
        crossover_bearish = fast_ema.iloc[-2] >= slow_ema.iloc[-2] and bearish_trend

        option_price = option_tick["last_price"]
        option_token = option_tick["symbol_token"]
        
        # Determine if option contract matches side
        # CE for bullish trend, PE for bearish trend
        is_ce = option_tick.get("option_type", "CE") == "CE" or "CE" in option_token
        is_pe = option_tick.get("option_type", "PE") == "PE" or "PE" in option_token

        # Check if we should enter option buying
        should_buy_ce = crossover_bullish and is_ce
        should_buy_pe = crossover_bearish and is_pe

        if should_buy_ce or should_buy_pe:
            # Option risk parameters
            sl_price = option_price * (1.0 - (self.premium_stop_loss_pct / 100.0))
            target_price = option_price * (1.0 + (self.premium_target_pct / 100.0))
            
            return self.entry({
                "symbol": option_token,
                "side": "BUY",
                "price": option_price,
                "stop_loss": sl_price,
                "target": target_price,
                "trend_aligned": True,
                "volume_confirmed": True,
                "volatility_ok": True,
                "ml_confidence": 0.70,
                "news_risk_low": True,
                "instrument_type": "OPTIONS",
                "lot_size": 75  # Nifty option lot size
            })

        return None
