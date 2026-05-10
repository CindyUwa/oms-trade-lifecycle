# OMS — Order Management System

A production pattern Order Management System simulating
the complete trade lifecycle for FX and ETD instruments.

## What it does
- Creates and manages orders through their complete lifecycle
- Enforces valid state transitions via state machine
- Handles partial fills with average price calculation
- Processes cancellations and rejections with proper validation
- Runs STP (Straight Through Processing) post-trade automation
- Generates settlement instructions and regulatory reporting flags

## Trade Lifecycle
```
NEW → ACKNOWLEDGED → PARTIALLY_FILLED → FILLED → STP
                   ↘ CANCELLED
                   ↘ REJECTED
```

## Architecture
```
models.py  →  Order data model + status definitions
state.py   →  State machine — valid transition enforcement
stp.py     →  Post-trade STP processing pipeline
main.py    →  FastAPI REST endpoints
```

## Run
```bash
pip install fastapi uvicorn pydantic
uvicorn main:app --reload
```
Docs → http://localhost:8000/docs

## Test Scenario
1. POST /orders — create EUR/USD buy order
2. POST /orders/{id}/fill — partial fill 60%
3. POST /orders/{id}/fill — fill remaining 40%
4. GET /orders/{id}/stp — run post-trade processing
5. Try POST /orders/{id}/cancel — should fail (already filled)

## Context
Built to understand OMS/EMS workflows, STP flows,
and post-trade processing in FX and ETD environments —
the exact systems supported by trading floor application
support engineers.