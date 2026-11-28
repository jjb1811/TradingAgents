---
name: live-trade-execution
description: Propose and (optionally) place trades on XAUUSD and forex via an AI execution agent and MetaTrader 5 bridge. Use when the user wants a concrete trade plan, entry/stop/target levels, paper trading, or live order placement.
metadata:
  group: Trading
---

# Live Trade Execution

Use this skill whenever the user wants more than research — they want a specific trade idea or an actual order.

## Workflow

1. Gather or request recent price action, volatility, and key levels for the symbol (especially XAUUSD).
2. Brief the **execution** agent with the research summary and the user's risk preference.
3. Present a clear trade plan that always includes:
   - Mode: `paper` (default) or `live`
   - Symbol, direction, entry, stop-loss, take-profit
   - Risk per trade (as % of account)
   - Short rationale
4. Only attempt to place an order after the user confirms (or has already said "place the order").
5. When placing, call the local MT5 bridge:

```
POST http://127.0.0.1:8765/order
Content-Type: application/json

{
  "symbol": "XAUUSD",
  "side": "buy" | "sell",
  "type": "market" | "limit",
  "volume": 0.01,
  "price": null,
  "sl": 2650.50,
  "tp": 2680.00,
  "comment": "TradingAgents",
  "magic": 20261128
}
```

The bridge returns a JSON result with `ticket`, `status`, or an error message. Always show that result to the user.

## Safety rules (do not override)

- Paper mode is the default. Never switch to live unless the user explicitly requests it **and** the bridge is running in live mode.
- Maximum risk per trade should stay at or below the configured limit (default 1%).
- If the bridge is unreachable or returns an error, report it clearly and do not retry automatically.
- Prefer fewer, higher-quality trades over frequent small ones.

## Example user requests this skill handles

- "Give me a trade idea on gold with clear SL and TP"
- "Paper trade a long on XAUUSD based on the current analysis"
- "Place a live 0.01 lot buy on EURUSD if the setup is still valid"
