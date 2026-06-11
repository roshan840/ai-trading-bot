import json
from typing import Dict, Any

class BacktestReportGenerator:
    @staticmethod
    def generate_markdown_report(summary: Dict[str, Any], strategy_name: str) -> str:
        """Generates a detailed markdown report of the backtest run."""
        trades = summary.get("trades", [])
        wins = sum(1 for t in trades if t["pnl"] > 0)
        losses = sum(1 for t in trades if t["pnl"] < 0)
        
        md = f"""# Backtest Report: {strategy_name}

## Executive Summary
- **Initial Capital**: {summary.get('initial_capital'):,.2f} INR
- **Final Equity**: {summary.get('final_equity'):,.2f} INR
- **Total P&L**: {summary.get('total_pnl'):+,.2f} INR ({summary.get('pnl_pct'):+.2f}%)
- **Annualized Return (CAGR)**: {summary.get('cagr_pct'):.2f}%
- **Max Drawdown**: {summary.get('max_drawdown_pct'):.2f}%

## Risk-Adjusted Metrics
- **Sharpe Ratio**: {summary.get('sharpe_ratio'):.2f}
- **Sortino Ratio**: {summary.get('sortino_ratio'):.2f}
- **Profit Factor**: {summary.get('profit_factor'):.2f}

## Trade Performance
- **Total Trades**: {summary.get('total_trades')}
- **Winning Trades**: {wins}
- **Losing Trades**: {losses}
- **Win Rate**: {summary.get('win_rate_pct'):.2f}%

## Trade Logs
| Side | Entry Price | Exit Price | Qty | P&L | Exit Reason |
| :--- | :--- | :--- | :--- | :--- | :--- |
"""
        for t in trades[:30]:  # Limit to first 30 trades for presentation
            md += f"| {t['side']} | {t['entry_price']:.2f} | {t['exit_price']:.2f} | {t['quantity']} | {t['pnl']:+,.2f} | {t['reason']} |\n"
            
        if len(trades) > 30:
            md += f"\n*...and {len(trades) - 30} more trades.*"

        return md
