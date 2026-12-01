"""Cross-sectional paper portfolio selection for the web3 research loop.

The loop's registry can contain several validated candidates. This module ranks
them and assigns target weights so the paper book is not tied to one token.
It is research/paper only: no wallet, signing or live order code.
"""
from __future__ import annotations

from dataclasses import dataclass

MAX_PROFIT_FACTOR = 5.0


@dataclass(frozen=True)
class Allocation:
    pool: str
    name: str
    score: float
    weight: float
    median_return_pct: float
    profit_factor: float
    max_drawdown_pct: float
    trades: int


def score_candidate(entry: dict) -> float | None:
    """Return a risk-adjusted walk-forward score, or None if not investable."""
    if entry.get("status") != "paper" or not entry.get("security_ok"):
        return None
    validation = entry.get("validation") or {}
    metrics = entry.get("metrics") or {}
    median = validation.get("median_return_pct")
    drawdown = validation.get("worst_drawdown_pct")
    positive = validation.get("positive_windows")
    windows = len(validation.get("windows") or [])
    trades = validation.get("total_trades")
    profit_factor = metrics.get("profit_factor")
    if not isinstance(median, (int, float)) or median <= 0:
        return None
    if not isinstance(drawdown, (int, float)) or drawdown < 0:
        return None
    if not isinstance(trades, int) or trades < 10:
        return None
    if not isinstance(positive, int) or windows < 3:
        return None
    consistency = positive / windows
    pf = float(profit_factor) if isinstance(profit_factor, (int, float)) else 1.0
    pf = max(0.0, min(pf, MAX_PROFIT_FACTOR))
    return round(float(median) * pf * consistency / (1.0 + float(drawdown) / 100.0),
                 6)


def select_allocations(registry: dict, max_positions: int = 3,
                       per_position: float = 0.2,
                       max_gross: float = 0.6) -> list[Allocation]:
    """Rank paper candidates and return equal-weight target allocations."""
    if max_positions < 1:
        raise ValueError("max_positions must be >= 1")
    if not (0 < per_position <= 1):
        raise ValueError("per_position must be in (0, 1]")
    if not (0 < max_gross <= 1):
        raise ValueError("max_gross must be in (0, 1]")
    scored = []
    for key, entry in (registry.get("candidates") or {}).items():
        score = score_candidate(entry)
        if score is None:
            continue
        validation = entry.get("validation") or {}
        metrics = entry.get("metrics") or {}
        scored.append((score, key, entry, validation, metrics))
    scored.sort(key=lambda row: (-row[0], row[1]))
    selected = scored[:max_positions]
    if not selected:
        return []
    weight = min(per_position, max_gross / len(selected))
    out = []
    for score, key, entry, validation, metrics in selected:
        out.append(Allocation(
            pool=key,
            name=str(entry.get("name") or key),
            score=score,
            weight=round(weight, 6),
            median_return_pct=float(validation.get("median_return_pct") or 0.0),
            profit_factor=float(metrics.get("profit_factor") or 0.0),
            max_drawdown_pct=float(validation.get("worst_drawdown_pct") or 0.0),
            trades=int(validation.get("total_trades") or 0),
        ))
    return out


def apply_allocations(book, allocations: list[Allocation]) -> None:
    """Set per-pool target weights; open positions are never resized here."""
    book.weights = {item.pool: item.weight for item in allocations}
