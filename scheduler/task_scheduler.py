import asyncio
import logging
from datetime import datetime, time
from sqlalchemy.ext.asyncio import AsyncSession
from database.models import DailyMetric
from config.settings import settings

logger = logging.getLogger(__name__)

class SessionScheduler:
    def __init__(self, auth_client, execution_engine, symbol_manager, db_session_factory):
        self.auth = auth_client
        self.execution = execution_engine
        self.symbol_manager = symbol_manager
        self.db_factory = db_session_factory
        self.is_running = False

    async def start(self):
        """Starts the scheduler background loops."""
        self.is_running = True
        asyncio.create_task(self._run_daily_check_loop())
        logger.info("Session Scheduler started.")

    async def stop(self):
        """Stops the scheduler."""
        self.is_running = False
        logger.info("Session Scheduler stopped.")

    async def _run_daily_check_loop(self):
        """Checks every minute to trigger scheduled SOD (Start of Day) and EOD (End of Day) events."""
        while self.is_running:
            now = datetime.now()
            current_time = now.time()
            
            # 1. Start of Day (SOD) at 9:00 AM: Re-login, refresh token and cache
            if current_time.hour == 9 and current_time.minute == 0:
                logger.info("Executing Start of Day (SOD) routine...")
                try:
                    await self.auth.login()
                    async with self.db_factory() as db:
                        await self.symbol_manager.load_symbols_cache(db)
                except Exception as e:
                    logger.error(f"Error in SOD routine: {e}")
                await asyncio.sleep(60.0) # Prevent double trigger
                
            # 2. End of Day (EOD) at 3:15 PM (MIS Square Off & Summary)
            elif current_time.hour == 15 and current_time.minute == 15:
                logger.info("Executing End of Day (EOD) MIS square-off routine...")
                try:
                    # Square off paper simulator open trades
                    if settings.TRADING_MODE == "PAPER":
                        self.execution.simulator.square_off_all()
                    else:
                        # Square off live broker positions
                        pass
                except Exception as e:
                    logger.error(f"Error during EOD square-off: {e}")
                await asyncio.sleep(60.0)
                
            # 3. Post-Market Summary at 4:00 PM: Record metrics in DB
            elif current_time.hour == 16 and current_time.minute == 0:
                logger.info("Executing Post-Market Daily Summary routine...")
                try:
                    async with self.db_factory() as db:
                        # Log daily summary metrics
                        metric = DailyMetric(
                            date=datetime.now(),
                            capital_start=self.execution.simulator.initial_balance if settings.TRADING_MODE == "PAPER" else 1000000.0,
                            capital_end=self.execution.simulator.get_equity() if settings.TRADING_MODE == "PAPER" else 1000000.0,
                            realized_pnl=sum(p["realized_pnl"] for p in self.execution.simulator.get_positions()) if settings.TRADING_MODE == "PAPER" else 0.0,
                            unrealized_pnl=0.0,
                            total_trades=len(self.execution.simulator.get_orders()) if settings.TRADING_MODE == "PAPER" else 0
                        )
                        db.add(metric)
                        await db.commit()
                        logger.info("Saved DailyMetric database entry.")
                except Exception as e:
                    logger.error(f"Error recording daily summary: {e}")
                await asyncio.sleep(60.0)
                
            await asyncio.sleep(30.0) # Check every 30 seconds
# Placeholder exception
class SchedulerException(Exception):
    pass
