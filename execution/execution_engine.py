import logging
from sqlalchemy.ext.asyncio import AsyncSession
from execution.trade_validator import TradeValidator
from execution.order_manager import OrderManager
from execution.retry_handler import RetryHandler
from risk.risk_manager import RiskManager
from brokers.kotak_neo.orders import KotakNeoOrders
from paper_trading.simulator import PaperTradingSimulator
from config.settings import settings

logger = logging.getLogger(__name__)

class ExecutionEngine:
    def __init__(self, 
                 risk_manager: RiskManager, 
                 order_manager: OrderManager,
                 simulator: PaperTradingSimulator,
                 broker_orders: KotakNeoOrders,
                 telegram_bot=None):
        self.risk_manager = risk_manager
        self.order_manager = order_manager
        self.simulator = simulator
        self.broker_orders = broker_orders
        self.telegram_bot = telegram_bot

    async def execute_trade_signal(self, 
                                   db: AsyncSession, 
                                   signal: dict, 
                                   starting_capital: float, 
                                   current_equity: float, 
                                   available_margin: float,
                                   margin_utilized_pct: float,
                                   volatility_regime: str = "NORMAL",
                                   market_regime: str = "BULL") -> dict:
        """
        Runs signal validation, risk checks, sizing, and executes the trade.
        """
        token = signal.get("symbol")
        side = signal.get("side")
        price = signal.get("price")
        strategy = signal.get("strategy_name", "EMA_CROSSOVER")
        
        # 1. Parameter Validation
        valid, msg = TradeValidator.validate_signal(signal)
        if not valid:
            logger.warning(f"Trade signal validation failed: {msg}")
            await self.order_manager.create_signal_record(db, signal, "REJECTED", f"Validation: {msg}", 0.0)
            return {"status": "REJECTED", "reason": msg}

        # 2. Pre-trade Risk & Scoring evaluation
        eval_result = await self.risk_manager.evaluate_signal(
            db=db,
            signal=signal,
            starting_capital=starting_capital,
            current_equity=current_equity,
            available_margin=available_margin,
            margin_utilized_pct=margin_utilized_pct,
            volatility_regime=volatility_regime,
            market_regime=market_regime
        )

        risk_score = eval_result["risk_score"]
        if not eval_result["approved"]:
            logger.warning(f"Signal rejected by Risk Engine: {eval_result['reason']}")
            await self.order_manager.create_signal_record(db, signal, "REJECTED", f"Risk: {eval_result['reason']}", risk_score)
            return {"status": "REJECTED", "reason": eval_result["reason"]}

        # Approval: get final sized quantity
        qty = eval_result["adjusted_quantity"]
        logger.info(f"Signal APPROVED by Risk Engine. Executing {side} Qty={qty} for {token} (Score={risk_score})")
        
        # Log approval record
        sig_record = await self.order_manager.create_signal_record(db, signal, "APPROVED", "Passed all risk checks", risk_score)

        # 3. Order execution
        if settings.TRADING_MODE == "PAPER":
            # Execute simulated fill
            order_id = self.simulator.submit_order(
                symbol_token=token,
                symbol=signal.get("symbol_name", token),
                side=side,
                quantity=qty,
                price=price,
                order_type="MKT"
            )
            
            # Immediately record order in SQL
            await self.order_manager.create_order_record(
                db=db,
                signal_id=sig_record.id,
                broker_order_id=order_id,
                token=token,
                side=side,
                quantity=qty,
                price=price,
                order_type="MKT"
            )
            
            # Paper execution executes fills asynchronously via websocket.
            # To sync DB, we simulate a mock fill response for the Order Book
            await self.order_manager.update_order_status(db, order_id, "FILLED", qty, price)
            await self.order_manager.record_position(db, token, signal.get("symbol_name", token), qty if side == "BUY" else -qty, price)
            await self.order_manager.record_trade_fill(db, strategy, token, side, price, qty)
            
            # Broadcast telegram alert
            await self._send_telegram_alert(f"🟢 [PAPER] Order Filled: {side} {qty} {token} @ {price:.2f} INR (Strategy: {strategy})")
            
            return {"status": "FILLED", "order_id": order_id, "qty": qty, "price": price}
            
        else:
            # LIVE Mode execution
            # Wrap execution in retry handler for resilience
            try:
                place_result = await RetryHandler.execute_with_retry(
                    self.broker_orders.place_order,
                    symbol_token=token,
                    exchange=signal.get("exchange", "NSE"),
                    side=side,
                    quantity=qty,
                    price=price,
                    order_type="MKT"
                )
                
                if place_result["status"] == "SUCCESS":
                    order_id = place_result["order_id"]
                    
                    # Create order row
                    await self.order_manager.create_order_record(
                        db=db,
                        signal_id=sig_record.id,
                        broker_order_id=order_id,
                        token=token,
                        side=side,
                        quantity=qty,
                        price=price,
                        order_type="MKT"
                    )
                    
                    await self._send_telegram_alert(f"🚨 [LIVE] Order Placed: {side} {qty} {token} (Strategy: {strategy})")
                    return {"status": "SUBMITTED", "order_id": order_id}
                else:
                    reason = place_result["message"]
                    await self.order_manager.update_order_status(db, "FAILED_ORD", "REJECTED", 0, 0.0, reason)
                    return {"status": "REJECTED", "reason": reason}
                    
            except Exception as e:
                logger.error(f"Live order execution exception: {e}")
                return {"status": "FAILED", "reason": str(e)}

    async def _send_telegram_alert(self, message: str):
        if self.telegram_bot:
            try:
                await self.telegram_bot.send_message(message)
            except Exception as e:
                logger.error(f"Telegram notification fail: {e}")
