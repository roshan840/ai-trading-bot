from prometheus_client import Gauge, Counter

# Define monitoring metrics
EQUITY_GAUGE = Gauge(
    "trading_account_equity",
    "Total account equity including cash and floating PnL"
)

ACTIVE_POSITIONS = Gauge(
    "trading_active_positions_count",
    "Number of active open positions"
)

REALIZED_PNL_GAUGE = Gauge(
    "trading_realized_pnl_inr",
    "Realized session P&L in INR"
)

UNREALIZED_PNL_GAUGE = Gauge(
    "trading_unrealized_pnl_inr",
    "Floating session P&L in INR"
)

ORDERS_PLACED = Counter(
    "trading_orders_placed_total",
    "Total number of orders submitted to broker/simulator",
    ["side", "status"]
)

RISK_BREACHES = Counter(
    "trading_risk_breaches_total",
    "Number of deterministic risk engine breaches",
    ["event_type"]
)

def update_metrics(equity: float, active_pos: int, realized_pnl: float, unrealized_pnl: float):
    """Updates the values of gauges exported to Prometheus."""
    EQUITY_GAUGE.set(equity)
    ACTIVE_POSITIONS.set(active_pos)
    REALIZED_PNL_GAUGE.set(realized_pnl)
    UNREALIZED_PNL_GAUGE.set(unrealized_pnl)

def increment_order_count(side: str, status: str):
    ORDERS_PLACED.labels(side=side, status=status).inc()

def increment_risk_breach(event_type: str):
    RISK_BREACHES.labels(event_type=event_type).inc()
