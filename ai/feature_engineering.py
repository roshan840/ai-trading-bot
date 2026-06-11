import pandas as pd
import numpy as np
from typing import Tuple
from indicators.engine import TechnicalIndicators

class FeatureEngineer:
    @staticmethod
    def extract_features(df: pd.DataFrame) -> pd.DataFrame:
        """
        Processes OHLC candle DataFrame and generates feature set.
        """
        # Ensure indicators are present
        if "rsi" not in df.columns:
            df = TechnicalIndicators.apply_all(df)
            
        features = pd.DataFrame(index=df.index)
        
        # 1. Price Momentum features
        features["rsi"] = df["rsi"] / 100.0  # Normalize to 0-1
        
        # Distance from EMAs
        features["close_to_ema20"] = (df["close"] - df["ema_20"]) / df["ema_20"]
        features["close_to_ema50"] = (df["close"] - df["ema_50"]) / df["ema_50"]
        features["ema20_to_ema50"] = (df["ema_20"] - df["ema_50"]) / df["ema_50"]
        
        # MACD indicators
        features["macd_hist"] = df["macd_hist"] / (df["close"] + 1e-10)
        features["macd"] = df["macd"] / (df["close"] + 1e-10)
        
        # Volatility
        features["atr_pct"] = df["atr"] / (df["close"] + 1e-10)
        
        # BB width
        bb_width = (df["bb_upper"] - df["bb_lower"]) / df["bb_middle"]
        features["bb_width"] = bb_width.fillna(0.0)
        
        # Volume relative change
        features["volume_change"] = df["volume"].pct_change().fillna(0.0)
        features["volume_vs_mean"] = df["volume"] / (df["volume"].rolling(20).mean() + 1e-10)
        
        # Returns
        features["returns_1m"] = df["close"].pct_change(1).fillna(0.0)
        features["returns_5m"] = df["close"].pct_change(5).fillna(0.0)
        
        return features.fillna(0.0)

    @classmethod
    def prepare_training_data(cls, df: pd.DataFrame, target_period: int = 5) -> Tuple[np.ndarray, np.ndarray]:
        """
        Prepares X (features) and y (target variable: 1 if close in target_period goes up, else 0).
        """
        features_df = cls.extract_features(df)
        
        # Target: 1 if future returns are positive, 0 otherwise
        future_close = df["close"].shift(-target_period)
        returns = (future_close - df["close"]) / df["close"]
        target = (returns > 0).astype(int)
        
        # Align features and target (remove NaNs from shifting)
        X = features_df.iloc[:-target_period].values
        y = target.iloc[:-target_period].values
        
        return X, y
