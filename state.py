"""
state.py — Order state machine.

Enforces valid transitions between order states.
This is the core of any OMS — you cannot move an order
to an invalid state (e.g. fill a cancelled order).

State machine pattern is standard in:
- OMS/EMS systems
- FIX engine implementations
- Post-trade processing systems

Valid transitions:
NEW              → ACKNOWLEDGED, REJECTED, CANCELLED
ACKNOWLEDGED     → PARTIALLY_FILLED, FILLED, CANCELLED, PENDING_CANCEL
PARTIALLY_FILLED → FILLED, CANCELLED, PENDING_CANCEL
PENDING_CANCEL   → CANCELLED, FILLED (if fill arrived before cancel)
FILLED           → terminal state (no further transitions)
CANCELLED        → terminal state
REJECTED         → terminal state
"""

from models import Order, OrderStatus, FillRequest, CancelRequest
from datetime import datetime


# Define valid state transitions
VALID_TRANSITIONS = {
    OrderStatus.NEW: [
        OrderStatus.ACKNOWLEDGED,
        OrderStatus.REJECTED,
        OrderStatus.CANCELLED
    ],
    OrderStatus.ACKNOWLEDGED: [
        OrderStatus.PARTIALLY_FILLED,
        OrderStatus.FILLED,
        OrderStatus.PENDING_CANCEL,
        OrderStatus.CANCELLED,
        OrderStatus.REJECTED
    ],
    OrderStatus.PARTIALLY_FILLED: [
        OrderStatus.FILLED,
        OrderStatus.PENDING_CANCEL,
        OrderStatus.CANCELLED
    ],
    OrderStatus.PENDING_CANCEL: [
        OrderStatus.CANCELLED,
        OrderStatus.FILLED  # race condition: fill arrived before cancel confirmed
    ],
    OrderStatus.FILLED:    [],  # terminal
    OrderStatus.CANCELLED: [],  # terminal
    OrderStatus.REJECTED:  [],  # terminal
}


def can_transition(order: Order, new_status: OrderStatus) -> bool:
    """Check if a state transition is valid."""
    return new_status in VALID_TRANSITIONS.get(order.status, [])


def acknowledge_order(order: Order) -> Order:
    """
    Broker acknowledges receipt of order.
    Transition: NEW → ACKNOWLEDGED
    """
    if not can_transition(order, OrderStatus.ACKNOWLEDGED):
        raise ValueError(
            f"Cannot acknowledge order in status {order.status}"
        )
    order.status = OrderStatus.ACKNOWLEDGED
    order.updated_at = datetime.utcnow()
    return order


def fill_order(order: Order, fill: FillRequest) -> Order:
    """
    Apply a fill (full or partial) to an order.
    Transition: ACKNOWLEDGED/PARTIALLY_FILLED → FILLED or PARTIALLY_FILLED

    Calculates average fill price — critical for P&L reporting.
    """
    if order.status not in [
        OrderStatus.ACKNOWLEDGED,
        OrderStatus.PARTIALLY_FILLED,
        OrderStatus.PENDING_CANCEL
    ]:
        raise ValueError(
            f"Cannot fill order in status {order.status}"
        )

    if fill.fill_qty > (order.quantity - order.filled_qty):
        raise ValueError(
            f"Fill quantity {fill.fill_qty} exceeds remaining "
            f"{order.quantity - order.filled_qty}"
        )

    # Calculate weighted average fill price
    if order.filled_qty > 0 and order.avg_fill_price:
        total_value = (order.filled_qty * order.avg_fill_price +
                      fill.fill_qty * fill.fill_price)
        order.avg_fill_price = total_value / (order.filled_qty + fill.fill_qty)
    else:
        order.avg_fill_price = fill.fill_price

    order.filled_qty += fill.fill_qty

    # Determine new status
    if order.filled_qty >= order.quantity:
        order.status = OrderStatus.FILLED
    else:
        order.status = OrderStatus.PARTIALLY_FILLED

    order.updated_at = datetime.utcnow()
    return order


def cancel_order(order: Order, cancel: CancelRequest) -> Order:
    """
    Cancel an order.
    Transition: NEW/ACKNOWLEDGED/PARTIALLY_FILLED → CANCELLED

    Cannot cancel a FILLED or already CANCELLED order.
    """
    if not can_transition(order, OrderStatus.CANCELLED):
        raise ValueError(
            f"Cannot cancel order in status {order.status}. "
            f"Order may already be filled or cancelled."
        )
    order.status = OrderStatus.PENDING_CANCEL
    order.updated_at = datetime.utcnow()

    # Immediate cancellation confirmation (simplified)
    order.status = OrderStatus.CANCELLED
    order.updated_at = datetime.utcnow()
    return order


def reject_order(order: Order, reason: str) -> Order:
    """
    Reject an order.
    Transition: NEW/ACKNOWLEDGED → REJECTED
    """
    if not can_transition(order, OrderStatus.REJECTED):
        raise ValueError(
            f"Cannot reject order in status {order.status}"
        )
    order.status = OrderStatus.REJECTED
    order.reject_reason = reason
    order.updated_at = datetime.utcnow()
    return order