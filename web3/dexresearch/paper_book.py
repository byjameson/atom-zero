"""Persistent paper book for forward-only trailing-stop research.

No wallet, signing or live order code. State is JSON; each update processes only
candles newer than the pool's last timestamp.
"""
from __future__ import annotations

import json
from dataclasses import dataclass, field
from pathlib import Path

from .ohlcv import Candle
from .trailing import TrailingConfig, _entry_signal


@dataclass
class PaperBook:
    equity: float = 10_000.0
    position_fraction: float = 0.1
    positions: dict[str, dict] = field(default_factory=dict)
    trades: list[dict] = field(default_factory=list)
    last_ts: dict[str, int] = field(default_factory=dict)
    weights: dict[str, float] = field(default_factory=dict)

    def save(self, path: str | Path) -> None:
        target = Path(path)
        target.parent.mkdir(parents=True, exist_ok=True)
        tmp = target.with_suffix(target.suffix + ".tmp")
        tmp.write_text(json.dumps(self.__dict__, indent=2) + "\n",
                       encoding="utf-8")
        tmp.replace(target)

    @classmethod
    def load(cls, path: str | Path) -> "PaperBook":
        target = Path(path)
        if not target.is_file():
            return cls()
        data = json.loads(target.read_text(encoding="utf-8"))
        return cls(
            equity=float(data.get("equity", 10_000.0)),
            position_fraction=float(data.get("position_fraction", 0.1)),
            positions=dict(data.get("positions", {})),
            trades=list(data.get("trades", [])),
            last_ts={key: int(value) for key, value
                     in (data.get("last_ts", {}) or {}).items()},
            weights={key: float(value) for key, value
                     in (data.get("weights", {}) or {}).items()},
        )


def update_pool(book: PaperBook, pool: str, symbol: str,
                candles: list[Candle], *, lookback: int = 20,
                trail_pct: float = 15.0, hard_stop_pct: float = 10.0,
                fee_bps: float = 50.0, slippage_bps: float = 50.0,
                entry_mode: str = "breakout", volume_mult: float = 0.0,
                dip_pct: float = 5.0) -> PaperBook:
    if len(candles) < lookback + 3:
        raise ValueError("not enough candles")
    fee = fee_bps / 10_000.0
    slip = slippage_bps / 10_000.0
    signal_cfg = TrailingConfig(
        lookback=lookback, entry_mode=entry_mode,
        volume_mult=volume_mult, dip_pct=dip_pct)
    last = book.last_ts.get(pool, 0)
    position = book.positions.get(pool)
    for i, candle in enumerate(candles):
        if candle.ts <= last:
            continue
        if position is not None:
            peak = max(float(position["peak"]), candle.close)
            stop = max(peak * (1.0 - trail_pct / 100.0),
                       float(position["entry"]) * (1.0 - hard_stop_pct / 100.0))
            if candle.low <= stop:
                raw = min(stop, candle.open)
                exit_fill = raw * (1.0 - slip)
                qty = float(position["qty"])
                gross = (exit_fill - float(position["entry"])) * qty
                exit_fee = abs(exit_fill * qty) * fee
                pnl = gross - exit_fee
                book.equity += pnl
                book.trades.append({
                    "pool": pool, "symbol": symbol,
                    "entry_ts": position["entry_ts"], "exit_ts": candle.ts,
                    "entry": position["entry"], "exit": exit_fill,
                    "qty": qty, "pnl": pnl,
                    "reason": "trailing" if stop >= position["entry"] * (
                        1 - hard_stop_pct / 100) else "hard",
                })
                book.positions.pop(pool, None)
                position = None
            else:
                position["peak"] = peak
                position["stop"] = stop
                position["bars"] = int(position.get("bars", 0)) + 1
        else:
            if i > lookback:
                if _entry_signal(candles, i, signal_cfg):
                    entry = candle.open * (1.0 + slip)
                    fraction = float(book.weights.get(
                        pool, book.position_fraction))
                    notional = book.equity * fraction
                    qty = notional / entry
                    entry_fee = notional * fee
                    book.equity -= entry_fee
                    position = {
                        "symbol": symbol, "entry_ts": candle.ts,
                        "entry": entry, "qty": qty,
                        "peak": candle.close,
                        "stop": entry * (1.0 - hard_stop_pct / 100.0),
                        "bars": 0,
                    }
                    book.positions[pool] = position
        last = candle.ts
    book.last_ts[pool] = last
    return book
