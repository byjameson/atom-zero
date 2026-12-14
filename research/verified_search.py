"""Verifier-guided patch search with a compact repair memory.

This module is a deterministic, model-agnostic prototype. The caller supplies
three plain functions:

* ``model_fn(prompt, attempt)`` returns a candidate code block;
* ``apply_fn(block)`` returns new function source or raises ``ValueError``;
* ``test_fn(source)`` returns ``{"passed": bool, "output": str}``.

The search loop never calls a real model and never touches the network, which
keeps unit tests reproducible. The optional ``RepairMemory`` stores only a
short, content-free summary of failed attempts (no full source text, no wall
clock).

Usage::

    from research.verified_search import RepairMemory, search_patches

    memory = RepairMemory()
    result = search_patches(task, model_fn, apply_fn, test_fn, attempts=4,
                            memory=memory)
    memory.add(task, result)
    memory.save("research/results/repair_memory.jsonl")
"""
from __future__ import annotations

import ast
import hashlib
import json
import re
from pathlib import Path

STRATEGIES = ("direct", "graph_retry", "failure_focus", "conservative")
OUTPUT_TAIL = 400
SIGNATURE_MAX = 200
PROMPT_MAX = 3000
GRAPH_MAX = 900
ISSUE_MAX = 700
MAX_ISSUE_TERMS = 12

# The task graph is an optional prompt layer. Both import styles are tried so
# the module works as ``research.verified_search`` and as a plain script.
try:  # pragma: no cover - import path depends on how the module is loaded
    from research.task_graph import build_graph as _build_graph
except Exception:  # noqa: BLE001 - optional dependency, never fatal
    try:  # pragma: no cover - script mode
        from task_graph import build_graph as _build_graph
    except Exception:  # noqa: BLE001
        _build_graph = None

STOPWORDS = frozenset({
    "the", "and", "for", "from", "with", "that", "this", "must", "should",
    "return", "returns", "value", "values", "record", "records", "list",
    "dict", "string", "strings", "empty", "when", "then", "than", "into",
    "valid", "invalid", "only", "same", "each", "keep", "adds", "added",
    "using", "use", "used", "call", "calls", "function", "method", "have",
    "has", "are", "was", "were", "will", "would", "can", "could", "not",
})

TOKEN_RE = re.compile(r"[A-Za-z_][A-Za-z0-9_]{2,}")
DEF_RE = re.compile(r"\bdef\s+([A-Za-z_][A-Za-z0-9_]*)")
SECRET_RE = re.compile(
    r"(?i)\b(?:sk-[A-Za-z0-9_-]{8,}|gh[pousr]_[A-Za-z0-9]{8,}|"
    r"AKIA[0-9A-Z]{16}|[A-Fa-f0-9]{32,})\b")
EMAIL_RE = re.compile(r"\b[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}\b")


def _clean(text, limit: int) -> str:
    """Collapse whitespace, redact secret-shaped tokens and truncate."""
    value = str(text or "")
    value = EMAIL_RE.sub("<email>", value)
    value = SECRET_RE.sub("<redacted>", value)
    value = " ".join(value.split())
    return value[:max(0, int(limit))]


def _tokens(text) -> list[str]:
    out = []
    for token in TOKEN_RE.findall(str(text or "").lower()):
        if token not in STOPWORDS and token not in out:
            out.append(token)
    return out


def _issue_terms(issue) -> list[str]:
    terms = []
    for token in _tokens(issue):
        # Skip hex/base64-ish tokens that may be credentials or ids.
        if len(token) > 24 or (any(ch.isdigit() for ch in token)
                               and len(token) > 12):
            continue
        terms.append(token)
        if len(terms) >= MAX_ISSUE_TERMS:
            break
    return terms


def _function_name(task) -> str:
    """Return the bare function name from a task target label."""
    raw = str(task.get("function") or task.get("name") or "").strip()
    if ":" in raw:
        raw = raw.rsplit(":", 1)[1]
    if "." in raw:
        raw = raw.rsplit(".", 1)[1]
    if not raw:
        match = DEF_RE.search(str(task.get("function_source") or ""))
        raw = match.group(1) if match else ""
    return raw.strip()[:80]


def _task_name(task) -> str:
    return str(task.get("name") or task.get("function") or "").strip()[:120]


def _function_signature(function_source) -> str:
    try:
        tree = ast.parse(str(function_source or ""))
    except SyntaxError:
        return ""
    for node in tree.body:
        if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
            return f"def {node.name}({ast.unparse(node.args)})"
    for node in tree.body:
        if isinstance(node, ast.ClassDef):
            for child in node.body:
                if isinstance(child, (ast.FunctionDef, ast.AsyncFunctionDef)):
                    return f"def {child.name}({ast.unparse(child.args)})"
    return ""


