"""
models.py — Order data models and status definitions.

Defines the complete lifecycle of a trading order.
Every field maps to real OMS/EMS terminology used
in FX and ETD trading environments.
"""

from pydantic import BaseModel, Field
from enum import Enum
from datetime import datetime
from typing import Optional


class OrderStatus(str, Enum):
    """
    Order lifecycle states.
    These are the exact states used in production OMS systems.
    """
    NEW              = "NEW"
    ACKNOWLEDGED     = "ACKNOWLEDGED"
    PARTIALLY_FILLED = "PARTIALLY_FILLED"
    FILLED           = "FILLED"
    CANCELLED        = "CANCELLED"
    REJECTED         = "REJECTED"
    PENDING_CANCEL   = "PENDING_CANCEL"


class OrderSide(str, Enum):
    BUY  = "BUY"
    SELL = "SELL"


class AssetClass(str, Enum):
    FX          = "FX"           # Foreign Exchange
    ETD_FUTURE  = "ETD_FUTURE"   # Exchange Traded Future
    ETD_OPTION  = "ETD_OPTION"   # Exchange Traded Option
    EQUITY      = "EQUITY"


class Order(BaseModel):
    """
    Core order model — mirrors a real OMS order ticket.

    In production: this object is persisted in a database
    and updated as execution reports arrive via FIX.
    """
    order_id:      str
    symbol:        str = Field(..., description="e.g. EUR/USD, AAPL, ESZ4")
    side:          OrderSide
    quantity:      float = Field(..., gt=0)
    price:         float = Field(..., gt=0)
    asset_class:   AssetClass = AssetClass.FX
    status:        OrderStatus = OrderStatus.NEW
    filled_qty:    float = 0.0
    avg_fill_price: Optional[float] = None
    created_at:    datetime = Field(default_factory=datetime.utcnow)
    updated_at:    datetime = Field(default_factory=datetime.utcnow)
    reject_reason: Optional[str] = None
    stp_processed: bool = False


class FillRequest(BaseModel):
    """Request to fill (execute) an order — comes from the exchange."""
    order_id:   str
    fill_qty:   float = Field(..., gt=0)
    fill_price: float = Field(..., gt=0)


class CancelRequest(BaseModel):
    """Request to cancel an order."""
    order_id: str
    reason:   Optional[str] = "Client request"


class NewOrderRequest(BaseModel):
    """Request to create a new order."""
    symbol:      str
    side:        OrderSide
    quantity:    float = Field(..., gt=0)
    price:       float = Field(..., gt=0)
    asset_class: AssetClass = AssetClass.FX