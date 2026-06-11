import json
import logging
from datetime import datetime, date
from sqlalchemy import select, func
from sqlalchemy.ext.asyncio import AsyncSession
from database.models import Trade, RiskEvent, DailyMetric
from config.settings import settings

logger = logging.getLogger(__name__)

class DrawdownGuard:
    def __init__(self, rules_path: str = "knowledge/risk/drawdown_rules.json", kill_switch_path: str = "knowledge/risk/kill_switch.json"):
        self.rules_path = rules_path
        self.kill_switch_path = kill_switch_path
        self._load_rules()

    def _load_rules(self):
        try:
            with open(self.rules_path, "r") as f:
                self.rules = json.load(f)
            with open(self.kill_switch_path, "r") as f:
                self.kill_switch_rules = json.load(f)
            logger.info("Risk rules and kill switch configurations loaded successfully.")
        except Exception as e:
            logger.error(f"Error loading risk config: {e}")
            # Fallback to settings
            self.rules = {
                "max_allowed_drawdown_pct": settings.MAX_DRAWDOWN_PCT,
                "daily_loss_limit_pct": settings.MAX_DAILY_LOSS_PCT,
                "warning_drawdown_threshold_pct": 7.0
            }
            self.kill_switch_rules = []

    async def check_daily_loss_limit(self, db: AsyncSession, starting_capital: float) -> bool:
        """Checks if the daily realized loss exceeds the allowed percentage."""
        today_start = datetime.combine(date.today(), datetime.min.time())
        
        # Calculate daily realized P&L from trades
        stmt = select(func.sum(Trade.pnl)).where(
            Trade.exit_time >= today_start,
            Trade.status == "CLOSED"
        )
        result = await db.execute(stmt)
        daily_pnl = result.scalar() or 0.0
        
        limit_pct = self.rules.get("daily_loss_limit_pct", settings.MAX_DAILY_LOSS_PCT)
        max_allowed_loss = - (starting_capital * (limit_pct / 100.0))
        
        if daily_pnl < max_allowed_loss:
            logger.critical(f"Daily loss limit breached! Realized PnL: {daily_pnl}, Limit: {max_allowed_loss}")
            # Log risk event
            event = RiskEvent(
                event_type="DAILY_LOSS_BREACH",
                message=f"Realized PnL of {daily_pnl:.2f} breached daily limit of {max_allowed_loss:.2f}",
                severity="CRITICAL",
                action_taken="LOCK_TRADING_AND_SQUARE_OFF"
            )
            db.add(event)
            await db.commit()
            return True
        return False

    async def check_consecutive_losses(self, db: AsyncSession, limit: int = 3) -> bool:
        """Checks if the last N trades ended in a loss."""
        stmt = select(Trade).order_by(Trade.exit_time.desc()).limit(limit)
        result = await db.execute(stmt)
        last_trades = result.scalars().all()
        
        if len(last_trades) < limit:
            return False
            
        consecutive_losses = all(t.pnl < 0 for t in last_trades)
        if consecutive_losses:
            logger.warning(f"Consecutive losses limit of {limit} breached.")
            event = RiskEvent(
                event_type="CONSECUTIVE_LOSS_BREACH",
                message=f"Last {limit} trades were losses.",
                severity="HIGH",
                action_taken="HALT_ACTIVE_STRATEGY"
            )
            db.add(event)
            await db.commit()
            return True
        return False

    async def check_max_drawdown(self, db: AsyncSession, starting_capital: float, current_equity: float) -> bool:
        """Checks if current peak-to-trough drawdown exceeds the threshold."""
        max_drawdown_pct = self.rules.get("max_allowed_drawdown_pct", settings.MAX_DRAWDOWN_PCT)
        
        drawdown_pct = ((starting_capital - current_equity) / starting_capital) * 100.0 if starting_capital > 0 else 0.0
        
        if drawdown_pct >= max_drawdown_pct:
            logger.critical(f"Max drawdown breached! Current drawdown: {drawdown_pct:.2f}%, Max: {max_drawdown_pct}%")
            event = RiskEvent(
                event_type="MAX_DRAWDOWN_BREACH",
                message=f"Drawdown of {drawdown_pct:.2f}% breached threshold of {max_allowed_drawdown_pct}%",
                severity="CRITICAL",
                action_taken="DEACTIVATE_SYSTEM_UNTIL_MANUAL"
            )
            db.add(event)
            await db.commit()
            return True
        return False
