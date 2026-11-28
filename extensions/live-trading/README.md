# Live Trading Extension for TradingAgents

This extension adds the ability for the AI agents to **propose and place trades** (paper by default, live when you explicitly enable it).

It is designed for **XAUUSD and forex** and works with local Ollama models.

## Important safety notes

- **Paper trading is the default.** Live trading is disabled until you turn it on.
- The agents can only place trades when you load the `live-trade-execution` skill or ask the `execution` agent.
- Always start with paper mode and small size.
- Past performance of any AI decision does not guarantee future results. You are solely responsible for any capital at risk.

## What was added

| Path | Purpose |
|------|--------|
| `agents/execution.md` | Specialist agent that turns research into concrete trade orders |
| `skills/live-trade-execution/SKILL.md` | Skill the main agent can load when you want trade proposals or execution |
| `mt5-bridge/` | Small Python service that talks to MetaTrader 5 |
| `config.example.json` | Example settings (paper vs live, risk limits, symbols) |

## Quick start (paper mode)

1. Copy the agent and skill into your local TradingAgents config folder (or keep them in this repo and point the tool at them):

```bash
mkdir -p ~/.tauric/tradingagents/agents
mkdir -p ~/.tauric/tradingagents/skills/live-trade-execution
cp extensions/live-trading/agents/execution.md ~/.tauric/tradingagents/agents/
cp -r extensions/live-trading/skills/live-trade-execution/* ~/.tauric/tradingagents/skills/live-trade-execution/
```

2. Start the MT5 bridge in paper mode (see `mt5-bridge/README.md`).

3. In a TradingAgents session ask something like:

> "Using the live-trade-execution skill, analyse XAUUSD and propose a trade with clear entry, stop and take-profit. Paper trade only."

## Enabling live trading

Only after you are comfortable with paper results:

1. Edit the bridge config and set `"mode": "live"`.
2. Confirm your MT5 account is the one you intend to use.
3. Set strict risk limits (max risk per trade, daily loss limit, max open positions).
4. Restart the bridge.

The agents will still require an explicit request that mentions live trading; they will not place live orders on their own initiative.

## Architecture

```
TradingAgents (main agent + specialists)
        │
        ▼
execution agent / live-trade-execution skill
        │
        ▼  HTTP
MT5 Bridge (Python)  ──►  MetaTrader 5 terminal
```

This keeps the heavy research framework untouched while giving you a clean path to real order placement.
