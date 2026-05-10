# API Contracts — OMS Trade Lifecycle System

## POST /orders
Create a new order.

**Request:**
```json
{
  "symbol": "EUR/USD",
  "side": "BUY",
  "quantity": 10000000,
  "price": 1.0823,
  "asset_class": "FX"
}
```

**Response 201:**
```json
{
  "order_id": "ORD-A1B2C3D4",
  "status": "ACKNOWLEDGED"
}
```

## POST /orders/{id}/fill
Apply a fill to an order.

**Request:**
```json
{
  "order_id": "ORD-A1B2C3D4",
  "fill_qty": 6000000,
  "fill_price": 1.0821
}
```

**Response 200:**
```json
{
  "order_id": "ORD-A1B2C3D4",
  "status": "PARTIALLY_FILLED",
  "filled_qty": 6000000,
  "avg_fill_price": 1.0821
}
```

## GET /orders/{id}/stp
Run STP post-trade processing.

**Response 200:**
```json
{
  "success": true,
  "confirmation": {
    "confirmation_id": "CONF-ORD-A1B2C3D4",
    "notional": 10822000.0,
    "status": "CONFIRMED"
  },
  "settlement": {
    "settlement_date": "2026-05-10",
    "settlement_type": "T+2",
    "status": "PENDING"
  },
  "regulatory": {
    "regulation": "MiFID II",
    "status": "PENDING_SUBMISSION"
  }
}
```

## Error Responses

| Code | Scenario |
|---|---|
| 400 | Invalid state transition |
| 404 | Order not found |
| 422 | Invalid request payload |