import pandas as pd
import numpy as np
import logging
from typing import List, Dict, Any, Type
from strategies.base import BaseStrategy
from backtesting.metrics import PerformanceMetrics
from indicators.engine import TechnicalIndicators

logger = logging.getLogger(__name__)

class HistoricalBacktester:
    def __init__(self, initial_capital: float = 100000.0):
        self.initial_capital = initial_capital
        self.reset()

    def reset(self):
        self.capital = self.initial_capital
        self.positions: List[Dict[str, Any]] = []
        self.trade_history: List[Dict[str, Any]] = []
        self.equity_curve: List[float] = []

    def run_backtest(self, 
                     strategy: BaseStrategy, 
                     df: pd.DataFrame, 
                     lot_size: int = 1,
                     instrument_type: str = "STOCKS") -> Dict[str, Any]:
        """
        Runs the backtest simulation over candles.
        """
        self.reset()
        
        # 1. Apply indicators
        df = TechnicalIndicators.apply_all(df)
        
        # 2. Main backtest loop
        # We need enough data to generate indicators
        start_idx = 50
        
        for i in range(start_idx, len(df)):
            candle_slice = df.iloc[:i]
            current_row = df.iloc[i]
            
            # Tick represents execution pricing
            mock_tick = {
                "symbol_token": "BACKTEST",
                "last_price": current_row["close"],
                "timestamp": current_row.name if hasattr(current_row.name, "timestamp") else i
            }
            
            current_price = mock_tick["last_price"]
            
            # 2a. Check active positions for Stop Loss or Target breaches
            for pos in list(self.positions):
                side = pos["side"]
                sl = pos["stop_loss"]
                target = pos["target"]
                qty = pos["quantity"]
                entry_price = pos["entry_price"]
                
                triggered = False
                exit_price = current_price
                reason = "Target Hit"
                
                # Check target
                if side == "BUY" and current_row["high"] >= target:
                    triggered = True
                    exit_price = target
                elif side == "SELL" and current_row["low"] <= target:
                    triggered = True
                    exit_price = target
                    
                # Check stop loss
                if side == "BUY" and current_row["low"] <= sl:
                    triggered = True
                    exit_price = sl
                    reason = "Stop Loss Hit"
                elif side == "SELL" and current_row["high"] >= sl:
                    triggered = True
                    exit_price = sl
                    reason = "Stop Loss Hit"
                    
                if triggered:
                    # Calculate realized P&L
                    pnl = (exit_price - entry_price) * qty
                    if side == "SELL":
                        pnl = -pnl
                        
                    self.capital += pnl
                    self.trade_history.append({
                        "side": side,
                        "entry_time": pos["entry_time"],
                        "entry_price": entry_price,
                        "exit_time": current_row.name,
                        "exit_price": exit_price,
                        "quantity": qty,
                        "pnl": pnl,
                        "reason": reason
                    })
                    self.positions.remove(pos)

            # 2b. Evaluate strategy for new entry signals (only if no open position)
            if not self.positions:
                signal = strategy.generate_signal(candle_slice, mock_tick)
                if signal and signal.get("action") == "ENTRY":
                    # Determine sizing
                    risk_per_unit = abs(signal["price"] - signal["stop_loss"])
                    risk_capital = self.capital * 0.01 # Risk 1% of capital
                    
                    raw_qty = risk_capital / (risk_per_unit + 1e-10)
                    # Round down based on lot size
                    qty = int(raw_qty // lot_size) * lot_size
                    
                    if qty > 0 and (qty * current_price) <= self.capital:
                        self.positions.append({
                            "side": signal["side"],
                            "entry_time": current_row.name,
                            "entry_price": current_price,
                            "quantity": qty,
                            "stop_loss": signal["stop_loss"],
                            "target": signal["target"]
                        })
                        
            # Track equity curve
            floating_pnl = 0.0
            for pos in self.positions:
                side = pos["side"]
                qty = pos["quantity"]
                entry_price = pos["entry_price"]
                pnl = (current_price - entry_price) * qty
                if side == "SELL":
                    pnl = -pnl
                floating_pnl += pnl
                
            self.equity_curve.append(self.capital + floating_pnl)

        # 3. Calculate Performance Metrics
        trade_pnls = [t["pnl"] for t in self.trade_history]
        days = max(len(df) - start_idx, 1) # simple mapping
        
        summary = PerformanceMetrics.generate_summary_report(
            initial_capital=self.initial_capital,
            trade_pnls=trade_pnls,
            daily_balances=self.equity_curve,
            days=days
        )
        
        summary["trades"] = self.trade_history
        return summary
