import numpy as np
import pandas as pd
from typing import Dict, List, Any

class PerformanceMetrics:
    @staticmethod
    def calculate_cagr(initial_capital: float, final_equity: float, days: int) -> float:
        """Calculates Compound Annual Growth Rate (CAGR)."""
        if initial_capital <= 0 or final_equity <= 0 or days <= 0:
            return 0.0
        years = days / 365.0
        return ((final_equity / initial_capital) ** (1.0 / years)) - 1.0

    @staticmethod
    def calculate_sharpe_ratio(returns: pd.Series, risk_free_rate: float = 0.05) -> float:
        """Calculates annualized Sharpe Ratio (assuming daily returns)."""
        if len(returns) < 2:
            return 0.0
        excess_returns = returns - (risk_free_rate / 252.0)
        mean_excess = excess_returns.mean()
        std_excess = excess_returns.std()
        if std_excess == 0:
            return 0.0
        return (mean_excess / std_excess) * np.sqrt(252.0)

    @staticmethod
    def calculate_sortino_ratio(returns: pd.Series, risk_free_rate: float = 0.05) -> float:
        """Calculates annualized Sortino Ratio focusing on downside volatility."""
        if len(returns) < 2:
            return 0.0
        excess_returns = returns - (risk_free_rate / 252.0)
        mean_excess = excess_returns.mean()
        # Filter negative returns
        downside_returns = excess_returns[excess_returns < 0]
        downside_std = downside_returns.std()
        if downside_std == 0 or np.isnan(downside_std):
            return 0.0
        return (mean_excess / downside_std) * np.sqrt(252.0)

    @staticmethod
    def calculate_max_drawdown(equity_curve: pd.Series) -> float:
        """Calculates maximum peak-to-trough drawdown percentage."""
        if len(equity_curve) < 2:
            return 0.0
        # Rolling peak
        rolling_max = equity_curve.cummax()
        drawdowns = (equity_curve - rolling_max) / rolling_max
        return float(drawdowns.min())

    @staticmethod
    def calculate_win_rate(pnls: List[float]) -> float:
        """Calculates ratio of winning trades to total trades."""
        if not pnls:
            return 0.0
        wins = sum(1 for p in pnls if p > 0)
        return wins / len(pnls)

    @staticmethod
    def calculate_profit_factor(pnls: List[float]) -> float:
        """Calculates profit factor (gross profits / gross losses)."""
        gross_profits = sum(p for p in pnls if p > 0)
        gross_losses = abs(sum(p for p in pnls if p < 0))
        if gross_losses == 0:
            return float("inf") if gross_profits > 0 else 1.0
        return gross_profits / gross_losses

    @classmethod
    def generate_summary_report(cls, 
                                initial_capital: float, 
                                trade_pnls: List[float], 
                                daily_balances: List[float], 
                                days: int) -> Dict[str, Any]:
        """Synthesizes a full portfolio performance report."""
        if not daily_balances:
            daily_balances = [initial_capital]
            
        final_equity = daily_balances[-1]
        cagr = cls.calculate_cagr(initial_capital, final_equity, days)
        
        balance_series = pd.Series(daily_balances)
        daily_returns = balance_series.pct_change().dropna()
        
        sharpe = cls.calculate_sharpe_ratio(daily_returns)
        sortino = cls.calculate_sortino_ratio(daily_returns)
        max_dd = cls.calculate_max_drawdown(balance_series)
        
        win_rate = cls.calculate_win_rate(trade_pnls)
        profit_factor = cls.calculate_profit_factor(trade_pnls)
        
        total_pnl = sum(trade_pnls)
        
        return {
            "initial_capital": initial_capital,
            "final_equity": final_equity,
            "total_trades": len(trade_pnls),
            "total_pnl": total_pnl,
            "pnl_pct": (total_pnl / initial_capital) * 100.0 if initial_capital > 0 else 0.0,
            "cagr_pct": cagr * 100.0,
            "sharpe_ratio": sharpe,
            "sortino_ratio": sortino,
            "max_drawdown_pct": max_dd * 100.0,
            "win_rate_pct": win_rate * 100.0,
            "profit_factor": profit_factor
        }