def _failures(result) -> list[dict]:
    records = result.get("attempts") or []
    return [item for item in records
            if isinstance(item, dict) and not item.get("passed")]


def _signature(result) -> str:
    """Return a redacted, at-most-200-char summary of the last failure."""
    for attempt in reversed(_failures(result)):
        text = attempt.get("error") or attempt.get("output_tail") or ""
        cleaned = _clean(text, SIGNATURE_MAX)
        if cleaned:
            return cleaned
    return ""


def strategy_for(attempt: int) -> str:
    """Return the deterministic strategy label for a zero-based attempt."""
    try:
        index = max(0, int(attempt))
    except (TypeError, ValueError):
        index = 0
    return STRATEGIES[min(index, len(STRATEGIES) - 1)]


def _assertions(test_text) -> list[str]:
    lines = [line.strip() for line in str(test_text or "").splitlines()
             if "assert" in line]
    return [line[:200] for line in lines[:6]]


def _as_sequence(value):
    if value is None:
        return ()
    if isinstance(value, str):
        return (value,)
    try:
        return tuple(value)
    except TypeError:
        return ()


def _graph_context(task, error: str) -> str:
    if _build_graph is None:
        return ""
    try:
        graph = _build_graph(
            str(task.get("issue") or ""),
            str(task.get("test_text") or ""),
            str(task.get("function_source") or ""),
            error=error,
            requires=_as_sequence(task.get("requires")),
            require_new=_as_sequence(task.get("require_new")),
        )
        context = str(graph.get("context") or "")
    except Exception:  # noqa: BLE001 - prompt enrichment is best effort
        return ""
    return context[:GRAPH_MAX]


class RepairMemory:
    """Append-only repair summaries, in memory or as deterministic JSONL."""

    def __init__(self, path=None):
        self.path = Path(path).expanduser() if path is not None else None
        self.records: list[dict] = []
        if self.path is not None and self.path.exists():
            self.load(self.path)

    def __len__(self) -> int:
        return len(self.records)

    def add(self, task, result) -> dict:
        """Record a compact, source-free summary of one search result."""
        task = task or {}
        result = result or {}
        issue = str(task.get("issue") or "")
        record = {
            "name": _task_name(task),
            "issue_hash": hashlib.sha256(
                issue.encode("utf-8")).hexdigest()[:12],
            "function": _function_name(task),
            "attempts": len(result.get("attempts") or []),
            "passed": bool(result.get("passed")),
            "strategy": str(result.get("strategy") or "none")[:40],
            "signature": _signature(result),
            "issue_terms": _issue_terms(issue),
        }
        self.records.append(record)
        return dict(record)

    def find(self, function_name: str = "", issue: str = "") -> list[dict]:
        """Rank records by exact function name, then issue token overlap.

        Insertion order (newest first) breaks ties deterministically.
        Returned dicts are copies, so callers cannot mutate stored records.
        """
        target = str(function_name or "").strip().lower()
        query = set(_tokens(issue))
        scored = []
        for index, record in enumerate(self.records):
            same_function = 0
            if target and str(record.get("function", "")).strip().lower() == target:
                same_function = 1
            terms = set(record.get("issue_terms") or [])
            overlap = (len(query & terms) / len(query)) if query else 0.0
            scored.append((-same_function, -overlap, -index, record))
        scored.sort(key=lambda item: item[:3])
        return [dict(item[3]) for item in scored]

    def save(self, path=None) -> Path:
        """Write all records as sorted-key JSONL and return the target path."""
        target = Path(path).expanduser() if path is not None else self.path
        if target is None:
            raise ValueError("RepairMemory.save() needs a path")
        target.parent.mkdir(parents=True, exist_ok=True)
        with target.open("w", encoding="utf-8", newline="\n") as handle:
            for record in self.records:
                handle.write(json.dumps(
                    record, ensure_ascii=False, sort_keys=True,
                    separators=(",", ":")) + "\n")
        return target

    def load(self, path) -> list[dict]:
        """Replace the in-memory records with a JSONL file's records."""
        source = Path(path).expanduser()
        if not source.exists():
            raise FileNotFoundError(source)
        records = []
        for line_no, line in enumerate(
                source.read_text(encoding="utf-8").splitlines(), start=1):
            if not line.strip():
                continue
            try:
                record = json.loads(line)
            except json.JSONDecodeError as exc:
                raise ValueError(
                    f"{source}:{line_no}: invalid JSON: {exc}") from exc
            if not isinstance(record, dict):
                raise ValueError(
                    f"{source}:{line_no}: expected a JSON object")
            records.append(record)
        self.records = records
        self.path = source
        return [dict(record) for record in records]


