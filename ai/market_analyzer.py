import logging
import pandas as pd
from typing import Dict, Any
from ai.llm_client import OllamaClient

logger = logging.getLogger(__name__)

class MarketAnalyzer:
    def __init__(self, llm_client: OllamaClient):
        self.llm = llm_client

    async def analyze_market_regime(self, symbol: str, df: pd.DataFrame) -> Dict[str, Any]:
        """
        Runs LLM market analysis on recent technical statistics.
        Returns:
            dict containing regime classification and full text analysis.
        """
        if df.empty or len(df) < 5:
            return {"regime": "SIDEWAYS", "commentary": "Insufficient data"}

        last_row = df.iloc[-1]
        
        # Build prompt
        prompt = f"""
        Analyze the market structure for {symbol} based on the following technical indicators:
        - Last Close: {last_row.get('close')}
        - EMA 20: {last_row.get('ema_20')}
        - EMA 50: {last_row.get('ema_50')}
        - RSI (14): {last_row.get('rsi')}
        - ATR (14): {last_row.get('atr')}
        - Bollinger Upper: {last_row.get('bb_upper')}
        - Bollinger Lower: {last_row.get('bb_lower')}
        - SuperTrend Direction: {last_row.get('supertrend_direction')}

        Tasks:
        1. Classify the market regime as one of the following: BULL, BEAR, SIDEWAYS, HIGH_VOLATILITY, LOW_VOLATILITY.
        2. Write a brief qualitative explanation of current support/resistance levels and market sentiment.
        3. Make risk suggestions for trading (e.g. recommend widening stop loss, reducing option sizes, or halting breakout trades).
        """

        sys_prompt = "You are a professional quant researcher. Be concise, objective, and analytical."
        
        analysis_text = await self.llm.generate(prompt, sys_prompt)
        
        # Simple text parser to classify regime from LLM response
        regime = "SIDEWAYS"
        for r in ["BULL", "BEAR", "SIDEWAYS", "HIGH_VOLATILITY", "LOW_VOLATILITY"]:
            if r in analysis_text.upper():
                regime = r
                break
                
        logger.info(f"LLM Classified Market Regime for {symbol}: {regime}")
        return {
            "regime": regime,
            "commentary": analysis_text
        }
