#!/usr/bin/env python3
"""
MT5 Bridge for TradingAgents
Paper mode by default. Set mode to "live" only when you are ready.
"""

from __future__ import annotations

import json
import logging
from pathlib import Path
from typing import Any, Literal, Optional

from fastapi import FastAPI, HTTPException
from pydantic import BaseModel, Field
import uvicorn

try:
    import MetaTrader5 as mt5
except ImportError:
    mt5 = None  # type: ignore

logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s")
log = logging.getLogger("mt5-bridge")

CONFIG_PATH = Path(__file__).with_name("config.json")
if not CONFIG_PATH.exists():
    CONFIG_PATH = Path(__file__).with_name("config.example.json")

with open(CONFIG_PATH, encoding="utf-8") as f:
    CFG = json.load(f)

MODE: Literal["paper", "live"] = CFG.get("mode", "paper")
ALLOWED = set(CFG.get("allowed_symbols", ["XAUUSD", "EURUSD"]))
MAX_RISK = float(CFG.get("max_risk_percent", 1.0))
MAX_POS = int(CFG.get("max_open_positions", 3))
MAGIC = int(CFG.get("magic", 20261128))
DEFAULT_VOLUME = float(CFG.get("default_volume", 0.01))
COMMENT_PREFIX = str(CFG.get("comment_prefix", "TA-"))

app = FastAPI(title="TradingAgents MT5 Bridge", version="0.1.0")


class OrderRequest(BaseModel):
    symbol: str
    side: Literal["buy", "sell"]
    type: Literal["market", "limit"] = "market"
    volume: float = Field(default=DEFAULT_VOLUME, gt=0)
    price: Optional[float] = None
    sl: Optional[float] = None
    tp: Optional[float] = None
    comment: str = "TradingAgents"
    magic: int = MAGIC


class CloseRequest(BaseModel):
    ticket: int


def _ensure_mt5() -> None:
    if mt5 is None:
        raise HTTPException(503, "MetaTrader5 package not installed")
    if not mt5.initialize():
        raise HTTPException(503, f"MT5 initialize failed: {mt5.last_error()}")


@app.on_event("startup")
def startup() -> None:
    log.info("Bridge starting in %s mode", MODE.upper())
    if MODE == "live":
        _ensure_mt5()
        log.warning("LIVE MODE – real orders will be sent to the connected MT5 account")
    else:
        log.info("Paper mode – no real orders will be sent")


@app.get("/health")
def health() -> dict[str, Any]:
    connected = False
    account = None
    if MODE == "live" and mt5 is not None:
        try:
            _ensure_mt5()
            info = mt5.account_info()
            if info:
                connected = True
                account = {
                    "login": info.login,
                    "server": info.server,
                    "balance": info.balance,
                    "equity": info.equity,
                }
        except Exception as e:
            log.exception("Health check failed: %s", e)
    return {
        "status": "ok",
        "mode": MODE,
        "mt5_connected": connected,
        "account": account,
        "allowed_symbols": sorted(ALLOWED),
    }


