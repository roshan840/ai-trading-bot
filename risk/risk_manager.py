import logging
from datetime import datetime, time
from sqlalchemy.ext.asyncio import AsyncSession
from risk.drawdown_guard import DrawdownGuard
from risk.position_sizer import PositionSizer
from risk.regime_mapper import RegimeMapper
from risk.scoring import TradeScoringEngine
from config.settings import settings

logger = logging.getLogger(__name__)

class RiskManager:
    def __init__(self):
        self.drawdown_guard = DrawdownGuard()
        self.position_sizer = PositionSizer()
        
    def is_market_open(self, bypass: bool = True) -> bool:
        """
        Validates if current time is within Indian Market Hours (9:15 AM - 3:30 PM, Monday-Friday).
        By default, we set bypass=True for paper trading/testing flexibility.
        """
        if bypass:
            return True
            
        now = datetime.now()
        # Monday is 0, Sunday is 6
        if now.weekday() >= 5:
            return False
            
        market_start = time(9, 15)
        market_end = time(15, 30)
        current_time = now.time()
        
        return market_start <= current_time <= market_end

    async def evaluate_signal(self, 
                              db: AsyncSession, 
                              signal: dict, 
                              starting_capital: float, 
                              current_equity: float,
                              available_margin: float,
                              margin_utilized_pct: float,
                              volatility_regime: str = "NORMAL",
                              market_regime: str = "BULL",
                              bypass_market_hours: bool = True) -> dict:
        """
        Performs all deterministic pre-trade risk checks.
        Returns:
            dict: {
                "approved": bool,
                "reason": str,
                "adjusted_quantity": int,
                "risk_score": float
            }
        """
        # 1. Global Kill Switch Check
        if settings.EMERGENCY_KILL_SWITCH:
            return {"approved": False, "reason": "Emergency Kill Switch is ON", "adjusted_quantity": 0, "risk_score": 0.0}

        # 2. Market Hour Check
        if not self.is_market_open(bypass_market_hours):
            return {"approved": False, "reason": "Market is closed", "adjusted_quantity": 0, "risk_score": 0.0}

        # 3. Margin Utilization Limit
        if margin_utilized_pct > settings.MAX_MARGIN_UTILIZATION_PCT:
            return {"approved": False, "reason": f"Margin utilization ({margin_utilized_pct}%) exceeds limit.", "adjusted_quantity": 0, "risk_score": 0.0}

        # 4. Check Daily Realized Loss Limit
        if await self.drawdown_guard.check_daily_loss_limit(db, starting_capital):
            return {"approved": False, "reason": "Daily realized loss limit breached.", "adjusted_quantity": 0, "risk_score": 0.0}

        # 5. Check Maximum Drawdown
        if await self.drawdown_guard.check_max_drawdown(db, starting_capital, current_equity):
            return {"approved": False, "reason": "Max portfolio drawdown breached.", "adjusted_quantity": 0, "risk_score": 0.0}

        # 6. Check Consecutive Losses limit
        if await self.drawdown_guard.check_consecutive_losses(db, settings.CONSECUTIVE_LOSS_LIMIT):
            # We fail the risk check for safety if consecutive losses limit is reached
            return {"approved": False, "reason": f"Consecutive loss limit of {settings.CONSECUTIVE_LOSS_LIMIT} reached.", "adjusted_quantity": 0, "risk_score": 0.0}

        # 7. Check Regime-Strategy alignment
        strategy_name = signal.get("strategy_name", "")
        if not RegimeMapper.is_strategy_allowed(strategy_name, market_regime):
            return {"approved": False, "reason": f"Strategy {strategy_name} blocked in regime {market_regime}.", "adjusted_quantity": 0, "risk_score": 0.0}

        # 8. Score the Trade
        risk_score = TradeScoringEngine.score_trade(
            trend_aligned=signal.get("trend_aligned", True),
            volume_confirmed=signal.get("volume_confirmed", True),
            volatility_ok=signal.get("volatility_ok", True),
            ml_confidence=signal.get("ml_confidence", 0.7),
            regime_aligned=True,
            news_risk_low=signal.get("news_risk_low", True)
        )
        
        position_multiplier = TradeScoringEngine.get_position_multiplier(risk_score)
        if position_multiplier <= 0:
            return {"approved": False, "reason": f"Signal risk score {risk_score:.2f} is below threshold 60.", "adjusted_quantity": 0, "risk_score": risk_score}

        # 9. Size the position
        qty = self.position_sizer.calculate_quantity(
            equity=current_equity,
            entry_price=signal.get("price"),
            stop_loss=signal.get("stop_loss"),
            instrument_type=signal.get("instrument_type", "STOCKS"),
            lot_size=signal.get("lot_size", 1),
            volatility_regime=volatility_regime
        )
        
        adjusted_qty = int(qty * position_multiplier)
        if adjusted_qty <= 0:
            return {"approved": False, "reason": "Calculated position size is 0.", "adjusted_quantity": 0, "risk_score": risk_score}

        logger.info(f"Signal for {signal.get('symbol')} APPROVED. Score={risk_score:.2f}, Qty={adjusted_qty}")
        return {
            "approved": True,
            "reason": "Passed all risk validations",
            "adjusted_quantity": adjusted_qty,
            "risk_score": risk_score
        }
