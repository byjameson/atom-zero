"""Model-assisted typed-memory proposals with a closed schema.

The model may propose records, but it cannot invent a new core type or change a
state. ``MemoryExtractor`` only parses and validates proposals; writing them to
``ConversationMemory`` is a separate, explicit step. Malformed or hostile model
output fails closed (empty list).

    extractor = MemoryExtractor(generator=my_local_model)
    proposals = extractor.propose("Asla ücretli GPU açma")
    # [{"type": "constraint", "value": "Asla ücretli GPU açma", "confidence": 0.9}]
"""
from __future__ import annotations

import json
import re
from typing import Callable

CORE_TYPES = ("task", "constraint", "decision", "preference", "fact")

PROMPT = """Extract at most {max_items} typed memory records from the user text.

Allowed types: task, constraint, decision, preference, fact.
Return ONLY a JSON array. Each item must be an object with:
- "type": one of the allowed types
- "value": a short verbatim or near-verbatim phrase from the text
- "confidence": a number between 0 and 1

Do not set ids, states, timestamps, or transitions. Do not invent facts.
If nothing is worth remembering, return [].

User text:
{text}
"""

_FENCE = re.compile(r"^```(?:json)?\s*|\s*```$", re.IGNORECASE)


def _first_json_array(raw: str) -> str | None:
    text = (raw or "").strip()
    # Strip a markdown fence by hand: the regex form is quadratic on long
    # whitespace runs.
    if text.startswith("```"):
        text = text[3:]
        if text[:4].lower() == "json":
            text = text[4:]
        text = text.lstrip()
    if text.endswith("```"):
        text = text[:-3].rstrip()
    decoder = json.JSONDecoder()
    position = text.find("[")
    while position != -1:
        try:
            _, end = decoder.raw_decode(text[position:])
        except RecursionError:
            return None
        except ValueError:
            position = text.find("[", position + 1)
            continue
        return text[position:position + end]
    return None


def parse_proposals(raw: str, *, max_items: int = 8) -> list[dict]:
    """Validate model output against the closed schema. Fail closed."""
    payload = _first_json_array(raw)
    if payload is None:
        return []
    try:
        items = json.loads(payload)
    except (ValueError, RecursionError):
        return []
    if not isinstance(items, list):
        return []
    clean: list[dict] = []
    seen: set[tuple[str, str]] = set()
    for item in items:
        if len(clean) >= max_items:
            break
        if not isinstance(item, dict):
            continue
        kind = item.get("type")
        value = item.get("value")
        if kind not in CORE_TYPES or not isinstance(value, str):
            continue
        value = value.strip()
        if not value or len(value) > 500:
            continue
        confidence = item.get("confidence", 0.5)
        if isinstance(confidence, bool) or not isinstance(
                confidence, (int, float)):
            confidence = 0.5
        try:
            confidence = float(confidence)
        except (OverflowError, TypeError, ValueError):
            confidence = 0.5
        if not (confidence == confidence
                and abs(confidence) != float("inf")):
            confidence = 0.5
        confidence = min(1.0, max(0.0, confidence))
        key = (kind, value.casefold())
        if key in seen:
            continue
        seen.add(key)
        clean.append({"type": kind, "value": value,
                      "confidence": round(confidence, 3)})
    return clean


class MemoryExtractor:
    def __init__(self, generator: Callable[[str], str] | None = None, *,
                 max_items: int = 8):
        self.generator = generator
        if isinstance(max_items, bool) or not isinstance(max_items, int) \
                or max_items < 1:
            raise ValueError("max_items must be a positive integer")
        self.max_items = max_items

    def prompt(self, text: str) -> str:
        return PROMPT.format(max_items=self.max_items, text=text)

    def propose(self, text: str) -> list[dict]:
        if self.generator is None or not str(text or "").strip():
            return []
        try:
            raw = self.generator(self.prompt(text))
        except Exception:
            return []
        return parse_proposals(str(raw or ""), max_items=self.max_items)