def prompt_for(task, attempt: int, memory=None, error: str = "") -> str:
    """Build a short, deterministic repair prompt for one attempt."""
    task = task or {}
    try:
        index = max(0, int(attempt))
    except (TypeError, ValueError):
        index = 0
    function = _function_name(task) or "the target function"
    issue = str(task.get("issue") or "")
    assertions = _assertions(task.get("test_text"))
    graph = _graph_context(task, str(error or ""))

    lines = [
        "You repair one Python function. Reply with exactly one "
        "```python fenced block containing the complete function and no "
        "prose.",
        f"Target function: `{function}`",
        "Issue:",
        f"<issue>\n{_clean(issue, ISSUE_MAX)}\n</issue>",
    ]
    signature = _function_signature(task.get("function_source"))
    if signature:
        lines.insert(2, f"Required signature: `{signature}`")
    if assertions:
        lines.append("Failing assertions:")
        lines.extend(f"- {item}" for item in assertions)
    if graph:
        lines.append("")
        lines.append(graph)
    if memory is not None and hasattr(memory, "find"):
        try:
            hints = memory.find(function_name=function, issue=issue)[:2]
        except Exception:  # noqa: BLE001 - hints are optional
            hints = []
        if hints:
            lines.append("Repair memory (similar past attempts):")
            for hint in hints:
                if not isinstance(hint, dict):
                    continue
                lines.append(
                    f"- {hint.get('function') or '?'} | "
                    f"{hint.get('strategy') or 'none'} | "
                    f"{_clean(hint.get('signature'), 140) or 'no signature'}")
    if error:
        lines.append(f"Previous verifier feedback: {_clean(error, 220)}")
    lines.extend([
        f"Attempt index: {index} (0-based).",
        f"Return one complete ```python block for `{function}`. Keep its "
        "name and signature; the body must differ from the current source.",
    ])
    return "\n".join(lines)[:PROMPT_MAX]


def search_patches(task, model_fn, apply_fn, test_fn, attempts: int = 4,
                   memory=None) -> dict:
    """Try model candidates until the verifier accepts one.

    Each attempt is applied, tested when it applies, and recorded as
    ``{"attempt", "applied", "error", "passed", "output_tail"}``.

    Selection is deterministic: the first passing candidate wins. If none
    pass, the last applied candidate whose verifier returned a verdict is
    returned with ``passed=False`` (and ``selected`` pointing at it). A
    candidate whose verifier raises is recorded but is not selected.
    """
    try:
        limit = max(0, int(attempts))
    except (TypeError, ValueError):
        limit = 0
    records: list[dict] = []
    best_source = None
    selected = None
    selected_strategy = "none"
    passed_flag = False
    last_error = ""

    for index in range(limit):
        prompt = prompt_for(task, index, memory=memory, error=last_error)
        try:
            block = model_fn(prompt, index)
        except Exception as exc:  # noqa: BLE001 - one attempt may fail
            message = _clean(f"model_fn: {exc}", OUTPUT_TAIL)
            records.append({
                "attempt": index, "applied": False, "error": message,
                "passed": False, "output_tail": ""})
            last_error = message
            continue

        try:
            source = apply_fn(block)
            if not isinstance(source, str) or not source.strip():
                raise ValueError("apply_fn returned no function source")
        except Exception as exc:  # noqa: BLE001 - apply rejection is normal
            message = _clean(f"apply_fn: {exc}", OUTPUT_TAIL)
            records.append({
                "attempt": index, "applied": False, "error": message,
                "passed": False, "output_tail": ""})
            last_error = message
            continue

        try:
            verdict = test_fn(source)
            if not isinstance(verdict, dict):
                raise TypeError("test_fn must return a dict")
        except Exception as exc:  # noqa: BLE001 - verifier failure is recorded
            message = _clean(f"test_fn: {exc}", OUTPUT_TAIL)
            records.append({
                "attempt": index, "applied": True, "error": message,
                "passed": False, "output_tail": ""})
            last_error = message
            continue

        passed = bool(verdict.get("passed"))
        output_tail = _clean(verdict.get("output"), OUTPUT_TAIL)
        records.append({
            "attempt": index, "applied": True, "error": "",
            "passed": passed, "output_tail": output_tail})
        if passed:
            best_source = source
            selected = index
            selected_strategy = strategy_for(index)
            passed_flag = True
            break
        best_source = source
        selected = index
        selected_strategy = strategy_for(index)
        last_error = output_tail or "tests failed"

    return {
        "passed": passed_flag,
        "best_source": best_source,
        "attempts": records,
        "selected": selected,
        "strategy": selected_strategy,
    }
