"""Deterministic document timeline extraction.

The timeline is a local, explainable view over dated sentences. It keeps the
source, title, page/section and entities for every event; it does not infer
events that are not written in the text.
"""
from __future__ import annotations

import re

from atomzero.contradictions import date_matches
from atomzero.knowledge_graph import extract_entities

YEAR_RE = re.compile(r"\b(?:1[0-9]{3}|20[0-9]{2})\b")


def _sentences(text: str) -> list[str]:
    return [part.strip() for part in
            re.split(r"(?<=[.!?])\s+(?![0-9])|\n+", str(text or ""))
            if part.strip()]


def _event(item: dict, date: str, precision: str,
           sentence: str) -> dict:
    return {
        "date": date,
        "precision": precision,
        "text": sentence[:500],
        "source": item.get("source", ""),
        "title": item.get("title", ""),
        "page": item.get("page"),
        "section": item.get("section", ""),
        "kind": item.get("kind", "document"),
        "verified": bool(item.get("verified", True)),
        "entities": sorted({str(value) for value in
                            extract_entities(sentence)}),
    }


def extract_timeline(docs, source: str = "", source_prefix: str = "",
                     entity: str = "", limit: int = 100) -> dict:
    """Return dated events sorted by date with full provenance."""
    source = str(source or "").strip()
    source_prefix = str(source_prefix or "").strip()
    entity = str(entity or "").strip()
    for label, value in (("source", source),
                         ("source_prefix", source_prefix),
                         ("entity", entity)):
        if len(value) > 512:
            raise ValueError(f"{label} is too long (max 512 chars)")
        if any(ord(ch) < 32 for ch in value):
            raise ValueError(f"{label} contains control characters")
    try:
        limit = max(1, min(int(limit), 500))
    except (TypeError, ValueError, OverflowError):
        limit = 100

    events = []
    matched_source = False
    items = None
    if source and hasattr(docs, "source_evidence"):
        try:
            items = list(docs.source_evidence(source, limit=50)["data"])
        except Exception:
            items = None
    if source and items is not None and hasattr(docs, "chunks"):
        try:
            extra = [row for row in docs.chunks(5000)
                     if str(row.get("source", "")) == source]
        except Exception:
            extra = []
        seen = {
            (str(row.get("source", "")), row.get("page"),
             row.get("section", ""), str(row.get("chunk", "")))
            for row in items
        }
        for row in extra:
            key = (str(row.get("source", "")), row.get("page"),
                   row.get("section", ""), str(row.get("chunk", "")))
            if key not in seen:
                seen.add(key)
                items.append(row)
    for item in (items if items is not None else docs.chunks(5000)):
        value = str(item.get("source", ""))
        if source and value != source:
            continue
        if source_prefix and not value.startswith(source_prefix):
            continue
        matched_source = True
        for sentence in _sentences(item.get("chunk", "")):
            matches = date_matches(sentence)
            spans = [(match["start"], match["end"]) for match in matches]
            for match in matches:
                events.append(_event(item, match["date"], "day", sentence))
            for found in YEAR_RE.finditer(sentence):
                if any(start <= found.start() < end
                       for start, end in spans):
                    continue
                events.append(_event(item, found.group(0), "year",
                                     sentence))

    if source and not matched_source:
        from atomzero.doc_memory import SourceNotFound

        raise SourceNotFound(f"source not found: {source}")

    deduped = {}
    for event in events:
        key = (
            event["source"], event["date"], event["text"],
            event["page"], event["section"],
        )
        deduped.setdefault(key, event)
    values = list(deduped.values())
    if entity:
        entity_key = entity.casefold()
        values = [
            event for event in values
            if entity_key in event["text"].casefold()
            or any(entity_key in str(name).casefold()
                   for name in event["entities"])
        ]
    ordered = sorted(
        values,
        key=lambda event: (event["date"], event["source"],
                           event["page"] or 0, event["section"],
                           event["text"]))
    return {
        "source": source,
        "source_prefix": source_prefix,
        "entity": entity,
        "limit": limit,
        "count": len(ordered),
        "events": ordered[:limit],
        "weights_changed": False,
    }
