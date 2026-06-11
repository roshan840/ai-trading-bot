import os
import logging
import pandas as pd
import xgboost as xgb
from sklearn.model_selection import train_test_split
from ai.feature_engineering import FeatureEngineer

logger = logging.getLogger(__name__)

class ModelTrainer:
    def __init__(self, model_path: str = "knowledge/risk/xgboost_model.json"):
        self.model_path = model_path

    def train_model(self, df: pd.DataFrame, target_period: int = 5) -> bool:
        """
        Trains an XGBoost model using the supplied DataFrame.
        """
        if len(df) < 100:
            logger.error("Insufficient historical data to train the model. Minimum 100 rows required.")
            return False

        try:
            logger.info(f"Extracting features from {len(df)} candles...")
            X, y = FeatureEngineer.prepare_training_data(df, target_period)
            
            # Split data
            X_train, X_val, y_train, y_val = train_test_split(X, y, test_size=0.2, random_state=42)
            
            dtrain = xgb.DMatrix(X_train, label=y_train)
            dval = xgb.DMatrix(X_val, label=y_val)
            
            # XGBoost parameters
            params = {
                "max_depth": 5,
                "eta": 0.05,
                "objective": "binary:logistic",
                "eval_metric": "logloss",
                "subsample": 0.8,
                "colsample_bytree": 0.8
            }
            
            evallist = [(dval, "eval"), (dtrain, "train")]
            num_round = 50
            
            logger.info("Starting XGBoost training...")
            bst = xgb.train(params, dtrain, num_round, evallist, verbose_eval=False)
            
            # Create directory if it doesn't exist
            os.makedirs(os.path.dirname(self.model_path), exist_ok=True)
            
            # Save model
            bst.save_model(self.model_path)
            logger.info(f"Model trained successfully and saved to {self.model_path}")
            return True
            
        except Exception as e:
            logger.error(f"Error during model training: {e}")
            return False
