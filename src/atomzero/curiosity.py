"""Curiosity proposals: turn unanswered questions into reviewed topics.

The assistant does not browse or ask a teacher on its own. It records a
knowledge gap when no local source matches. This module proposes those gaps as
**pending** research topics; a human must approve them before the worker fetches
sources or calls the teacher. Nothing here changes model weights.
"""
from __future__ import annotations

from atomzero.knowledge_gaps import GapNotFound, KnowledgeGapError
from atomzero.research_queue import ResearchQueueError


class CuriosityError(ValueError):
    pass


def propose_from_gaps(gaps, queue, limit: int = 3, lang: str = "en",
                      pages: int = 1, min_count: int = 1) -> dict:
    """Create pending research items from pending knowledge gaps.

    The operation is deliberately local: no network, teacher, or weight update.
    """
    if gaps is None or queue is None:
        raise CuriosityError("knowledge gaps and research queue are required")
    try:
        limit = int(limit)
        limit = max(0, min(limit, 10))
        min_count = max(1, int(min_count))
        pages = int(pages)
    except (TypeError, ValueError, OverflowError) as exc:
        raise CuriosityError("limit/min_count/pages must be integers") from exc
    if not 1 <= pages <= 5:
        raise CuriosityError("pages must be between 1 and 5")
    def gap_count(gap) -> int:
        try:
            return int(gap.get("count", 1))
        except (TypeError, ValueError, OverflowError):
            return 1

    pending = [gap for gap in gaps.list()
               if gap.get("status") == "pending"
               and str(gap.get("query") or "").strip()
               and gap_count(gap) >= min_count]
    pending.sort(key=lambda gap: (-gap_count(gap),
                                  str(gap.get("first_seen", ""))))
    proposed = []
    skipped = []
    for gap in pending:
        if len(proposed) >= limit:
            break
        item = None
        try:
            item = queue.add(gap["query"], lang, pages,
                             kind="curiosity", origin_id=gap["id"])
            gap = gaps.mark_proposed(gap["id"], item["id"])
        except (KnowledgeGapError, GapNotFound, ResearchQueueError,
                ValueError) as exc:
            if item is not None:
                # Do not leave a pending item that blocks the gap forever.
                try:
                    queue.reject(item["id"])
                except Exception:
                    pass
            skipped.append({"gap": gap.get("id", ""),
                            "query": gap.get("query", ""),
                            "error": str(exc)[:200]})
            continue
        proposed.append({"gap": gap, "research": item})
    return {
        "proposed": proposed,
        "skipped": skipped,
        "next": ("approve the pending research items, then run the worker; "
                 "approval is required before any fetch or teacher call"),
    }


def curiosity_items(queue, limit: int = 20) -> list[dict]:
    """Return research items created by the curiosity path."""
    if queue is None:
        return []
    items = [item for item in queue.list()
             if item.get("kind") == "curiosity"]
    try:
        limit = int(limit)
    except (TypeError, ValueError, OverflowError) as exc:
        raise CuriosityError("limit must be an integer") from exc
    return items[:max(0, limit)]
