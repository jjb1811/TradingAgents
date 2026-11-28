# Learning Loop (Trade Journal + Reflection + Human Approval)

This module closes the loop so the AI can learn from real results, while **you stay in control** of any strategy changes.

## Flow

```
1. AI proposes & places trade (via execution agent + MT5 bridge)
2. Trade is logged in the journal
3. Background checker detects when the trade closes
4. System generates a structured report + proposed improvement
5. You read the report and ACCEPT or REJECT the improvement
6. Only accepted improvements are added to agent memory and influence future decisions
```

Nothing is applied automatically. You always see the proposal first.

## Files

| File | Purpose |
|------|--------|
| `journal.py` | Records every order the AI places |
| `outcome_checker.py` | Polls the bridge / MT5 for closed trades and updates the journal |
| `reflect.py` | Generates the post-trade report + proposed improvement |
| `approvals.py` | Lists pending proposals and lets you accept / reject them |
| `memory/` | Stores only the improvements you have accepted |
| `reports/` | Human-readable reports for each closed trade |

## Typical daily use

```bash
# 1. Make sure the MT5 bridge is running
python extensions/live-trading/mt5-bridge/bridge.py

# 2. (Optional) run the outcome checker periodically or as a small service
python extensions/live-trading/learning/outcome_checker.py --once

# 3. After trades have closed, generate reflections
python extensions/live-trading/learning/reflect.py

# 4. Review and approve / reject
python extensions/live-trading/learning/approvals.py list
python extensions/live-trading/learning/approvals.py accept <id>
python extensions/live-trading/learning/approvals.py reject <id>
```

Accepted lessons are written into `memory/accepted_lessons.md` so the execution agent can see them on future runs.
