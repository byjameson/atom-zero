"""Deterministic task importance for Cava Agent.

The model may suggest priority, but this module only reads explicit tags and
state. Scores are explainable and stable: same records, same order. No hidden
model judgement.

    rank_tasks(memory.records("s", "task"))
    # [{"value": ..., "score": 4.5, "reasons": ["priority:critical", ...]}]
"""
from __future__ import annotations

import json
import re

from atomzero.morphology import turkish_lower
from datetime import datetime, timezone

PRIORITY_TAGS = {
    "priority:critical": 4.0,
    "priority:high": 3.0,
    "priority:normal": 2.0,
    "priority:low": 1.0,
}

_PRIORITY_RE = re.compile(
    r"(?i)\b(kritik|critical|acil|urgent|asap|"
    r"yüksek öncelik|high priority|"
    r"düşük öncelik|low priority)\b")


def priority_tag(text: str) -> str | None:
    """Map explicit wording to one closed priority tag, or None."""
    low = turkish_lower(text or "")
    if re.search(r"\b(kritik|critical)\b", low):
        return "priority:critical"
    if re.search(r"\b(acil|urgent|asap|yüksek öncelik|high priority)\b", low):
        return "priority:high"
    if re.search(r"\b(düşük öncelik|low priority)\b", low):
        return "priority:low"
    return None


def _tags(record: dict) -> set[str]:
    raw = record.get("tags") or []
    if isinstance(raw, str):
        try:
            raw = json.loads(raw)
        except (json.JSONDecodeError, ValueError):
            raw = []
    if not isinstance(raw, (list, tuple, set)):
        return set()
    return {str(tag) for tag in raw if tag}


def _age_days(record: dict, now: datetime) -> float:
    raw = str(record.get("valid_from") or "")
    try:
        text = raw.strip()
        if text.endswith(("Z", "z")):
            text = text[:-1] + "+00:00"
        then = datetime.fromisoformat(text)
        if then.tzinfo is None:
            then = then.replace(tzinfo=timezone.utc)
        else:
            then = then.astimezone(timezone.utc)
    except (ValueError, OverflowError):
        return 0.0
    return max(0.0, (now - then).total_seconds() / 86400.0)


def _due_bonus(record: dict, now: datetime) -> tuple[float, str | None]:
    """Use the earliest valid ``due:`` tag, independent of set order.

    Tags are stored in a set, so iteration order is not stable across
    records. Collect the parseable dates, pick the earliest one (ties are
    broken by the raw tag text) and only then apply the urgency buckets.
    """
    earliest: tuple[datetime, str] | None = None
    for tag in _tags(record):
        text = str(tag)
        if not text.startswith("due:"):
            continue
        raw = text[4:]
        try:
            due = datetime.strptime(raw, "%Y-%m-%d").replace(
                tzinfo=timezone.utc)
        except ValueError:
            continue
        candidate = (due, raw)
        if earliest is None or candidate < earliest:
            earliest = candidate
    if earliest is None:
        return 0.0, None
    due, raw = earliest
    days = (due - now).total_seconds() / 86400.0
    if due.date() < now.date():
        return 2.0, f"overdue:{raw}"
    if due.date() == now.date() or days <= 1:
        return 1.5, f"due:{raw}"
    if days <= 3:
        return 1.0, f"due:{raw}"
    if days <= 7:
        return 0.5, f"due:{raw}"
    return 0.0, None


def score_task(record: dict, *, now: datetime | None = None) -> dict:
    now = now or datetime.now(timezone.utc)
    if now.tzinfo is None:
        now = now.replace(tzinfo=timezone.utc)
    else:
        now = now.astimezone(timezone.utc)
    tags = _tags(record)
    reasons: list[str] = []
    score = 2.0
    for tag, value in PRIORITY_TAGS.items():
        if tag in tags:
            score = value
            reasons.append(tag)
            break
    state = str(record.get("state") or "open")
    if state == "blocked":
        score += 0.5
        reasons.append("blocked")
    elif state == "in_progress":
        score += 0.5
        reasons.append("in_progress")
    age = min(1.0, _age_days(record, now) / 30.0)
    if age > 0:
        score += age
        reasons.append("age")
    bonus, due_reason = _due_bonus(record, now)
    if bonus:
        score += bonus
        reasons.append(due_reason or "due")
    return {"score": round(score, 2), "reasons": reasons}


def _valid_from_sort_key(row: dict) -> tuple[int, float]:
    raw = str(row.get("valid_from") or "").strip()
    if not raw:
        return (2, 0.0)
    text = raw[:-1] + "+00:00" if raw.endswith(("Z", "z")) else raw
    try:
        moment = datetime.fromisoformat(text)
    except ValueError:
        return (2, 0.0)
    if moment.tzinfo is None:
        moment = moment.replace(tzinfo=timezone.utc)
    return (1, moment.timestamp())


def rank_tasks(records: list[dict], *,
               now: datetime | None = None) -> list[dict]:
    """Return tasks sorted by score, then oldest first, then id. No mutation."""
    scored = []
    for record in records:
        row = dict(record)
        row.update(score_task(record, now=now))
        scored.append(row)
    scored.sort(key=lambda row: (
        -row["score"], _valid_from_sort_key(row), str(row.get("id") or "")))
    return scored
