import os
import logging
import numpy as np
import pandas as pd
import xgboost as xgb
from typing import Dict, Tuple, Optional
from ai.feature_engineering import FeatureEngineer

logger = logging.getLogger(__name__)

class MLPredictor:
    def __init__(self, model_path: str = "knowledge/risk/xgboost_model.json"):
        self.model_path = model_path
        self.model: Optional[xgb.Booster] = None
        self._load_model()

    def _load_model(self):
        """Loads XGBoost model from model_path."""
        if os.path.exists(self.model_path):
            try:
                self.model = xgb.Booster()
                self.model.load_model(self.model_path)
                logger.info(f"XGBoost model loaded successfully from {self.model_path}")
            except Exception as e:
                logger.error(f"Failed to load XGBoost model: {e}")
                self.model = None
        else:
            logger.warning("No pre-trained XGBoost model found. Running with baseline prediction fallback.")

    def predict(self, df: pd.DataFrame) -> Tuple[float, float, float]:
        """
        Predicts upward movement probability.
        Returns:
            buy_prob (float): Probability of price increase (0.0 to 1.0)
            sell_prob (float): Probability of price decrease (0.0 to 1.0)
            confidence (float): Confidence level (0.0 to 1.0)
        """
        if df.empty or len(df) < 20:
            return 0.5, 0.5, 0.0

        if not self.model:
            # Fallback baseline: mock predictions based on basic indicators (RSI & Trend)
            rsi = df["rsi"].iloc[-1] if "rsi" in df.columns else 50.0
            close = df["close"].iloc[-1]
            ema20 = df["ema_20"].iloc[-1] if "ema_20" in df.columns else close
            
            # Simple heuristic
            trend_factor = 1.0 if close >= ema20 else -1.0
            rsi_factor = (50 - rsi) / 50.0  # Positive if oversold, negative if overbought
            
            # Simulated probability centering around 0.5
            buy_p = 0.5 + (0.08 * trend_factor) + (0.05 * rsi_factor)
            buy_p = min(max(buy_p, 0.0), 1.0)
            sell_p = 1.0 - buy_p
            
            # Confidence score based on divergence from 0.5
            confidence = abs(buy_p - 0.5) * 2.0
            return buy_p, sell_p, confidence

        try:
            # Extract features for the very last row
            features_df = FeatureEngineer.extract_features(df)
            last_row_features = features_df.iloc[-1:].values
            
            dmatrix = xgb.DMatrix(last_row_features)
            # Predict returns probability
            prob = float(self.model.predict(dmatrix)[0])
            
            buy_prob = prob
            sell_prob = 1.0 - prob
            confidence = abs(prob - 0.5) * 2.0
            
            return buy_prob, sell_prob, confidence
        except Exception as e:
            logger.error(f"Error in ML model prediction: {e}")
            return 0.5, 0.5, 0.0
