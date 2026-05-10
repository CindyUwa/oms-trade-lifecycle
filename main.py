"""
main.py — OMS FastAPI application.

Endpoints:
    POST /orders              → create new order
    POST /orders/{id}/fill    → fill an order (full or partial)
    POST /orders/{id}/cancel  → cancel an order
    POST /orders/{id}/reject  → reject an order
    GET  /orders/{id}         → get order details
    GET  /orders              → list all orders
    GET  /orders/{id}/stp     → run STP processing
    GET  /health              → health check

Usage:
    pip install fastapi uvicorn pydantic
    uvicorn main:app --reload
    Docs: http://localhost:8000/docs
"""

import uuid
import logging
from fastapi import FastAPI, HTTPException

from models import (
    Order, NewOrderRequest, FillRequest,
    CancelRequest, OrderStatus
)
from state import acknowledge_order, fill_order, cancel_order, reject_order
from stp import process_stp

# ── Logging ───────────────────────────────────────────────────────────────────
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s | %(levelname)-8s | %(name)s | %(message)s"
)
log = logging.getLogger("oms")

# ── App ───────────────────────────────────────────────────────────────────────
app = FastAPI(
    title="OMS Mini — Order Management System",
    version="1.0.0",
    description="""
    Mini Order Management System simulating the complete
    trade lifecycle for FX and ETD instruments.

    Covers: order creation, acknowledgement, partial fills,
    full execution, cancellation, rejection, and STP processing.

    State machine enforces valid transitions at every step.
    """
)

# In-memory order store
_orders: dict = {}


@app.get("/health")
async def health():
    return {
        "status": "healthy",
        "orders": len(_orders),
        "filled": sum(1 for o in _orders.values()
                      if o.status == OrderStatus.FILLED)
    }


@app.post("/orders", status_code=201)
async def create_order(request: NewOrderRequest):
    """
    Create a new order and acknowledge it immediately.
    In production: acknowledgement comes from the exchange via FIX.
    """
    order_id = f"ORD-{uuid.uuid4().hex[:8].upper()}"

    order = Order(
        order_id=order_id,
        symbol=request.symbol,
        side=request.side,
        quantity=request.quantity,
        price=request.price,
        asset_class=request.asset_class
    )

    # Auto-acknowledge (in prod: comes from FIX Execution Report)
    order = acknowledge_order(order)
    _orders[order_id] = order

    log.info("New order created: %s %s %s %s @ %s",
             order_id, order.side, order.quantity,
             order.symbol, order.price)

    return {"order_id": order_id, "status": order.status}


@app.post("/orders/{order_id}/fill")
async def fill(order_id: str, request: FillRequest):
    """
    Apply a fill to an order.
    Simulates an Execution Report arriving from the exchange.
    """
    if order_id not in _orders:
        raise HTTPException(404, f"Order {order_id} not found")

    request.order_id = order_id
    try:
        order = fill_order(_orders[order_id], request)
        _orders[order_id] = order
        log.info("Fill applied: %s filled %s @ %s status=%s",
                 order_id, request.fill_qty,
                 request.fill_price, order.status)
        return {
            "order_id": order_id,
            "status": order.status,
            "filled_qty": order.filled_qty,
            "avg_fill_price": order.avg_fill_price
        }
    except ValueError as e:
        raise HTTPException(400, str(e))


@app.post("/orders/{order_id}/cancel")
async def cancel(order_id: str, request: CancelRequest):
    """Cancel an order."""
    if order_id not in _orders:
        raise HTTPException(404, f"Order {order_id} not found")

    request.order_id = order_id
    try:
        order = cancel_order(_orders[order_id], request)
        _orders[order_id] = order
        log.info("Order cancelled: %s", order_id)
        return {"order_id": order_id, "status": order.status}
    except ValueError as e:
        raise HTTPException(400, str(e))


@app.post("/orders/{order_id}/reject")
async def reject(order_id: str, reason: str = "Risk limit exceeded"):
    """Reject an order."""
    if order_id not in _orders:
        raise HTTPException(404, f"Order {order_id} not found")

    try:
        order = reject_order(_orders[order_id], reason)
        _orders[order_id] = order
        log.info("Order rejected: %s reason=%s", order_id, reason)
        return {
            "order_id": order_id,
            "status": order.status,
            "reason": reason
        }
    except ValueError as e:
        raise HTTPException(400, str(e))


@app.get("/orders/{order_id}/stp")
async def run_stp(order_id: str):
    """
    Run STP processing for a filled order.
    Returns confirmation, settlement instructions,
    position update, and regulatory reporting details.
    """
    if order_id not in _orders:
        raise HTTPException(404, f"Order {order_id} not found")

    result = process_stp(_orders[order_id])

    if not result["success"]:
        raise HTTPException(400, result["error"])

    _orders[order_id].stp_processed = True
    return result


@app.get("/orders/{order_id}")
async def get_order(order_id: str):
    if order_id not in _orders:
        raise HTTPException(404, f"Order {order_id} not found")
    return _orders[order_id]


@app.get("/orders")
async def list_orders():
    return {
        "count": len(_orders),
        "orders": list(_orders.values())
    }