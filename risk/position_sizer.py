import json
import logging
from config.settings import settings

logger = logging.getLogger(__name__)

class PositionSizer:
    def __init__(self, config_path: str = "knowledge/risk/position_sizing.json"):
        self.config_path = config_path
        self._load_config()

    def _load_config(self):
        try:
            with open(self.config_path, "r") as f:
                self.config = json.load(f)
        except Exception as e:
            logger.error(f"Error loading position sizing config: {e}")
            self.config = {
                "max_equity_allocation_per_trade_pct": 20.0,
                "max_options_allocation_per_trade_pct": 5.0,
                "risk_per_trade_pct": 1.0,
                "atr_multiplier_for_stop_loss": 2.0
            }

    def calculate_quantity(self, 
                           equity: float, 
                           entry_price: float, 
                           stop_loss: float, 
                           instrument_type: str, 
                           lot_size: int = 1,
                           volatility_regime: str = "NORMAL") -> int:
        """
        Calculates the quantity to trade based on risk per trade and distance to stop loss.
        Applies lot size rounding and instrument-specific boundaries.
        """
        if entry_price <= 0 or stop_loss <= 0 or entry_price == stop_loss:
            return 0

        # Risk amount based on equity percentage
        risk_pct = self.config.get("risk_per_trade_pct", 1.0)
        
        if instrument_type == "OPTIONS":
            # Options have lower risk allocation
            risk_pct = self.config.get("options_risk_per_trade_pct", 0.5)

        risk_amount = equity * (risk_pct / 100.0)
        
        # Risk per unit
        risk_per_unit = abs(entry_price - stop_loss)
        
        # Raw quantity based on risk
        raw_qty = risk_amount / risk_per_unit
        
        # Adjust for volatility regime
        if volatility_regime == "HIGH" and instrument_type == "OPTIONS":
            # Cut options size in half in high volatility
            raw_qty *= self.config.get("options_size_multiplier_high_volatility", 0.5)
        
        # Standard capital allocation limit check
        max_alloc_pct = self.config.get("max_equity_allocation_per_trade_pct", 20.0)
        max_capital_alloc = equity * (max_alloc_pct / 100.0)
        max_qty_by_capital = max_capital_alloc / entry_price
        
        qty = min(raw_qty, max_qty_by_capital)

        # Enforce contract lot size rounding (down)
        if instrument_type in ["FUTURES", "OPTIONS"]:
            lots = int(qty // lot_size)
            
            # Enforce max lots rule for futures
            if instrument_type == "FUTURES":
                max_lots = 2  # Hardcoded professional limit or via rules
                lots = min(lots, max_lots)
                
            qty = lots * lot_size
        else:
            # Stocks
            qty = int(qty)
            
        logger.info(f"Sizer output: Qty={qty} (Raw={raw_qty:.2f}, CapitalLimit={max_qty_by_capital:.2f}) for instrument {instrument_type}")
        return max(qty, 0)
