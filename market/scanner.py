import logging
import pandas as pd
from typing import List, Dict, Any
from indicators.engine import TechnicalIndicators

logger = logging.getLogger(__name__)

class MarketScanner:
    @staticmethod
    def scan_rsi_oversold(symbol_data: Dict[str, pd.DataFrame], threshold: float = 30.0) -> List[str]:
        """Scans and returns symbol tokens where RSI is below threshold (oversold)."""
        matching = []
        for token, df in symbol_data.items():
            if df.empty or len(df) < 15:
                continue
            rsi = TechnicalIndicators.calculate_rsi(df)
            if rsi.iloc[-1] <= threshold:
                matching.append(token)
        return matching

    @staticmethod
    def scan_rsi_overbought(symbol_data: Dict[str, pd.DataFrame], threshold: float = 70.0) -> List[str]:
        """Scans and returns symbol tokens where RSI is above threshold (overbought)."""
        matching = []
        for token, df in symbol_data.items():
            if df.empty or len(df) < 15:
                continue
            rsi = TechnicalIndicators.calculate_rsi(df)
            if rsi.iloc[-1] >= threshold:
                matching.append(token)
        return matching

    @staticmethod
    def scan_ema_crossover(symbol_data: Dict[str, pd.DataFrame]) -> List[str]:
        """Scans for bullish EMA Crossover (EMA 20 crossing above EMA 50)."""
        matching = []
        for token, df in symbol_data.items():
            if df.empty or len(df) < 51:
                continue
            ema_20 = TechnicalIndicators.calculate_ema(df, 20)
            ema_50 = TechnicalIndicators.calculate_ema(df, 50)
            
            # Cross above condition
            if ema_20.iloc[-2] <= ema_50.iloc[-2] and ema_20.iloc[-1] > ema_50.iloc[-1]:
                matching.append(token)
        return matching