@app.post("/order")
def place_order(req: OrderRequest) -> dict[str, Any]:
    symbol = req.symbol.upper().replace("/", "")
    if symbol not in ALLOWED and not any(symbol.startswith(s) for s in ALLOWED):
        raise HTTPException(400, f"Symbol {symbol} not in allowed list: {sorted(ALLOWED)}")

    if MODE == "paper":
        fake_ticket = abs(hash(f"{symbol}{req.side}{req.volume}")) % 10_000_000
        log.info("[PAPER] %s %s %.2f lots @ %s SL=%s TP=%s", req.side, symbol, req.volume, req.price, req.sl, req.tp)
        return {
            "status": "paper_filled",
            "ticket": fake_ticket,
            "mode": "paper",
            "symbol": symbol,
            "side": req.side,
            "volume": req.volume,
            "price": req.price,
            "sl": req.sl,
            "tp": req.tp,
            "message": "Simulated fill – no real order was sent",
        }

    # Live path
    _ensure_mt5()
    assert mt5 is not None

    # Basic open-position check
    positions = mt5.positions_get()
    if positions and len(positions) >= MAX_POS:
        raise HTTPException(400, f"Max open positions ({MAX_POS}) reached")

    order_type = mt5.ORDER_TYPE_BUY if req.side == "buy" else mt5.ORDER_TYPE_SELL
    if req.type == "limit":
        order_type = mt5.ORDER_TYPE_BUY_LIMIT if req.side == "buy" else mt5.ORDER_TYPE_SELL_LIMIT

    request = {
        "action": mt5.TRADE_ACTION_DEAL if req.type == "market" else mt5.TRADE_ACTION_PENDING,
        "symbol": symbol,
        "volume": req.volume,
        "type": order_type,
        "price": req.price or 0.0,
        "sl": req.sl or 0.0,
        "tp": req.tp or 0.0,
        "deviation": 20,
        "magic": req.magic,
        "comment": f"{COMMENT_PREFIX}{req.comment}"[:31],
        "type_time": mt5.ORDER_TIME_GTC,
        "type_filling": mt5.ORDER_FILLING_IOC,
    }

    if req.type == "market":
        tick = mt5.symbol_info_tick(symbol)
        if tick is None:
            raise HTTPException(400, f"No tick data for {symbol}")
        request["price"] = tick.ask if req.side == "buy" else tick.bid

    result = mt5.order_send(request)
    if result is None:
        raise HTTPException(500, f"order_send failed: {mt5.last_error()}")

    if result.retcode != mt5.TRADE_RETCODE_DONE:
        return {
            "status": "rejected",
            "retcode": result.retcode,
            "comment": result.comment,
            "message": f"Broker rejected the order: {result.comment}",
        }

    log.info("[LIVE] ticket=%s %s %s %.2f", result.order, req.side, symbol, req.volume)
    return {
        "status": "filled",
        "ticket": result.order,
        "mode": "live",
        "symbol": symbol,
        "side": req.side,
        "volume": req.volume,
        "price": result.price,
        "sl": req.sl,
        "tp": req.tp,
    }


@app.get("/positions")
def positions() -> dict[str, Any]:
    if MODE == "paper":
        return {"mode": "paper", "positions": []}
    _ensure_mt5()
    assert mt5 is not None
    pos = mt5.positions_get()
    if pos is None:
        return {"positions": []}
    return {
        "mode": "live",
        "positions": [
            {
                "ticket": p.ticket,
                "symbol": p.symbol,
                "type": "buy" if p.type == 0 else "sell",
                "volume": p.volume,
                "price_open": p.price_open,
                "sl": p.sl,
                "tp": p.tp,
                "profit": p.profit,
            }
            for p in pos
        ],
    }


@app.post("/close")
def close_position(req: CloseRequest) -> dict[str, Any]:
    if MODE == "paper":
        return {"status": "paper_closed", "ticket": req.ticket, "message": "Simulated close"}
    _ensure_mt5()
    assert mt5 is not None
    position = mt5.positions_get(ticket=req.ticket)
    if not position:
        raise HTTPException(404, f"Position {req.ticket} not found")
    p = position[0]
    tick = mt5.symbol_info_tick(p.symbol)
    if tick is None:
        raise HTTPException(400, "No tick data")
    close_type = mt5.ORDER_TYPE_SELL if p.type == 0 else mt5.ORDER_TYPE_BUY
    price = tick.bid if p.type == 0 else tick.ask
    request = {
        "action": mt5.TRADE_ACTION_DEAL,
        "symbol": p.symbol,
        "volume": p.volume,
        "type": close_type,
        "position": p.ticket,
        "price": price,
        "deviation": 20,
        "magic": MAGIC,
        "comment": f"{COMMENT_PREFIX}close",
        "type_time": mt5.ORDER_TIME_GTC,
        "type_filling": mt5.ORDER_FILLING_IOC,
    }
    result = mt5.order_send(request)
    if result is None or result.retcode != mt5.TRADE_RETCODE_DONE:
        raise HTTPException(500, f"Close failed: {getattr(result, 'comment', mt5.last_error())}")
    return {"status": "closed", "ticket": req.ticket, "price": result.price}


if __name__ == "__main__":
    host = CFG.get("host", "127.0.0.1")
    port = int(CFG.get("port", 8765))
    uvicorn.run(app, host=host, port=port, log_level="info")
