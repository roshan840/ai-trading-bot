import pytest
import pandas as pd
import numpy as np
from ai.feature_engineering import FeatureEngineer
from ai.predictor import MLPredictor
from ai.llm_client import OllamaClient

def test_feature_engineering_columns():
    """Verify that feature extraction creates all required ML inputs."""
    # Create mock close/high/low/volume data
    data = {
        "open": np.random.uniform(500, 600, 40),
        "high": np.random.uniform(600, 650, 40),
        "low": np.random.uniform(450, 500, 40),
        "close": np.random.uniform(500, 600, 40),
        "volume": np.random.randint(1000, 50000, 40)
    }
    df = pd.DataFrame(data)
    
    features = FeatureEngineer.extract_features(df)
    
    # Assert features are computed
    assert "rsi" in features.columns
    assert "close_to_ema20" in features.columns
    assert "close_to_ema50" in features.columns
    assert "macd_hist" in features.columns
    assert "atr_pct" in features.columns
    assert "bb_width" in features.columns
    assert "volume_vs_mean" in features.columns

def test_ml_predictor_fallback():
    """Verify MLPredictor falls back gracefully to indicator heuristics when JSON model is missing."""
    df = pd.DataFrame({
        "open": np.random.uniform(500, 600, 30),
        "high": np.random.uniform(600, 650, 30),
        "low": np.random.uniform(450, 500, 30),
        "close": np.random.uniform(500, 600, 30),
        "volume": np.random.randint(1000, 50000, 30)
    })
    
    predictor = MLPredictor(model_path="nonexistent_model_file.json")
    buy_prob, sell_prob, confidence = predictor.predict(df)
    
    assert 0.0 <= buy_prob <= 1.0
    assert 0.0 <= sell_prob <= 1.0
    assert 0.0 <= confidence <= 1.0

@pytest.mark.asyncio
async def test_ollama_client_fallback():
    """Verify local Ollama client falls back gracefully on connection timeout/refusal."""
    client = OllamaClient()
    # Force mock timeout URL to trigger fallback
    client.base_url = "http://192.0.2.1:11434" # Non-routable IP, guaranteed timeout
    
    res = await client.generate("Run a market analysis brief.", "System prompt")
    
    assert "**Deterministic Market Summary**" in res
    assert "<think>" in res
