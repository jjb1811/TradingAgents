#!/usr/bin/env python3
"""
Generates a structured report + proposed improvement for every closed trade
that does not yet have a reflection. You review these later with approvals.py.
"""

from __future__ import annotations

from datetime import datetime, timezone
from pathlib import Path

from journal import add_reflection, get_closed_without_reflection

DIR = Path(__file__).resolve().parent
REPORTS = DIR / "reports"
REPORTS.mkdir(exist_ok=True)


def build_report(trade: dict) -> tuple[str, str]:
    """Return (markdown_report, short_proposal)."""
    profit = trade.get("profit")
    outcome = "unknown"
    if profit is not None:
        outcome = "win" if profit > 0 else "loss" if profit < 0 else "breakeven"

    report = f"""# Trade Reflection — #{trade['id']}

**Generated:** {datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M UTC")}

## Trade summary

| Field | Value |
|-------|-------|
| Symbol | {trade.get('symbol')} |
| Side | {trade.get('side')} |
| Volume | {trade.get('volume')} |
| Entry | {trade.get('entry_price')} |
| SL | {trade.get('sl')} |
| TP | {trade.get('tp')} |
| Mode | {trade.get('mode')} |
| Opened | {trade.get('open_time')} |
| Closed | {trade.get('close_time')} |
| Close price | {trade.get('close_price')} |
| Profit | {profit} |
| Outcome | **{outcome}** |

## Original reason (from the agent)

{trade.get('reason') or '_No reason recorded_'}

## Automatic analysis (template)

This is a rule-based first draft. You (or a later LLM call) can improve it.

- If the trade was a **loss**: the stop was hit or the idea was invalidated. Possible causes include entry timing, stop placement, or a change in market regime.
- If the trade was a **win**: the thesis held. Note what confirmed the move.
- If profit is unknown: the outcome checker could not retrieve P&L (common in paper mode or when history is not yet wired). Fill it in manually if needed.

## Proposed improvement

"""

    if outcome == "loss":
        proposal = (
            f"After a loss on {trade.get('symbol')} {trade.get('side')}: "
            "tighten the entry filter or require an additional confirmation "
            "(e.g. higher-timeframe trend alignment or reduced volatility) before "
            "taking similar setups. Review whether the stop was too tight for "
            "the instrument's typical noise."
        )
    elif outcome == "win":
        proposal = (
            f"Winning trade on {trade.get('symbol')} {trade.get('side')}: "
            "consider keeping the same entry criteria and risk parameters for "
            "similar conditions. Optionally test a slightly larger size only "
            "after several consecutive wins of this type."
        )
    else:
        proposal = (
            f"Outcome unknown for {trade.get('symbol')} {trade.get('side')}. "
            "Manually review the trade in MT5, fill in the profit, and decide "
            "whether any rule change is warranted."
        )

    report += proposal + "\n\n---\n*This proposal is pending your decision. Use `approvals.py` to accept or reject it.*\n"
    return report, proposal


def main() -> None:
    trades = get_closed_without_reflection()
    if not trades:
        print("No closed trades waiting for reflection.")
        return

    for trade in trades:
        report_md, proposal = build_report(trade)
        path = REPORTS / f"trade_{trade['id']}_{trade.get('symbol', 'unk')}.md"
        path.write_text(report_md, encoding="utf-8")
        rid = add_reflection(trade["id"], str(path), proposal)
        print(f"Created reflection #{rid} → {path}")

    print(f"\nDone. {len(trades)} report(s) written to {REPORTS}")
    print("Review them with:  python approvals.py list")


if __name__ == "__main__":
    main()
