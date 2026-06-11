import pandas as pd
import numpy as np
import logging

try:
    import pandas_ta as ta
    HAS_PANDAS_TA = True
except ImportError:
    HAS_PANDAS_TA = False

logger = logging.getLogger(__name__)

class TechnicalIndicators:
    @staticmethod
    def calculate_ema(df: pd.DataFrame, period: int = 20, column: str = "close") -> pd.Series:
        """Calculates Exponential Moving Average (EMA)."""
        return df[column].ewm(span=period, adjust=False).mean()

    @staticmethod
    def calculate_rsi(df: pd.DataFrame, period: int = 14, column: str = "close") -> pd.Series:
        """Calculates Relative Strength Index (RSI)."""
        delta = df[column].diff()
        gain = (delta.where(delta > 0, 0)).rolling(window=period).mean()
        loss = (-delta.where(delta < 0, 0)).rolling(window=period).mean()
        
        rs = gain / (loss + 1e-10)
        rsi = 100 - (100 / (1 + rs))
        return rsi.fillna(50)

    @staticmethod
    def calculate_macd(df: pd.DataFrame, fast: int = 12, slow: int = 26, signal: int = 9, column: str = "close") -> pd.DataFrame:
        """Calculates MACD, MACD Signal Line, and MACD Histogram."""
        fast_ema = df[column].ewm(span=fast, adjust=False).mean()
        slow_ema = df[column].ewm(span=slow, adjust=False).mean()
        macd = fast_ema - slow_ema
        macd_signal = macd.ewm(span=signal, adjust=False).mean()
        macd_hist = macd - macd_signal
        
        return pd.DataFrame({
            "macd": macd,
            "macd_signal": macd_signal,
            "macd_hist": macd_hist
        })

    @staticmethod
    def calculate_atr(df: pd.DataFrame, period: int = 14) -> pd.Series:
        """Calculates Average True Range (ATR)."""
        high = df["high"]
        low = df["low"]
        close = df["close"]
        
        tr1 = high - low
        tr2 = (high - close.shift(1)).abs()
        tr3 = (low - close.shift(1)).abs()
        
        tr = pd.concat([tr1, tr2, tr3], axis=1).max(axis=1)
        atr = tr.rolling(window=period).mean()
        return atr.fillna(0.0)

    @staticmethod
    def calculate_vwap(df: pd.DataFrame) -> pd.Series:
        """Calculates Volume Weighted Average Price (VWAP)."""
        # Note: True VWAP resets daily. Assuming input DataFrame is loaded with daily session candles.
        typical_price = (df["high"] + df["low"] + df["close"]) / 3.0
        tp_v = typical_price * df["volume"]
        cum_tp_v = tp_v.cumsum()
        cum_v = df["volume"].cumsum()
        return (cum_tp_v / (cum_v + 1e-10)).fillna(df["close"])

    @staticmethod
    def calculate_bollinger_bands(df: pd.DataFrame, period: int = 20, num_std: float = 2.0, column: str = "close") -> pd.DataFrame:
        """Calculates Bollinger Bands (Upper, Middle, Lower)."""
        middle = df[column].rolling(window=period).mean()
        std = df[column].rolling(window=period).std()
        upper = middle + (num_std * std)
        lower = middle - (num_std * std)
        
        return pd.DataFrame({
            "bb_middle": middle,
            "bb_upper": upper,
            "bb_lower": lower
        }).bfill()

    @staticmethod
    def calculate_supertrend(df: pd.DataFrame, period: int = 10, multiplier: float = 3.0) -> pd.DataFrame:
        """Calculates SuperTrend indicator (direction: 1 for long, -1 for short)."""
        high = df["high"]
        low = df["low"]
        close = df["close"]
        
        # Calculate ATR
        atr = TechnicalIndicators.calculate_atr(df, period)
        
        hl2 = (high + low) / 2.0
        basic_upper = hl2 + (multiplier * atr)
        basic_lower = hl2 - (multiplier * atr)
        
        final_upper = basic_upper.copy()
        final_lower = basic_lower.copy()
        supertrend = pd.Series(0.0, index=df.index)
        direction = pd.Series(1, index=df.index)
        
        for i in range(1, len(df)):
            # Final Upper Band
            if basic_upper.iloc[i] < final_upper.iloc[i-1] or close.iloc[i-1] > final_upper.iloc[i-1]:
                final_upper.iloc[i] = basic_upper.iloc[i]
            else:
                final_upper.iloc[i] = final_upper.iloc[i-1]
                
            # Final Lower Band
            if basic_lower.iloc[i] > final_lower.iloc[i-1] or close.iloc[i-1] < final_lower.iloc[i-1]:
                final_lower.iloc[i] = basic_lower.iloc[i]
            else:
                final_lower.iloc[i] = final_lower.iloc[i-1]
            
            # Supertrend
            if supertrend.iloc[i-1] == final_upper.iloc[i-1]:
                direction.iloc[i] = -1 if close.iloc[i] > final_upper.iloc[i] else 1
            else:
                direction.iloc[i] = 1 if close.iloc[i] < final_lower.iloc[i] else -1
                
            if direction.iloc[i] == 1:
                supertrend.iloc[i] = final_lower.iloc[i]
            else:
                supertrend.iloc[i] = final_upper.iloc[i]
                
        return pd.DataFrame({
            "supertrend": supertrend,
            "supertrend_direction": direction
        })

    @classmethod
    def apply_all(cls, df: pd.DataFrame) -> pd.DataFrame:
        """Calculates and appends all indicators to the input DataFrame."""
        df = df.copy()
        df["ema_20"] = cls.calculate_ema(df, 20)
        df["ema_50"] = cls.calculate_ema(df, 50)
        df["rsi"] = cls.calculate_rsi(df, 14)
        
        macd_df = cls.calculate_macd(df)
        df["macd"] = macd_df["macd"]
        df["macd_signal"] = macd_df["macd_signal"]
        df["macd_hist"] = macd_df["macd_hist"]
        
        df["atr"] = cls.calculate_atr(df, 14)
        df["vwap"] = cls.calculate_vwap(df)
        
        bb_df = cls.calculate_bollinger_bands(df)
        df["bb_upper"] = bb_df["bb_upper"]
        df["bb_middle"] = bb_df["bb_middle"]
        df["bb_lower"] = bb_df["bb_lower"]
        
        st_df = cls.calculate_supertrend(df)
        df["supertrend"] = st_df["supertrend"]
        df["supertrend_direction"] = st_df["supertrend_direction"]
        
        return df
