import logging

logger = logging.getLogger(__name__)

class TradeScoringEngine:
    @staticmethod
    def score_trade(
        trend_aligned: bool,
        volume_confirmed: bool,
        volatility_ok: bool,
        ml_confidence: float,  # Probability between 0 and 1
        regime_aligned: bool,
        news_risk_low: bool
    ) -> float:
        """
        Scores a trade setup out of 100 points.
        Returns:
            score (float): Score between 0 and 100
        """
        score = 0.0
        
        # 1. Trend Strength (25 points)
        if trend_aligned:
            score += 25.0
            
        # 2. Volume Confirmation (20 points)
        if volume_confirmed:
            score += 20.0
            
        # 3. Volatility Check (15 points)
        if volatility_ok:
            score += 15.0
            
        # 4. ML Confidence (20 points)
        # Scale 20 points based on model confidence above 50%
        if ml_confidence >= 0.5:
            # e.g., if confidence is 80%, (0.8 - 0.5) / 0.5 * 20 = 12 points
            ml_points = ((ml_confidence - 0.5) / 0.5) * 20.0
            score += min(max(ml_points, 0.0), 20.0)
            
        # 5. Market Regime alignment (10 points)
        if regime_aligned:
            score += 10.0
            
        # 6. News / Event Risk (10 points)
        if news_risk_low:
            score += 10.0
            
        logger.info(f"Trade Scoring Breakdown: Trend={trend_aligned}, VolConfirm={volume_confirmed}, "
                    f"Volatility={volatility_ok}, ML={ml_confidence:.2f}, Regime={regime_aligned}, "
                    f"NewsOk={news_risk_low} -> Total Score: {score:.2f}")
        return score

    @staticmethod
    def get_position_multiplier(score: float) -> float:
        """
        Determines position size allocation based on risk score:
        - Score < 60: REJECTED (0.0)
        - Score 60-80: SMALL POSITION (0.5)
        - Score > 80: NORMAL POSITION (1.0)
        """
        if score < 60.0:
            return 0.0
        elif score <= 80.0:
            return 0.5
        else:
            return 1.0
class RiskLimitException(Exception):
    pass
