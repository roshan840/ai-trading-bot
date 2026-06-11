import os
import json
import logging
from datetime import datetime
from typing import Dict, Any
from ai.llm_client import OllamaClient

logger = logging.getLogger(__name__)

class TradeExplainer:
    def __init__(self, llm_client: OllamaClient, experience_dir: str = "knowledge/experience"):
        self.llm = llm_client
        self.experience_dir = experience_dir
        os.makedirs(self.experience_dir, exist_ok=True)

    async def explain_trade(self, trade_data: Dict[str, Any]) -> str:
        """
        Queries DeepSeek-R1 to analyze a trade outcome.
        Appends the qualitative analysis to the experience JSON logs.
        """
        pnl = trade_data.get("pnl", 0.0)
        outcome = "PROFIT" if pnl > 0 else "LOSS"
        
        prompt = f"""
        Review the following executed trade details:
        - Symbol: {trade_data.get('symbol')}
        - Strategy: {trade_data.get('strategy')}
        - Direction: {trade_data.get('side')}
        - Entry Price: {trade_data.get('entry_price')}
        - Exit Price: {trade_data.get('exit_price')}
        - Quantity: {trade_data.get('quantity')}
        - P&L: {pnl:.2f} INR (Outcome: {outcome})
        - Context / Reason: {trade_data.get('reason', 'Standard signal trigger')}

        Tasks:
        1. Explain what market factors likely contributed to this {outcome}.
        2. Identify if there were any emotional or execution mistakes (e.g. overtrading, tight stop losses).
        3. Formulate one clear quantitative 'lesson learned' for future trades.
        """

        sys_prompt = "You are an expert trading coach. Analyze the trade objectively and extract lessons."
        explanation = await self.llm.generate(prompt, sys_prompt)

        # Write to experience database JSON file
        try:
            # Parse one clear lesson line
            lesson = "Check volatility before placing entries."
            for line in explanation.split("\n"):
                if "LESSON" in line.upper() or "LESSON:" in line.upper():
                    lesson = line.replace("Lesson:", "").replace("LESSON:", "").strip()
                    break
                    
            exp_record = {
                "date": datetime.now().date().isoformat(),
                "symbol": trade_data.get("symbol"),
                "strategy": trade_data.get("strategy"),
                "result": outcome,
                "reason": trade_data.get("reason", "Triggered standard signal"),
                "lesson": lesson,
                "full_commentary": explanation
            }
            
            # Save to experience file
            filename = f"trade_{datetime.now().strftime('%Y%m%d_%H%M%S')}_{trade_data.get('symbol')}.json"
            filepath = os.path.join(self.experience_dir, filename)
            
            with open(filepath, "w") as f:
                json.dump(exp_record, f, indent=2)
                
            logger.info(f"Saved trade post-mortem to experience base: {filepath}")
            
        except Exception as e:
            logger.error(f"Failed to log experience record: {e}")

        return explanation
