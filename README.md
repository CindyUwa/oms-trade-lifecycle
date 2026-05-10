# OMS Trade Lifecycle System

Production-pattern Order Management System simulating
the complete trade lifecycle for FX and ETD instruments.

State machine enforces valid transitions at every step.
STP processing automates post-trade workflows.

![Swagger UI](![img.png](img.png))

## Business Context

Every trade on a trading floor goes through a lifecycle:
created, acknowledged, filled (partially or fully),
and either completed or cancelled.

An OMS manages this lifecycle with strict rules —
you cannot fill a cancelled order, you cannot cancel
a filled order. These rules prevent costly errors
in production trading environments.

This system simulates that lifecycle with a state machine,
covering FX and ETD instruments, partial fills with
average price calculation, and STP post-trade processing.

## Architecture

```
Client (Trader / FIX Engine)
        ↓
  [OMS API - main.py]
  ├── Order Creation + Validation (models.py)
  ├── State Machine — transition rules (state.py)
  ├── Fill Processing + Avg Price Calculation (state.py)
  ├── Cancellation + Rejection Handling (state.py)
  └── STP Post-Trade Processing (stp.py)
        ↓
  Settlement / Regulatory Reporting
```

## Trade Lifecycle

```
NEW → ACKNOWLEDGED → PARTIALLY_FILLED → FILLED → STP
                   ↘ PENDING_CANCEL → CANCELLED
                   ↘ REJECTED
```

## Features

- Complete order lifecycle state machine
- Partial fill support with weighted average price
- STP processing: confirmation, settlement, regulatory reporting
- Invalid transition prevention (e.g. cancel a filled order)
- MiFID II regulatory reporting flag
- T+1 (ETD) and T+2 (FX) settlement date calculation
- ELK-ready structured logging

## Tech Stack

```
Python 3.11
FastAPI
Pydantic v2
Uvicorn
```

## Run

```bash
pip install fastapi uvicorn pydantic
uvicorn main:app --reload
```

Docs → http://localhost:8000/docs

## Test Scenario

```bash
# 1. Create EUR/USD buy order
POST /orders
{"symbol": "EUR/USD", "side": "BUY", 
 "quantity": 10000000, "price": 1.0823, "asset_class": "FX"}

# 2. Partial fill — 6M
POST /orders/{id}/fill
{"order_id": "{id}", "fill_qty": 6000000, "fill_price": 1.0821}

# 3. Complete fill — remaining 4M
POST /orders/{id}/fill
{"order_id": "{id}", "fill_qty": 4000000, "fill_price": 1.0822}

# 4. Run STP
GET /orders/{id}/stp

# 5. Try to cancel — should fail (already FILLED)
POST /orders/{id}/cancel
```

## Design Decisions

**Why a state machine?**
Prevents invalid transitions that could cause
financial losses or regulatory issues in production.
Industry standard in OMS/EMS systems.

**Why average fill price?**
Orders are often filled in multiple tranches at
different prices. Average fill price is required
for accurate P&L calculation.

**Why STP automation?**
Manual post-trade processing is slow and error-prone.
STP reduces settlement risk and ensures regulatory
compliance (MiFID II T+1 reporting).

## Screenshots

![Swagger UI](![img.png](img.png))
![Order creation](![img_3.png](img_3.png))
![Partial fill](![img_4.png](img_4.png))
![Partial fill response](![img_5.png](img_5.png))
![Fill response](![img_6.png](img_6.png))
![STP processing](![img_7.png](img_7.png))
![Cancel rejected](![img_8.png](img_8.png))

## Possible Improvements

- Persist orders to PostgreSQL
- Add FIX protocol integration for order receipt
- Implement risk checks pre-order (credit limits)
- Add WebSocket for real-time order status updates
- Connect to actual settlement system (DTCC, CLS)