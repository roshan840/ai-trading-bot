import logging
import uuid
from datetime import datetime
from typing import Dict, List, Any, Optional

logger = logging.getLogger(__name__)

class PaperTradingSimulator:
    def __init__(self, initial_balance: float = 1000000.0):
        self.balance = initial_balance
        self.initial_balance = initial_balance
        
        # In-memory tracking
        # order_id -> order details
        self.orders: Dict[str, Dict[str, Any]] = {}
        # token -> position details
        self.positions: Dict[str, Dict[str, Any]] = {}
        
        logger.info(f"Paper Trading Simulator initialized with balance: {self.balance:.2f} INR")

    def get_equity(self) -> float:
        """Calculates total account equity (Balance + Floating P&L)."""
        floating_pnl = sum(pos["unrealized_pnl"] for pos in self.positions.values())
        return self.balance + floating_pnl

    def get_margin_utilization(self) -> float:
        """Calculates margin utilization. Assumes 20% margin required for active exposures."""
        exposure = sum(abs(pos["quantity"]) * pos["average_price"] for pos in self.positions.values())
        margin_required = exposure * 0.20
        equity = self.get_equity()
        return (margin_required / equity) * 100.0 if equity > 0 else 0.0

    def get_positions(self) -> List[Dict[str, Any]]:
        """Returns active positions list."""
        return list(self.positions.values())

    def get_orders(self) -> List[Dict[str, Any]]:
        """Returns orders list."""
        return list(self.orders.values())

    def submit_order(self, 
                     symbol_token: str, 
                     symbol: str,
                     side: str, 
                     quantity: int, 
                     price: float, 
                     order_type: str = "MKT", 
                     trigger_price: float = 0.0) -> str:
        """Submits a simulated order."""
        order_id = f"SIM_ORD_{uuid.uuid4().hex[:8].upper()}"
        
        self.orders[order_id] = {
            "order_id": order_id,
            "symbol_token": symbol_token,
            "symbol": symbol,
            "side": side.upper(),
            "quantity": quantity,
            "price": price,
            "order_type": order_type.upper(),
            "trigger_price": trigger_price,
            "status": "SUBMITTED",
            "filled_quantity": 0,
            "average_price": 0.0,
            "created_at": datetime.now().isoformat()
        }
        
        logger.info(f"[Simulator] Order {order_id} submitted: {side} {quantity} {symbol} @ {price} ({order_type})")
        return order_id

    def cancel_order(self, order_id: str) -> bool:
        """Cancels a pending simulated order."""
        if order_id in self.orders:
            order = self.orders[order_id]
            if order["status"] in ["PENDING", "SUBMITTED"]:
                order["status"] = "CANCELLED"
                logger.info(f"[Simulator] Order {order_id} cancelled.")
                return True
        return False

    def on_tick(self, tick: Dict[str, Any]):
        """
        Processes tick data to execute open orders and update floating P&L.
        """
        token = tick["symbol_token"]
        price = tick["last_price"]
        
        # 1. Update active positions pricing and floating P&L
        if token in self.positions:
            pos = self.positions[token]
            pos["current_price"] = price
            # Long position: (current - entry) * qty
            # Short position: (entry - current) * abs(qty) (quantity is negative for shorts)
            pos["unrealized_pnl"] = (price - pos["average_price"]) * pos["quantity"]

        # 2. Match pending orders
        for order_id, order in self.orders.items():
            if order["symbol_token"] != token or order["status"] not in ["PENDING", "SUBMITTED"]:
                continue
                
            qty = order["quantity"]
            side = order["side"]
            otype = order["order_type"]
            limit_price = order["price"]
            trigger = order["trigger_price"]
            
            should_fill = False
            fill_price = price
            
            if otype == "MKT":
                should_fill = True
                fill_price = price # Fill at last price
            elif otype == "LMT":
                if side == "BUY" and price <= limit_price:
                    should_fill = True
                    fill_price = limit_price
                elif side == "SELL" and price >= limit_price:
                    should_fill = True
                    fill_price = limit_price
            elif "SL" in otype:
                # Stop loss order
                if side == "BUY" and price >= trigger:
                    should_fill = True
                    fill_price = price if otype == "SL-MKT" else limit_price
                elif side == "SELL" and price <= trigger:
                    should_fill = True
                    fill_price = price if otype == "SL-MKT" else limit_price
                    
            if should_fill:
                self._execute_fill(order, fill_price)

    def _execute_fill(self, order: Dict[str, Any], fill_price: float):
        """Executes transaction fill, updating balance and positions."""
        order["status"] = "FILLED"
        order["filled_quantity"] = order["quantity"]
        order["average_price"] = fill_price
        
        token = order["symbol_token"]
        qty = order["quantity"]
        side = order["side"]
        symbol = order["symbol"]
        
        # Calculate cash change
        tx_val = qty * fill_price
        cash_change = -tx_val if side == "BUY" else tx_val
        self.balance += cash_change
        
        # Update positions
        if token not in self.positions:
            self.positions[token] = {
                "symbol_token": token,
                "symbol": symbol,
                "quantity": qty if side == "BUY" else -qty,
                "average_price": fill_price,
                "current_price": fill_price,
                "unrealized_pnl": 0.0,
                "realized_pnl": 0.0
            }
        else:
            pos = self.positions[token]
            old_qty = pos["quantity"]
            old_avg = pos["average_price"]
            
            trade_qty = qty if side == "BUY" else -qty
            new_qty = old_qty + trade_qty
            
            if new_qty == 0:
                # Closed position
                realized = (fill_price - old_avg) * old_qty
                pos["realized_pnl"] += realized
                # Credit realized PnL back to balance
                self.balance += (fill_price - old_avg) * old_qty
                
                # Delete position
                del self.positions[token]
                logger.info(f"[Simulator] Position closed for {symbol} @ {fill_price}. Realized PnL: {realized:.2f}")
                return
            
            # If position is scaling or reversing
            if (old_qty > 0 and trade_qty > 0) or (old_qty < 0 and trade_qty < 0):
                # Adding to position: calculate new average price
                total_cost = (old_qty * old_avg) + (trade_qty * fill_price)
                pos["average_price"] = total_cost / new_qty
            else:
                # Reducing position: realize part of P&L
                reduced_qty = min(abs(old_qty), abs(trade_qty))
                # Direct reduction: sign depends on original direction
                realized = (fill_price - old_avg) * (reduced_qty if old_qty > 0 else -reduced_qty)
                pos["realized_pnl"] += realized
                self.balance += realized
                
            pos["quantity"] = new_qty
            pos["current_price"] = fill_price
            pos["unrealized_pnl"] = (fill_price - pos["average_price"]) * new_qty

        logger.info(f"[Simulator] Order {order['order_id']} FILLED: {side} {qty} {symbol} @ {fill_price}. Cash Balance: {self.balance:.2f}")

    def square_off_all(self):
        """Immediately closes all open positions at current pricing."""
        logger.info("[Simulator] EMERGENCY CLEARANCE - Squaring off all positions.")
        for token, pos in list(self.positions.items()):
            qty = pos["quantity"]
            price = pos["current_price"]
            symbol = pos["symbol"]
            
            # Reverse order
            side = "SELL" if qty > 0 else "BUY"
            close_qty = abs(qty)
            
            order_id = self.submit_order(token, symbol, side, close_qty, price, "MKT")
            # Force match tick
            tick = {
                "symbol_token": token,
                "last_price": price,
                "volume": 100,
                "timestamp": datetime.now().timestamp()
            }
            self.on_tick(tick)
