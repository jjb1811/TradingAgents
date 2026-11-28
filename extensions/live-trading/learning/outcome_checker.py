#!/usr/bin/env python3
"""
Checks the MT5 bridge for open positions and marks journal trades as closed
when they no longer appear (or when history is available).

Run periodically:
  python outcome_checker.py --once
  python outcome_checker.py --loop --interval 60
"""

from __future__ import annotations

import argparse
import json
import time
from typing import Any

import urllib.request

from journal import get_open_trades, mark_closed

BRIDGE = "http://127.0.0.1:8765"


def fetch_json(path: str) -> dict[str, Any]:
    url = f"{BRIDGE}{path}"
    with urllib.request.urlopen(url, timeout=10) as resp:
        return json.loads(resp.read().decode())


def check_once() -> int:
    """Return number of trades marked closed."""
    try:
        data = fetch_json("/positions")
    except Exception as e:
        print(f"Bridge unreachable: {e}")
        return 0

    open_in_mt5 = {str(p.get("ticket")) for p in data.get("positions", [])}
    closed_count = 0

    for trade in get_open_trades():
        ticket = str(trade.get("ticket") or "")
        if not ticket:
            continue
        # In paper mode the bridge never has real positions; we leave them
        # open until you manually close or a future history endpoint exists.
        if data.get("mode") == "paper":
            continue
        if ticket not in open_in_mt5:
            # Simple close detection: position disappeared.
            # Profit is unknown without history; leave null for now.
            mark_closed(trade["id"], close_price=None, profit=None)
            print(f"Marked trade {trade['id']} (ticket {ticket}) as closed")
            closed_count += 1

    return closed_count


def main() -> None:
    parser = argparse.ArgumentParser(description="Check for closed trades")
    parser.add_argument("--once", action="store_true", help="Run one check and exit")
    parser.add_argument("--loop", action="store_true", help="Run continuously")
    parser.add_argument("--interval", type=int, default=60, help="Seconds between checks")
    args = parser.parse_args()

    if args.once or not args.loop:
        n = check_once()
        print(f"Done. Closed: {n}")
        return

    print(f"Looping every {args.interval}s …")
    while True:
        check_once()
        time.sleep(args.interval)


if __name__ == "__main__":
    main()
