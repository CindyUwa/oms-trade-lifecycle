"""
stp.py — Straight Through Processing (post-trade).

STP = automatic processing of a trade after execution,
with no manual intervention required.

When an order is FILLED, STP automatically:
1. Generates trade confirmation
2. Sends settlement instructions
3. Updates positions
4. Triggers regulatory reporting

In production: STP failures are critical incidents.
A failed STP means manual intervention, delays,
potential settlement failures, and regulatory risk.

This is exactly what Talan FX/ETD support monitors.
"""

from models import Order, OrderStatus
from datetime import datetime, timedelta


def process_stp(order: Order) -> dict:
    """
    Run STP processing for a filled order.

    Returns STP result with:
    - confirmation details
    - settlement instructions
    - position update
    - regulatory flag
    """
    if order.status != OrderStatus.FILLED:
        return {
            "success": False,
            "error": f"STP only runs on FILLED orders. Current: {order.status}"
        }

    # Step 1 — Trade Confirmation
    confirmation = {
        "confirmation_id": f"CONF-{order.order_id}",
        "trade_date":      datetime.utcnow().strftime("%Y-%m-%d"),
        "symbol":          order.symbol,
        "side":            order.side,
        "quantity":        order.filled_qty,
        "avg_price":       order.avg_fill_price,
        "notional":        round(order.filled_qty * order.avg_fill_price, 2),
        "status":          "CONFIRMED"
    }

    # Step 2 — Settlement Instructions
    # Standard settlement: T+2 for FX, T+1 for ETD
    settlement_days = 1 if "ETD" in order.asset_class else 2
    settlement_date = (datetime.utcnow() +
                      timedelta(days=settlement_days)).strftime("%Y-%m-%d")

    settlement = {
        "settlement_id":   f"SETT-{order.order_id}",
        "settlement_date": settlement_date,
        "settlement_type": "T+1" if settlement_days == 1 else "T+2",
        "amount":          confirmation["notional"],
        "currency":        order.symbol.split("/")[-1] if "/" in order.symbol else "USD",
        "status":          "PENDING"
    }

    # Step 3 — Position Update
    position_update = {
        "symbol":    order.symbol,
        "side":      order.side,
        "quantity":  order.filled_qty,
        "price":     order.avg_fill_price,
        "pnl_flag":  "MARK_TO_MARKET_REQUIRED"
    }

    # Step 4 — Regulatory Reporting
    # MiFID II requires trade reporting within 1 minute
    regulatory = {
        "report_id":       f"REG-{order.order_id}",
        "regulation":      "MiFID II" if order.asset_class in ["FX", "ETD_FUTURE"] else "N/A",
        "reporting_deadline": "T+1 day",
        "status":          "PENDING_SUBMISSION"
    }

    return {
        "success":        True,
        "order_id":       order.order_id,
        "stp_timestamp":  datetime.utcnow().isoformat(),
        "confirmation":   confirmation,
        "settlement":     settlement,
        "position_update": position_update,
        "regulatory":     regulatory
    }