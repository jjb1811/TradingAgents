# Learning Loop (Trade Journal + Reflection + Human Approval)

This module closes the loop so the AI can learn from real results, while **you stay in control** of any strategy changes.

## Flow

```
1. AI proposes & places trade (via execution agent + MT5 bridge)
2. Trade is logged in the journal (SQLite)
3. Background checker detects when the trade closes
4. System generates a structured report + proposed improvement
5. You read the report and ACCEPT or REJECT the improvement
6. Only accepted improvements are written to memory and influence future decisions
```

Nothing is applied automatically. You always see the proposal first.

## Files

| File | Purpose |
|------|--------|
| `journal.py` | Records every order the AI places (SQLite) |
| `outcome_checker.py` | Polls the bridge for closed trades and updates the journal |
| `reflect.py` | Generates the post-trade report + proposed improvement |
| `approvals.py` | Lists pending proposals and lets you accept / reject them |
| `memory/accepted_lessons.md` | Only the improvements **you** accepted (read by the execution agent) |
| `reports/` | Human-readable Markdown reports for each closed trade |
| `trades.db` | Created automatically – stores trades and reflections |

## Typical daily use

```bash
# 1. Make sure the MT5 bridge is running
cd extensions/live-trading/mt5-bridge
python bridge.py

# 2. Run the outcome checker periodically (or leave it looping)
cd ../learning
python outcome_checker.py --once
# or: python outcome_checker.py --loop --interval 120

# 3. After trades have closed, generate reflections
python reflect.py

# 4. Review and decide
python approvals.py list
python approvals.py show <id>          # read the full report
python approvals.py accept <id>        # keep the lesson
python approvals.py reject <id>        # discard it
```

Accepted lessons are appended to `memory/accepted_lessons.md`.  
The execution agent is instructed to read this file before proposing new trades.

## Important for your laptop + phone setup

- The MetaTrader5 Python package only works with the **desktop** MT5 terminal, not the phone app.
- Keep a desktop MT5 terminal logged into the same account (it can run minimized on the laptop).
- You can still view and manage the account from your phone; the desktop terminal is only required for the bridge to place and monitor orders.

## Paper mode note

In pure paper mode the bridge does not have real positions, so the outcome checker cannot auto-detect closes. You can either:
- Manually mark trades closed later, or
- Switch the bridge to live (on a demo account first) when you want automatic outcome tracking.
