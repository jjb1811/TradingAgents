#!/usr/bin/env python3
"""
Review and accept / reject proposed strategy improvements.
Only accepted lessons are written into memory so the execution agent can see them.
"""

from __future__ import annotations

import argparse
from pathlib import Path

from journal import get_reflection, list_pending_reflections, set_reflection_status

DIR = Path(__file__).resolve().parent
MEMORY_DIR = DIR / "memory"
MEMORY_FILE = MEMORY_DIR / "accepted_lessons.md"


def ensure_memory() -> None:
    MEMORY_DIR.mkdir(exist_ok=True)
    if not MEMORY_FILE.exists():
        MEMORY_FILE.write_text(
            "# Accepted lessons from closed trades\n\n"
            "Only improvements you explicitly accepted appear here.\n"
            "The execution agent should read this file before proposing new trades.\n\n",
            encoding="utf-8",
        )


def append_lesson(reflection_id: int, proposal: str, symbol: str = "") -> None:
    ensure_memory()
    with open(MEMORY_FILE, "a", encoding="utf-8") as f:
        f.write(f"## Reflection #{reflection_id} ({symbol})\n\n")
        f.write(proposal.strip() + "\n\n")
        f.write(f"_Accepted by user_\n\n---\n\n")


def cmd_list() -> None:
    pending = list_pending_reflections()
    if not pending:
        print("No pending proposals.")
        return
    print(f"{len(pending)} pending proposal(s):\n")
    for r in pending:
        profit = r.get("profit")
        profit_str = f"{profit:.2f}" if profit is not None else "unknown"
        print(f"  #{r['id']}  {r.get('symbol')} {r.get('side')}  profit={profit_str}")
        print(f"       {r.get('proposal', '')[:120]}...")
        print(f"       Report: {r.get('report_path')}")
        print()


def cmd_show(reflection_id: int) -> None:
    r = get_reflection(reflection_id)
    if not r:
        print(f"Reflection #{reflection_id} not found.")
        return
    print(f"Status : {r['status']}")
    print(f"Proposal:\n{r.get('proposal')}\n")
    path = r.get("report_path")
    if path and Path(path).exists():
        print("--- Full report ---")
        print(Path(path).read_text(encoding="utf-8"))


def cmd_accept(reflection_id: int) -> None:
    r = get_reflection(reflection_id)
    if not r:
        print(f"Reflection #{reflection_id} not found.")
        return
    if r["status"] != "pending":
        print(f"Already decided: {r['status']}")
        return
    set_reflection_status(reflection_id, "accepted")
    # We need symbol for the memory entry – fetch via list or store it
    pending = {x["id"]: x for x in list_pending_reflections()}
    # After status change it is no longer pending, so use the proposal we already have
    append_lesson(reflection_id, r.get("proposal", ""), symbol="")
    print(f"Accepted #{reflection_id}. Lesson written to {MEMORY_FILE}")
    print("The execution agent can now see this lesson on future runs.")


def cmd_reject(reflection_id: int) -> None:
    r = get_reflection(reflection_id)
    if not r:
        print(f"Reflection #{reflection_id} not found.")
        return
    if r["status"] != "pending":
        print(f"Already decided: {r['status']}")
        return
    set_reflection_status(reflection_id, "rejected")
    print(f"Rejected #{reflection_id}. No change to agent memory.")


def main() -> None:
    parser = argparse.ArgumentParser(description="Accept or reject strategy improvement proposals")
    sub = parser.add_subparsers(dest="cmd", required=True)

    sub.add_parser("list", help="Show pending proposals")
    p_show = sub.add_parser("show", help="Show full report for one proposal")
    p_show.add_argument("id", type=int)
    p_accept = sub.add_parser("accept", help="Accept a proposal and add it to agent memory")
    p_accept.add_argument("id", type=int)
    p_reject = sub.add_parser("reject", help="Reject a proposal")
    p_reject.add_argument("id", type=int)

    args = parser.parse_args()

    if args.cmd == "list":
        cmd_list()
    elif args.cmd == "show":
        cmd_show(args.id)
    elif args.cmd == "accept":
        cmd_accept(args.id)
    elif args.cmd == "reject":
        cmd_reject(args.id)


if __name__ == "__main__":
    main()
