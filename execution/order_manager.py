import logging
from typing import Optional
from datetime import datetime
from sqlalchemy import select, update
from sqlalchemy.ext.asyncio import AsyncSession
from database.models import Signal, Order, Trade, Position, RiskEvent
from config.settings import settings

logger = logging.getLogger(__name__)

class OrderManager:
    @staticmethod
    async def create_signal_record(db: AsyncSession, signal_data: dict, status: str, reason: str, risk_score: float) -> Signal:
        """Saves a signal execution log to DB."""
        sig = Signal(
            strategy_name=signal_data.get("strategy_name", "EMA_CROSSOVER"),
            symbol_token=signal_data.get("symbol"),
            side=signal_data.get("side"),
            price=signal_data.get("price"),
            stop_loss=signal_data.get("stop_loss"),
            target=signal_data.get("target"),
            confidence_score=signal_data.get("ml_confidence", 0.0),
            risk_score=risk_score,
            status=status,
            reason=reason
        )
        db.add(sig)
        await db.flush() # Populate ID
        return sig

    @staticmethod
    async def create_order_record(db: AsyncSession, 
                                  signal_id: Optional[int], 
                                  broker_order_id: Optional[str],
                                  token: str, 
                                  side: str, 
                                  quantity: int, 
                                  price: float, 
                                  order_type: str = "MKT", 
                                  trigger_price: float = 0.0) -> Order:
        """Saves an order execution request record to DB."""
        ord_rec = Order(
            signal_id=signal_id,
            broker_order_id=broker_order_id,
            symbol_token=token,
            side=side,
            order_type=order_type,
            quantity=quantity,
            price=price,
            trigger_price=trigger_price,
            status="SUBMITTED",
            trading_mode=settings.TRADING_MODE
        )
        db.add(ord_rec)
        await db.commit()
        return ord_rec

    @staticmethod
    async def update_order_status(db: AsyncSession, broker_order_id: str, status: str, filled_qty: int, avg_price: float, reject_reason: str = ""):
        """Updates status of placed order."""
        stmt = update(Order).where(Order.broker_order_id == broker_order_id).values(
            status=status,
            filled_quantity=filled_qty,
            average_price=avg_price,
            rejection_reason=reject_reason,
            updated_at=datetime.utcnow()
        )
        await db.execute(stmt)
        await db.commit()

    @staticmethod
    async def record_position(db: AsyncSession, token: str, symbol: str, quantity_change: int, fill_price: float):
        """Maintains dynamic positions in SQL."""
        stmt = select(Position).where(Position.symbol_token == token)
        result = await db.execute(stmt)
        pos = result.scalar_one_or_none()

        if not pos:
            # Create new position record
            pos = Position(
                symbol_token=token,
                symbol=symbol,
                quantity=quantity_change,
                average_price=fill_price,
                current_price=fill_price,
                unrealized_pnl=0.0,
                realized_pnl=0.0
            )
            db.add(pos)
        else:
            old_qty = pos.quantity
            old_avg = pos.average_price
            
            new_qty = old_qty + quantity_change
            
            if new_qty == 0:
                # Closed: calculate realized P&L
                realized = (fill_price - old_avg) * old_qty
                pos.realized_pnl += realized
                pos.quantity = 0
                pos.unrealized_pnl = 0.0
            else:
                if (old_qty > 0 and quantity_change > 0) or (old_qty < 0 and quantity_change < 0):
                    # Scaling up
                    pos.average_price = ((old_qty * old_avg) + (quantity_change * fill_price)) / new_qty
                else:
                    # Scaling down: realize portion of trade
                    reduced = min(abs(old_qty), abs(quantity_change))
                    realized = (fill_price - old_avg) * (reduced if old_qty > 0 else -reduced)
                    pos.realized_pnl += realized
                    
                pos.quantity = new_qty
                pos.current_price = fill_price
                pos.unrealized_pnl = (fill_price - pos.average_price) * new_qty
                
        await db.commit()

    @staticmethod
    async def record_trade_fill(db: AsyncSession, 
                                strategy_name: str, 
                                token: str, 
                                side: str, 
                                fill_price: float, 
                                quantity: int):
        """
        Logs a trade entry or completes a trade.
        """
        # Check if there is an open trade matching strategy & token
        stmt = select(Trade).where(
            Trade.strategy_name == strategy_name,
            Trade.symbol_token == token,
            Trade.status == "OPEN"
        )
        result = await db.execute(stmt)
        trade = result.scalar_one_or_none()
        
        if not trade:
            # Entry trade
            trade = Trade(
                strategy_name=strategy_name,
                symbol_token=token,
                side=side,
                entry_time=datetime.utcnow(),
                entry_price=fill_price,
                entry_quantity=quantity,
                status="OPEN"
            )
            db.add(trade)
        else:
            # Reversing or closing trade
            # Check if this exit side matches the opposite direction
            if trade.side != side:
                trade.exit_time = datetime.utcnow()
                trade.exit_price = fill_price
                trade.exit_quantity = quantity
                trade.status = "CLOSED"
                
                # realized pnl calculation
                pnl = (fill_price - trade.entry_price) * trade.entry_quantity
                if trade.side == "SELL":
                    pnl = -pnl
                    
                trade.pnl = pnl
                trade.risk_reward_ratio = pnl / (abs(trade.entry_price - fill_price) + 1e-10)
                
        await db.commit()

    @staticmethod
    async def log_risk_event(db: AsyncSession, event_type: str, message: str, severity: str = "HIGH", action: str = ""):
        """Persists risk breaches."""
        event = RiskEvent(
            event_type=event_type,
            message=message,
            severity=severity,
            action_taken=action
        )
        db.add(event)
        await db.commit()
