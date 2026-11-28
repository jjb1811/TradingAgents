# MT5 Bridge

Small local HTTP service that lets the TradingAgents execution agent place orders through MetaTrader 5.

## Requirements

- Windows machine with MetaTrader 5 installed and logged in (demo or live account)
- Python 3.10+
- `pip install MetaTrader5 fastapi uvicorn pydantic`

## Setup

1. Copy `config.example.json` to `config.json` and edit it.
2. Make sure MT5 is running and the account is connected.
3. Start the bridge:

```bash
cd extensions/live-trading/mt5-bridge
python bridge.py
```

It listens on `http://127.0.0.1:8765` by default.

## Modes

| Mode   | Behaviour                                      |
|--------|------------------------------------------------|
| paper  | Orders are logged and returned as simulated. No real MT5 order is sent. |
| live   | Real orders are sent to the connected MT5 account. |

**Always start in paper mode.**

## Endpoints

- `GET /health` – bridge status and current mode
- `POST /order` – place an order (see skill documentation for the payload)
- `GET /positions` – open positions
- `POST /close` – close a position by ticket

## Safety

The bridge refuses live orders if `mode` is not set to `"live"`.
It also enforces the risk limits defined in `config.json`.
