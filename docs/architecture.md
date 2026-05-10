# Architecture — OMS Trade Lifecycle System

## Components

### models.py
Order data model with complete status enum.
FillRequest, CancelRequest, NewOrderRequest for API input.
Pydantic validation on all fields.

### state.py
State machine implementation.
VALID_TRANSITIONS dict defines allowed moves.
Functions: acknowledge_order, fill_order, cancel_order, reject_order.
Each raises ValueError on invalid transition.

### stp.py
Post-trade automation pipeline.
Runs only on FILLED orders.
Generates: trade confirmation, settlement instructions,
position update flag, MiFID II regulatory report.

### main.py
FastAPI app with 8 endpoints.
In-memory order store (dict).
Routes calls to state.py and stp.py.

## State Transition Rules

| From | To | Trigger |
|---|---|---|
| NEW | ACKNOWLEDGED | Order received by broker |
| ACKNOWLEDGED | PARTIALLY_FILLED | Partial execution |
| ACKNOWLEDGED | FILLED | Full execution |
| ACKNOWLEDGED | CANCELLED | Client request |
| PARTIALLY_FILLED | FILLED | Remaining qty executed |
| PARTIALLY_FILLED | CANCELLED | Client cancels remainder |
| ANY | REJECTED | Risk/credit limit breach |
| FILLED | — | Terminal — no transitions |
| CANCELLED | — | Terminal — no transitions |

## STP Pipeline

```
FILLED order
    ↓
1. Trade Confirmation (CONF-{order_id})
2. Settlement Instructions (T+1 ETD / T+2 FX)
3. Position Update Flag (MARK_TO_MARKET_REQUIRED)
4. MiFID II Regulatory Report (PENDING_SUBMISSION)
```