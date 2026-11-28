#!/usr/bin/env python3
"""
Simple trade journal for the live-trading extension.
Stores every order the AI places so outcomes can be tracked later.
"""

from __future__ import annotations

import json
import sqlite3
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Optional

DIR = Path(__file__).resolve().parent
DB_PATH = DIR / "trades.db"


def _connect() -> sqlite3.Connection:
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn


def init_db() -> None:
    with _connect() as conn:
        conn.execute(
            """
            CREATE TABLE IF NOT EXISTS trades (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                ticket TEXT,
                symbol TEXT NOT NULL,
                side TEXT NOT NULL,
                volume REAL,
                entry_price REAL,
                sl REAL,
                tp REAL,
                mode TEXT NOT NULL,
                status TEXT NOT NULL DEFAULT 'open',
                open_time TEXT NOT NULL,
                close_time TEXT,
                close_price REAL,
                profit REAL,
                reason TEXT,
                raw_request TEXT,
                raw_result TEXT
            )
            """
        )
        conn.execute(
            """
            CREATE TABLE IF NOT EXISTS reflections (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                trade_id INTEGER NOT NULL,
                report_path TEXT,
                proposal TEXT,
                status TEXT NOT NULL DEFAULT 'pending',
                created_at TEXT NOT NULL,
                decided_at TEXT,
                FOREIGN KEY (trade_id) REFERENCES trades(id)
            )
            """
        )
        conn.commit()


def log_order(
    *,
    ticket: str | int | None,
    symbol: str,
    side: str,
    volume: float,
    entry_price: float | None,
    sl: float | None,
    tp: float | None,
    mode: str,
    reason: str = "",
    raw_request: dict | None = None,
    raw_result: dict | None = None,
) -> int:
    init_db()
    now = datetime.now(timezone.utc).isoformat()
    with _connect() as conn:
        cur = conn.execute(
            """
            INSERT INTO trades (
                ticket, symbol, side, volume, entry_price, sl, tp, mode,
                status, open_time, reason, raw_request, raw_result
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, 'open', ?, ?, ?, ?)
            """,
            (
                str(ticket) if ticket is not None else None,
                symbol.upper(),
                side.lower(),
                volume,
                entry_price,
                sl,
                tp,
                mode,
                now,
                reason,
                json.dumps(raw_request or {}),
                json.dumps(raw_result or {}),
            ),
        )
        conn.commit()
        return int(cur.lastrowid)


def mark_closed(
    trade_id: int,
    *,
    close_price: float | None,
    profit: float | None,
    close_time: str | None = None,
) -> None:
    init_db()
    close_time = close_time or datetime.now(timezone.utc).isoformat()
    with _connect() as conn:
        conn.execute(
            """
            UPDATE trades
            SET status = 'closed', close_price = ?, profit = ?, close_time = ?
            WHERE id = ?
            """,
            (close_price, profit, close_time, trade_id),
        )
        conn.commit()


def get_open_trades() -> list[dict[str, Any]]:
    init_db()
    with _connect() as conn:
        rows = conn.execute("SELECT * FROM trades WHERE status = 'open'").fetchall()
        return [dict(r) for r in rows]


def get_closed_without_reflection() -> list[dict[str, Any]]:
    init_db()
    with _connect() as conn:
        rows = conn.execute(
            """
            SELECT t.* FROM trades t
            LEFT JOIN reflections r ON r.trade_id = t.id
            WHERE t.status = 'closed' AND r.id IS NULL
            ORDER BY t.close_time
            """
        ).fetchall()
        return [dict(r) for r in rows]


def add_reflection(trade_id: int, report_path: str, proposal: str) -> int:
    init_db()
    now = datetime.now(timezone.utc).isoformat()
    with _connect() as conn:
        cur = conn.execute(
            """
            INSERT INTO reflections (trade_id, report_path, proposal, status, created_at)
            VALUES (?, ?, ?, 'pending', ?)
            """,
            (trade_id, report_path, proposal, now),
        )
        conn.commit()
        return int(cur.lastrowid)


def list_pending_reflections() -> list[dict[str, Any]]:
    init_db()
    with _connect() as conn:
        rows = conn.execute(
            """
            SELECT r.*, t.symbol, t.side, t.profit, t.close_time
            FROM reflections r
            JOIN trades t ON t.id = r.trade_id
            WHERE r.status = 'pending'
            ORDER BY r.created_at
            """
        ).fetchall()
        return [dict(r) for r in rows]


def set_reflection_status(reflection_id: int, status: str) -> None:
    assert status in ("accepted", "rejected")
    init_db()
    now = datetime.now(timezone.utc).isoformat()
    with _connect() as conn:
        conn.execute(
            "UPDATE reflections SET status = ?, decided_at = ? WHERE id = ?",
            (status, now, reflection_id),
        )
        conn.commit()


def get_reflection(reflection_id: int) -> Optional[dict[str, Any]]:
    init_db()
    with _connect() as conn:
        row = conn.execute("SELECT * FROM reflections WHERE id = ?", (reflection_id,)).fetchone()
        return dict(row) if row else None
