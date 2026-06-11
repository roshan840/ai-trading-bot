import logging

logger = logging.getLogger(__name__)

class RegimeMapper:
    # Maps market regime to strategy rules
    REGIME_RULES = {
        "SIDEWAYS": {
            "allowed_strategies": ["MEAN_REVERSION", "RSI_MOMENTUM"],
            "blocked_strategies": ["BREAKOUT", "EMA_CROSSOVER", "SUPERTREND"]
        },
        "BULL": {
            "allowed_strategies": ["EMA_CROSSOVER", "SUPERTREND", "BREAKOUT", "NIFTY_OPTIONS"],
            "blocked_strategies": []
        },
        "BEAR": {
            "allowed_strategies": ["EMA_CROSSOVER", "SUPERTREND", "BREAKOUT", "NIFTY_OPTIONS"],
            "blocked_strategies": []
        },
        "HIGH_VOLATILITY": {
            "allowed_strategies": ["BREAKOUT", "MEAN_REVERSION"],
            "blocked_strategies": ["NIFTY_OPTIONS"]  # Avoid options buying during extreme IV
        },
        "LOW_VOLATILITY": {
            "allowed_strategies": ["MEAN_REVERSION", "RSI_MOMENTUM"],
            "blocked_strategies": ["BREAKOUT"]
        }
    }

    @classmethod
    def is_strategy_allowed(cls, strategy_name: str, regime: str) -> bool:
        """Determines if a strategy is allowed under the current market regime."""
        regime_upper = regime.upper()
        rules = cls.REGIME_RULES.get(regime_upper, {"allowed_strategies": [], "blocked_strategies": []})
        
        strategy_upper = strategy_name.upper()
        
        # Check if explicitly blocked
        if strategy_upper in [s.upper() for s in rules.get("blocked_strategies", [])]:
            logger.warning(f"Strategy {strategy_name} is BLOCKED in {regime} regime.")
            return False
            
        # Check if allowed lists are populated and strategy is absent
        allowed = rules.get("allowed_strategies", [])
        if allowed and strategy_upper not in [s.upper() for s in allowed]:
            logger.warning(f"Strategy {strategy_name} is not in the ALLOWED list for {regime} regime.")
            return False

        logger.info(f"Strategy {strategy_name} is APPROVED for {regime} regime.")
        return True
