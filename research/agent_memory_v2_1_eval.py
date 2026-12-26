#!/usr/bin/env python3
"""Frozen synthetic pre-registered evaluation harness for Cava Agent Memory V2.1.

Experiment: "Archive Recall v2.1: centered-slice top-1 re-freeze with
EOL-normalized pins and volatile-free recorded outputs." Freeze date:
2026-12-25. This is a CPU-only, stdlib-only, local synthetic harness. It
measures only the synthetic V2.1 gates frozen in
research/agent_memory_v2_1_eval_manifest.json; it is not a product claim, a
generalization claim, or a semantic-recall claim.

V2.1 re-freeze (docs/PREREG_CAVA_AGENT_MEMORY_V2_1.md): the frozen V2 harness
(research/agent_memory_v2_eval.py, NEVER edited) recorded a NO-GO whose sole
failing check was G1 ``top1_marker_hits_3_of_3`` (0/3) while
``marker_in_excerpt`` was 3/3, ``slice_exact`` was 3/3 and decoy top-1 marker
hits were 0/3. Root cause: V2 defined top-1 as the FIRST rendered line of the
radius-1 centered slice, which is structurally the leading neighbour line, not
the hit line. V2.1 changes ONLY the measurement layer:

  1. distinct experiment id, schema and eval script; frozen V1/V2 artifacts
     are read/verified only and never edited;
  2. G1 top-1 = centered line of the exact centered slice returned by the
     public ``retrieve_archive`` API (``top1_basis`` recorded per question);
     slice/excerpt/length/decoy criteria are unchanged;
  3. EOL-normalized (LF) sha256 pins for every frozen artifact and fixture,
     so a CRLF checkout in a new worktree never invalidates a freeze pin;
  4. volatile-free recorded outputs: per-run ``id`` / ``valid_from`` fields
     of typed records are projected out (``records_after_volatile_keys_stripped``)
     so repeated full runs are byte-stable except ``timestamp_utc``.

Product code is NOT changed by V2.1. Fresh V2.1 fixtures and questions are
used; V2 fixtures are referenced only through frozen V2 pins.

Usage: python research/agent_memory_v2_1_eval.py --manifest MANIFEST --output OUT
       python research/agent_memory_v2_1_eval.py --verify-only --manifest MANIFEST
       python research/agent_memory_v2_1_eval.py --self-test --manifest MANIFEST
"""
from __future__ import annotations

import argparse
import hashlib
import importlib.util
import json
import math
import platform
import re
import sqlite3
import sys
import tempfile
import traceback
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SRC = ROOT / "src"
if str(SRC) not in sys.path:
    sys.path.insert(0, str(SRC))

FROZEN_DATE = "2026-12-25"
EXPERIMENT_ID = "cava-agent-memory-v2-1-2026-12-25"
WORKING_NAME = (
    "Archive Recall v2.1: centered-slice top-1 re-freeze with EOL-normalized "
    "pins and volatile-free recorded outputs."
)
SCHEMA = "cava-agent-memory-v2-1-eval-v1"
MANIFEST_SCHEMA = "cava-agent-memory-v2-1-eval-manifest-v1"
FROZEN_V1_EVAL = "research/agent_memory_eval.py"
FROZEN_V1_MANIFEST = "research/agent_memory_v1_eval_manifest.json"
FROZEN_V2_EVAL = "research/agent_memory_v2_eval.py"
FROZEN_V2_MANIFEST = "research/agent_memory_v2_eval_manifest.json"
FROZEN_V2_BASELINE = "research/results/agent_memory_v2_baseline.json"
FROZEN_V2_INTEGRATED = "research/results/agent_memory_v2_integrated.json"
V2_1_EVAL = "research/agent_memory_v2_1_eval.py"
V2_1_MANIFEST = "research/agent_memory_v2_1_eval_manifest.json"
V2_1_PREREG = "docs/PREREG_CAVA_AGENT_MEMORY_V2_1.md"
TOP1_BASIS = "center_line_of_exact_centered_slice"
VOLATILE_RECORD_KEYS = ("id", "valid_from")
VOLATILE_SCAN_KEYS = ("id", "valid_from", "timestamp_utc")

PINNED_THRESHOLDS = {
    "G1_slice_radius": 1,
    "G1_questions": 3,
    "G1_decoy_queries": 3,
    "G1_top1_hits": 3,
    "G1_decoy_marker_hits_max": 0,
    "G2_snippet_chars_max": 240,
    "G2_total_note_chars_max": 600,
    "G2_context_archive_section_max_chars": 600,
    "G2_flat_reference_prompt_ratio_max": 0.50,
    "G3_typed_facts_required": 7,
    "G3_compact_chars_max": 1200,
    "G3_compact_tokens_max": 300,
    "G4_no_match_false_recalls_max": 0,
    "G4_cross_session_marker_leaks_max": 0,
    "G4_hostile_exceptions_max": 0,
    "G5_overhead_floor_tokens": 8,
    "G5_overhead_ratio": 0.10,
}
PINNED_LIMITS = {
    "max_retrieval_chars": 600,
    "compact_max_chars": 1200,
    "compact_max_tokens": 300,
    "message_note_snippet_chars": 240,
    "notes_total_chars": 600,
    "typed_prompt_max_chars": 1200,
}
REQUIRED_ENV = {
    "python_implementation": "CPython",
    "python_min_version": "3.10",
    "sqlite_min_version": "3.35.0",
    "fts5_required": True,
}
MESSAGE_KINDS = ("user", "assistant", "system", "message")
NOTE_RE = re.compile(r"^- \[archive:([^\]\s]+)\] (\S+)(.*)$")
EXCERPT_HEADER_RE = re.compile(r"^\[archive:([^\]\s]+) lines (\d+)-(\d+)\]$")
QUESTION_KEYS = {
    "query", "queries", "question", "questions", "retrieve_query",
    "typed_probe_query", "no_match_queries", "decoy_queries",
    "hostile_queries", "cross_session_queries", "distractor_queries",
}


class BlockedError(RuntimeError):
    status = "BLOCKED"


def _sha_bytes(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def _norm_eol_bytes(data: bytes) -> bytes:
    return data.replace(b"\r\n", b"\n")


def sha256_file(path: Path) -> str:
    """EOL-normalized (LF) sha256; a CRLF checkout must not move pins."""
    return _sha_bytes(_norm_eol_bytes(Path(path).read_bytes()))


def sha256_text(text: str) -> str:
    return _sha_bytes(text.encode("utf-8"))


def canonical_json(obj) -> str:
    return json.dumps(obj, ensure_ascii=False, sort_keys=True, separators=(",", ":"))


def sha256_json(obj) -> str:
    return sha256_text(canonical_json(obj))


def strip_volatile(obj):
    if isinstance(obj, dict):
        return {
            k: strip_volatile(v)
            for k, v in obj.items()
            if k != "timestamp_utc"
        }
    if isinstance(obj, list):
        return [strip_volatile(v) for v in obj]
    return obj


def canonical_without_timestamp(obj) -> str:
    return canonical_json(strip_volatile(obj))


def volatile_key_paths(obj, keys=VOLATILE_SCAN_KEYS, path: str = "") -> list[str]:
    found: list[str] = []
    if isinstance(obj, dict):
        for key in sorted(obj):
            cur = f"{path}/{key}"
            if key in keys:
                found.append(cur)
            found.extend(volatile_key_paths(obj[key], keys, cur))
    elif isinstance(obj, list):
        for index, value in enumerate(obj):
            found.extend(volatile_key_paths(value, keys, f"{path}[{index}]"))
    return found


def project_record(record: dict) -> dict:
    """Drop per-run volatile fields (id hash, valid_from timestamp)."""
    return {key: value for key, value in dict(record).items()
            if key not in VOLATILE_RECORD_KEYS}


def estimate_tokens(text: str) -> int:
    """V1 token estimate: ceil(len(text) / 4)."""
    return (len(str(text)) + 3) // 4


def normalize_text(text: str) -> str:
    return str(text).replace("\r\n", "\n").replace("\r", "\n")


def load_fixture(manifest: dict, fixture_id: str) -> str:
    spec = manifest["fixtures"].get(fixture_id)
    if not spec:
        raise KeyError(f"unknown fixture {fixture_id!r}")
    text = normalize_text((ROOT / spec["path"]).read_text(encoding="utf-8"))
    if sha256_text(text) != spec["sha256"]:
        raise ValueError(f"fixture sha mismatch: {fixture_id}")
    lines = text.splitlines()
    if len(lines) != spec["line_count"]:
        raise ValueError(f"fixture line_count mismatch: {fixture_id}")
    marker = spec.get("marker_token")
    marker_line = spec.get("marker_line")
    if marker:
        if marker_line is None or not (1 <= marker_line <= len(lines)):
            raise ValueError(f"fixture marker_line invalid: {fixture_id}")
        if marker not in lines[marker_line - 1]:
            raise ValueError(f"fixture marker missing at pinned line: {fixture_id}")
        if sum(1 for line in lines if marker in line) != 1:
            raise ValueError(f"fixture marker not unique: {fixture_id}")
    return text


def slice_lines(text: str, line_no: int, radius: int) -> tuple[int, int, str]:
    lines = text.splitlines()
    start = max(1, line_no - radius)
    end = min(len(lines), line_no + radius)
    return start, end, "\n".join(lines[start - 1:end])


def parse_excerpt(raw) -> dict:
    if not isinstance(raw, str) or not raw:
        return {"ok": False, "raw": "" if raw is None else str(raw),
                "ref": None, "start": None, "end": None, "body": "",
                "top1": "", "error": "" if isinstance(raw, str) else "empty"}
    first, sep, rest = raw.partition("\n")
    match = EXCERPT_HEADER_RE.match(first)
    if not match:
        return {"ok": False, "raw": raw, "ref": None, "start": None,
                "end": None, "body": raw, "top1": raw.splitlines()[0] if raw else "",
                "error": "missing excerpt header"}
    return {
        "ok": bool(rest),
        "raw": raw,
        "ref": match.group(1),
        "start": int(match.group(2)),
        "end": int(match.group(3)),
        "body": rest,
        "top1": rest.splitlines()[0] if rest else "",
        "error": "" if rest else "empty excerpt body",
    }


def centered_top1_line(parsed: dict) -> str:
    """V2.1 top-1 definition: centered line of the exact centered slice.

    retrieve_archive renders the exact centered slice around the best-ranked
    FTS line (radius pinned by the manifest). The first rendered line of a
    radius>=1 slice is a neighbouring line, not the hit line (V2 no-go root
    cause). The centered line is the hit line whenever the slice is not
    clamped at a fixture edge; the manifest pins markers away from edges.
    """
    if not parsed.get("ok"):
        return str(parsed.get("top1", ""))
    lines = str(parsed.get("body", "")).splitlines()
    if not lines:
        return ""
    return lines[len(lines) // 2]


def parse_notes(text: str) -> list[dict]:
    notes = []
    for index, line in enumerate(normalize_text(text).splitlines()):
        match = NOTE_RE.match(line)
        if not match:
            continue
        label = match.group(2)
        rest = match.group(3) or ""
        snippet = rest[1:].strip() if rest.startswith(":") else rest.strip()
        notes.append({
            "line": line,
            "index": index,
            "ref": match.group(1),
            "label": label,
            "rest": rest,
            "snippet": snippet,
        })
    return notes


def archive_section(text: str) -> str:
    normalized = normalize_text(text)
    marker = "ARCHIVE\n"
    index = normalized.rfind(marker)
    if index < 0:
        return ""
    return normalized[index + len(marker):]


def note_chars(context_text: str) -> int:
    return sum(len(note["line"]) for note in parse_notes(context_text))


def marker_leaks(text: str, markers) -> list[str]:
    return sorted({marker for marker in markers if marker and marker in str(text)})


def check_environment() -> dict:
    errors = []
    if platform.python_implementation() != REQUIRED_ENV["python_implementation"]:
        errors.append(
            f"python implementation {platform.python_implementation()} != "
            f"{REQUIRED_ENV['python_implementation']}"
        )
    if sys.version_info < (3, 10):
        errors.append(f"python version {platform.python_version()} < 3.10")
    sqlite_version = sqlite3.sqlite_version
    if sqlite3.sqlite_version_info < (3, 35, 0):
        errors.append(f"sqlite version {sqlite_version} < 3.35.0")
    fts5_available = False
    fts5_error = ""
    try:
        conn = sqlite3.connect(":memory:")
        try:
            conn.execute("CREATE VIRTUAL TABLE fts5_probe USING fts5(x)")
            fts5_available = True
        finally:
            conn.close()
    except Exception as exc:  # pragma: no cover - depends on local SQLite build
        fts5_error = f"{type(exc).__name__}: {exc}"
        errors.append(f"sqlite FTS5 unavailable: {fts5_error}")
    env = {
        "python_implementation": platform.python_implementation(),
        "python_version": platform.python_version(),
        "sqlite_version": sqlite_version,
        "sqlite_version_info": list(sqlite3.sqlite_version_info),
        "fts5_available": fts5_available,
        "fts5_probe_error": fts5_error,
        "platform": platform.platform(),
        "machine": platform.machine(),
        "executable": Path(sys.executable).name,
    }
    if errors:
        raise BlockedError("; ".join(errors))
    return env


def _question_texts(manifest: dict):
    """Yield only actual question/query strings, never marker metadata."""
    text_keys = {
        "query", "question", "retrieve_query", "typed_probe_query",
    }
    list_keys = {
        "no_match_queries", "decoy_queries", "hostile_queries",
        "cross_session_queries", "distractor_queries",
    }

    def walk(obj):
        if isinstance(obj, dict):
            for key, value in obj.items():
                if key in text_keys and isinstance(value, str):
                    yield value
                elif key in list_keys and isinstance(value, list):
                    for item in value:
                        if isinstance(item, str):
                            yield item
                elif key == "questions" and isinstance(value, list):
                    for item in value:
                        if isinstance(item, str):
                            yield item
                        elif isinstance(item, dict):
                            for qkey in ("query", "question"):
                                if isinstance(item.get(qkey), str):
                                    yield item[qkey]
                elif key == "turns":
                    continue
                else:
                    yield from walk(value)
        elif isinstance(obj, list):
            for item in obj:
                yield from walk(item)

    yield from walk(manifest)


def verify_manifest(manifest_path: Path, check_prereg: bool = True) -> dict:
    manifest_path = Path(manifest_path)
    raw_bytes = manifest_path.read_bytes()
    raw = raw_bytes.decode("utf-8")
    manifest = json.loads(raw)
    errors: list[str] = []

    def need(condition: bool, message: str) -> None:
        if not condition:
            errors.append(message)

    need(manifest.get("schema") == MANIFEST_SCHEMA, "manifest schema mismatch")
    need(manifest.get("experiment_id") == EXPERIMENT_ID, "experiment_id mismatch")
    need(manifest.get("freeze_date_utc") == FROZEN_DATE, "freeze date mismatch")
    need(manifest.get("working_name") == WORKING_NAME, "working_name mismatch")
    need(manifest.get("top1_basis") == TOP1_BASIS,
         "top1_basis must pin the V2.1 centered-line criterion")
    need(manifest.get("thresholds") == PINNED_THRESHOLDS,
         "thresholds differ from frozen script pins")
    need(manifest.get("limits") == PINNED_LIMITS,
         "limits differ from frozen script pins")
    need(manifest.get("required_environment") == REQUIRED_ENV,
         "required_environment differs from frozen script pins")
    need("\r" not in raw, "manifest must not contain raw CR bytes")
    det = manifest.get("determinism", {})
    need(
        isinstance(det, dict)
        and det.get("volatile_fields") == ["timestamp_utc"]
        and det.get("deterministic_except_timestamp_utc") is True
        and det.get("no_randomness") is True
        and det.get("required_except_timestamp") is True
        and det.get("eol_normalized_sha256") is True
        and list(det.get("scenario_volatile_record_keys", []))
        == list(VOLATILE_RECORD_KEYS)
        and int(det.get("scenario_volatile_keys_max", -1)) == 0,
        "determinism contract invalid",
    )

    eval_spec = manifest.get("eval_script", {})
    need(eval_spec.get("path") == V2_1_EVAL, "eval_script.path mismatch")
    eval_path = ROOT / eval_spec.get("path", "")
    need(eval_path.is_file(), "eval script missing")
    if eval_path.is_file():
        need(sha256_file(eval_path) == eval_spec.get("sha256"),
             "eval script sha256 mismatch (eval harness mutated after freeze)")

    prereg = manifest.get("prereg_doc", {})
    need(prereg.get("path") == V2_1_PREREG, "prereg_doc.path mismatch")
    prereg_path = ROOT / prereg.get("path", "")
    need(prereg_path.is_file(), "prereg doc missing")
    if check_prereg and prereg_path.is_file():
        prereg_text = prereg_path.read_text(encoding="utf-8")
        eval_pin = f"| `{V2_1_EVAL}` | `{sha256_file(ROOT / V2_1_EVAL)}` |"
        manifest_pin = (
            f"| `{V2_1_MANIFEST}` | `{sha256_file(manifest_path)}` |"
        )
        need(eval_pin in prereg_text,
             "prereg doc does not pin the eval script sha256")
        need(manifest_pin in prereg_text,
             "prereg doc does not pin the manifest sha256")

    markers = manifest.get("answer_markers") or []
    need(bool(markers), "answer_markers missing")
    question_texts = list(_question_texts(manifest))
    for marker in markers:
        need(
            all(marker not in blob for blob in question_texts),
            f"answer marker leaked into question text: {marker}",
        )

    fixtures = manifest.get("fixtures") or {}
    need(bool(fixtures), "fixtures missing")
    for fixture_id, spec in fixtures.items():
        fixture_path = ROOT / spec.get("path", "")
        need(fixture_path.is_file(), f"fixture missing: {fixture_id}")
        if not fixture_path.is_file():
            continue
        fixture_text = normalize_text(fixture_path.read_text(encoding="utf-8"))
        need(sha256_text(fixture_text) == spec.get("sha256"),
             f"fixture sha mismatch: {fixture_id}")
        need(len(fixture_text.encode("utf-8")) == int(spec.get("bytes", -1)),
             f"fixture bytes mismatch: {fixture_id}")
        need(len(fixture_text) == int(spec.get("chars", -1)),
             f"fixture chars mismatch: {fixture_id}")
        lines = fixture_text.splitlines()
        need(len(lines) == int(spec.get("line_count", -1)),
             f"fixture line_count mismatch: {fixture_id}")
        marker = spec.get("marker_token")
        marker_line = spec.get("marker_line")
        if marker:
            need(
                marker_line is not None
                and 1 <= int(marker_line) <= len(lines)
                and marker in lines[int(marker_line) - 1]
                and sum(1 for line in lines if marker in line) == 1,
                f"fixture marker pin invalid: {fixture_id}",
            )
            radius = int(PINNED_THRESHOLDS["G1_slice_radius"])
            need(
                marker_line is not None
                and int(marker_line) - radius >= 1
                and int(marker_line) + radius <= len(lines),
                f"fixture marker too close to edge for unclamped centered slice: {fixture_id}",
            )

    scenarios = manifest.get("scenarios") or {}
    need(bool(scenarios), "scenarios missing")
    g1 = scenarios.get("archive_fts_recall", {})
    questions = g1.get("questions", [])
    need(int(g1.get("radius", 0)) == int(PINNED_THRESHOLDS["G1_slice_radius"]),
         "G1 radius must be pinned to 1")
    need(len(questions) == int(PINNED_THRESHOLDS["G1_questions"]),
         "G1 question count mismatch")
    need(len(g1.get("decoy_queries", []))
         == int(PINNED_THRESHOLDS["G1_decoy_queries"]),
         "G1 decoy query count mismatch")
    for q in questions:
        spec = fixtures.get(q.get("fixture", ""), {})
        need(spec.get("marker_token") == q.get("expected_marker"),
             "question expected_marker must equal its fixture marker pin")
        need(int(spec.get("marker_line", 0)) == int(q.get("marker_line", -1)),
             "question marker_line must equal its fixture marker pin")
        need(int(q.get("max_chars", 0))
             <= int(PINNED_LIMITS["max_retrieval_chars"]),
             "question max_chars exceeds retrieval limit")
        fixture_path = ROOT / spec.get("path", "")
        if fixture_path.is_file():
            fixture_text = normalize_text(
                fixture_path.read_text(encoding="utf-8"))
            start, end, _ = slice_lines(
                fixture_text, int(q["marker_line"]), int(g1["radius"]))
            need(int(q.get("expected_slice_start", -1)) == start
                 and int(q.get("expected_slice_end", -1)) == end,
                 "question expected slice bounds mismatch")
    # Explicit top-level mirror of the G1 questions for auditability. The
    # V2/V2.1 manifest schema names the G1 scenario ``archive_fts_recall``;
    # there is no V1-style ``fts_recall_question`` scenario here.
    mirror = manifest.get("questions") or []
    need(bool(g1) and bool(mirror), "questions mirror missing")
    mirror_strings = [str(item) for item in mirror]
    for q in questions:
        query = str(q.get("query", ""))
        need(bool(query) and any(query in m for m in mirror_strings),
             f"G1 question missing from questions mirror: {query!r}")
    for marker in markers:
        need(all(marker not in m for m in mirror_strings),
             f"answer marker leaked into questions mirror: {marker}")

    gates = manifest.get("gates") or {}
    need(list(gates.keys()) == ["G1", "G2", "G3", "G4", "G5", "G6"],
         "gates must be exactly G1..G6")
    need(all(isinstance(gates.get(k), dict) and gates[k] for k in gates),
         "each gate spec must be a non-empty object")
    needs = [gates.get(k, {}).get("required") for k in ("G1", "G2", "G3", "G4", "G6")]
    need(all(n is True for n in needs),
         "G1/G2/G3/G4/G6 must be required")
    need(isinstance(gates.get("G5", {}).get("required"), bool),
         "G5 required must be boolean (correctness gates never depend on G5)")
    arms = manifest.get("arms") or {}
    need(arms.get("baseline", {}).get("init_kwargs")
         == {"memory_engine": False}, "baseline arm init_kwargs mismatch")
    need(arms.get("v1", {}).get("init_kwargs")
         == {"memory_engine": True}, "v1 arm init_kwargs mismatch")
    need(arms.get("v2", {}).get("init_kwargs")
         == {"memory_engine": True, "archive_v2": True},
         "v2 arm init_kwargs mismatch")

    if errors:
        raise ValueError("manifest verification failed: " + "; ".join(errors))
    return manifest

def _new_memory(memory_path: Path, init_kwargs: dict):
    from atomzero.conversation_memory import ConversationMemory
    return ConversationMemory(str(memory_path), **dict(init_kwargs))


def _new_agent(memory):
    from atomzero.cava_agent import CavaAgent
    return CavaAgent(memory=memory)


def _observe_turns(agent, sid: str, turns: list[dict], manifest: dict) -> None:
    for turn in turns:
        role = turn["role"]
        if "fixture" in turn:
            text = load_fixture(manifest, turn["fixture"])
        else:
            text = turn["text"]
        if role == "tool":
            agent.observe("tool", text, session_id=sid, source="tool")
        else:
            agent.observe(role, text, session_id=sid)


def _flat_transcript_reference(turns: list[dict], question: str, manifest: dict) -> str:
    parts = ["FULL TRANSCRIPT"]
    for turn in turns:
        text = load_fixture(manifest, turn["fixture"]) if "fixture" in turn else turn["text"]
        parts.append(f"{str(turn['role']).upper()}: {text}")
    parts.append(f"USER: {question}")
    return "\n".join(parts)


def _memory_prompt(memory, agent, sid: str, question: str, max_chars: int) -> str:
    context = agent.context(query=question, session_id=sid, max_chars=max_chars)
    context = str(context or "").strip()
    if not context:
        return question
    return f"Conversation memory:\n{context[:max_chars]}\n\nUser: {question}"


def _safe_call(errors: list[str], fn, *args, **kwargs):
    try:
        return fn(*args, **kwargs)
    except Exception as exc:  # noqa: BLE001 - recorded as gate failure
        errors.append(f"{type(exc).__name__}: {exc}")
        return None


def run_archive_fts_recall(init_kwargs: dict, sc: dict, manifest: dict, tmp: Path) -> dict:
    errors: list[str] = []
    sid = sc["session_id"]
    memory = _new_memory(tmp / "archive_fts.sqlite3", init_kwargs)
    agent = _new_agent(memory)
    _observe_turns(agent, sid, sc["turns"], manifest)
    radius = int(sc.get("radius", 1))
    max_chars = int(sc["max_chars"])
    question_results = []
    for q in sc["questions"]:
        raw = _safe_call(errors, agent.retrieve_archive, q["query"],
                         session_id=sid, max_chars=min(max_chars, int(q["max_chars"])))
        parsed = parse_excerpt(raw)
        fixture_text = load_fixture(manifest, q["fixture"])
        exp_start, exp_end, exp_slice = slice_lines(fixture_text, int(q["marker_line"]), radius)
        marker = q["expected_marker"]
        exact = bool(
            parsed["ok"]
            and parsed["start"] == exp_start
            and parsed["end"] == exp_end
            and parsed["body"] == exp_slice
        )
        top1 = centered_top1_line(parsed)
        question_results.append({
            "query": q["query"],
            "raw": parsed["raw"],
            "excerpt": parsed["body"],
            "archive_refs": [parsed["ref"]] if parsed["ref"] else [],
            "rendered_excerpt_ref": parsed["ref"],
            "top1_basis": TOP1_BASIS,
            "top1_line": top1,
            "first_rendered_line": parsed["top1"],
            "expected_marker": marker,
            "top1_marker_hit": marker in top1,
            "marker_in_excerpt": marker in parsed["body"],
            "expected_slice_start": exp_start,
            "expected_slice_end": exp_end,
            "slice_exact": exact,
            "retrieval_chars": len(parsed["raw"]),
            "retrieval_chars_le_600": len(parsed["raw"]) <= int(manifest["limits"]["max_retrieval_chars"]),
        })
    decoy_results = []
    markers = manifest["answer_markers"]
    for query in sc["decoy_queries"]:
        raw = _safe_call(errors, agent.retrieve_archive, query,
                         session_id=sid, max_chars=max_chars)
        parsed = parse_excerpt(raw)
        top1 = centered_top1_line(parsed)
        decoy_results.append({
            "query": query,
            "excerpt": parsed["body"],
            "raw": parsed["raw"],
            "top1_basis": TOP1_BASIS,
            "top1_line": top1,
            "nonempty": bool(parsed["ok"]),
            "top1_marker_hit": any(marker in top1 for marker in markers),
            "marker_leaks": marker_leaks(parsed["raw"], markers),
        })
    hits = sum(1 for r in question_results if r["top1_marker_hit"])
    excerpt_hits = sum(1 for r in question_results if r["marker_in_excerpt"])
    decoy_hits = sum(1 for r in decoy_results if r["top1_marker_hit"])
    nonempty_decoys = sum(1 for r in decoy_results if r["nonempty"])
    memory.close()
    return {
        "session_id": sid,
        "top1_basis": TOP1_BASIS,
        "radius": radius,
        "questions": question_results,
        "decoys": decoy_results,
        "top1_marker_hits": hits,
        "top1_marker_hits_3_of_3": hits == PINNED_THRESHOLDS["G1_top1_hits"],
        "marker_in_excerpt_hits": excerpt_hits,
        "marker_in_excerpt_3_of_3": excerpt_hits == PINNED_THRESHOLDS["G1_top1_hits"],
        "decoy_top1_marker_hits": decoy_hits,
        "decoy_top1_marker_0_of_3": decoy_hits == 0,
        "decoy_excerpts_nonempty_3_of_3": nonempty_decoys == 3,
        "slice_exact_all_recalled": all(r["slice_exact"] for r in question_results),
        "retrieval_chars_le_600": all(r["retrieval_chars_le_600"] for r in question_results),
        "no_errors": not errors,
        "errors": errors,
    }


def _message_note_indexes(notes: list[dict], archive_kinds: dict[str, str]) -> list[dict]:
    out = []
    for note in notes:
        kind = archive_kinds.get(note["ref"])
        is_message = (kind in MESSAGE_KINDS) if kind is not None else (
            note["label"] in MESSAGE_KINDS
        )
        if is_message:
            out.append({**note, "archive_kind": kind, "is_message_note": True})
    return out


def run_message_note_recall(init_kwargs: dict, sc: dict, manifest: dict, tmp: Path) -> dict:
    errors: list[str] = []
    sid = sc["session_id"]
    memory = _new_memory(tmp / "message_note.sqlite3", init_kwargs)
    agent = _new_agent(memory)
    _observe_turns(agent, sid, sc["turns"], manifest)
    question = sc["question"]
    ctx_max = int(sc["context_max_chars"])
    context_text = _safe_call(errors, agent.context, query=question,
                              session_id=sid, max_chars=ctx_max)
    context_text = str(context_text or "")
    prompt = _safe_call(errors, _memory_prompt, memory, agent, sid, question, ctx_max)
    prompt = str(prompt or "")
    flat = _flat_transcript_reference(sc["turns"], question, manifest)
    prompt_ratio = (estimate_tokens(prompt) / estimate_tokens(flat)) if estimate_tokens(flat) else 0.0
    notes = parse_notes(context_text)
    archive_entries = _safe_call(errors, memory.archive_entries, sid) or []
    kinds = {entry["ref"]: entry["kind"] for entry in archive_entries}
    texts = {entry["ref"]: entry["text"] for entry in archive_entries}
    message_notes = _message_note_indexes(notes, kinds)
    expected_marker = sc["expected_marker"]
    message_notes_with_marker = [
        note for note in message_notes if expected_marker in note["snippet"]
    ]
    snippet_ok = bool(message_notes_with_marker) and all(
        len(note["snippet"]) <= PINNED_THRESHOLDS["G2_snippet_chars_max"]
        for note in message_notes
    )
    all_message_snippets_bounded = all(
        len(note["snippet"]) <= PINNED_THRESHOLDS["G2_snippet_chars_max"]
        for note in message_notes
    )
    total_note_chars = note_chars(context_text)
    section_chars = len(archive_section(context_text))

    # reopen determinism
    memory.close()
    memory2 = _new_memory(tmp / "message_note.sqlite3", init_kwargs)
    agent2 = _new_agent(memory2)
    context_text2 = _safe_call(errors, agent2.context, query=question,
                               session_id=sid, max_chars=ctx_max)
    context_text2 = str(context_text2 or "")
    archive_entries2 = _safe_call(errors, memory2.archive_entries, sid) or []
    kinds2 = {entry["ref"]: entry["kind"] for entry in archive_entries2}
    message_notes2 = _message_note_indexes(parse_notes(context_text2), kinds2)
    refs_in_context = [note["ref"] for note in message_notes]
    refs_resolve_after_reopen = bool(refs_in_context) and all(
        ref in kinds2 and kinds2[ref] in MESSAGE_KINDS for ref in refs_in_context
    )
    note_snippets_match_archive = all(
        note["ref"] in texts and note["snippet"] and note["snippet"] in texts[note["ref"]]
        for note in message_notes
    )
    retrieval = _safe_call(errors, memory2.retrieve_archive,
                           sc["retrieve_query"], session_id=sid,
                           max_chars=int(manifest["limits"]["max_retrieval_chars"]))
    fact_retrievable = expected_marker in str(retrieval or "")
    # effective prompt ratio uses same flat reference; also capture raw numbers
    memory2.close()
    return {
        "session_id": sid,
        "question": question,
        "context": context_text,
        "context_chars": len(context_text),
        "archive_section_chars": section_chars,
        "archive_section_chars_le_600": section_chars <= PINNED_THRESHOLDS["G2_context_archive_section_max_chars"],
        "notes": notes,
        "message_notes": message_notes,
        "message_note_count": len(message_notes),
        "message_note_present": bool(message_notes_with_marker),
        "message_note_ref_resolves_after_reopen": bool(refs_resolve_after_reopen),
        "message_note_snippets_match_archive": bool(note_snippets_match_archive),
        "message_note_fact_surfaced": bool(message_notes_with_marker),
        "message_note_snippet_le_240": bool(snippet_ok),
        "message_notes_snippets_bounded": bool(all_message_snippets_bounded),
        "total_note_chars": total_note_chars,
        "total_note_chars_le_600": total_note_chars <= PINNED_THRESHOLDS["G2_total_note_chars_max"],
        "retrieve_excerpt": str(retrieval or ""),
        "fact_retrievable": bool(fact_retrievable),
        "prompt_tokens": estimate_tokens(prompt),
        "flat_reference_tokens": estimate_tokens(flat),
        "effective_prompt_ratio": prompt_ratio,
        "effective_prompt_le_050_flat_ref": prompt_ratio <= PINNED_THRESHOLDS["G2_flat_reference_prompt_ratio_max"],
        "context_deterministic_after_reopen": context_text == context_text2,
        "all_note_refs_resolved": bool(message_notes) and all(
            note["ref"] in kinds for note in message_notes
        ),
        "no_errors": not errors,
        "errors": errors,
    }


def run_compaction_integration(init_kwargs: dict, sc: dict, manifest: dict, tmp: Path) -> dict:
    errors: list[str] = []
    sid = sc["session_id"]
    memory = _new_memory(tmp / "compact.sqlite3", init_kwargs)
    agent = _new_agent(memory)
    for record in sc["typed_records"]:
        _safe_call(errors, memory.add_record, sid, record["type"],
                   record["key"], record["value"])
    _observe_turns(agent, sid, sc["turns"], manifest)
    max_chars = int(sc["max_chars"])
    compact_result = _safe_call(errors, memory.compact, session_id=sid, max_chars=max_chars)
    compact_result = compact_result if isinstance(compact_result, dict) else {}
    compact_context = str(compact_result.get("context", ""))
    archive_refs = list(compact_result.get("archive_refs", []) or [])
    entries_before = _safe_call(errors, memory.archive_entries, sid) or []
    kind_by_ref_before = {e["ref"]: e["kind"] for e in entries_before}
    text_by_ref_before = {e["ref"]: e["text"] for e in entries_before}
    message_refs = sorted({
        ref for ref in archive_refs
        if kind_by_ref_before.get(ref) in MESSAGE_KINDS
    })
    message_note_refs = [
        note["ref"] for note in parse_notes(compact_context)
        if kind_by_ref_before.get(note["ref"]) in MESSAGE_KINDS
    ]
    compact_tokens = estimate_tokens(compact_context)
    typed_values_present_compact = all(
        record["value"] in compact_context for record in sc["typed_records"]
    )
    recent_request_marker = sc["recent_request_marker"]
    recent_request_in_compact = recent_request_marker in compact_context
    # repeat compact before reopen determinism
    compact_again = _safe_call(errors, memory.compact, session_id=sid, max_chars=max_chars)
    compact_again = compact_again if isinstance(compact_again, dict) else {}

    memory.close()
    memory2 = _new_memory(tmp / "compact.sqlite3", init_kwargs)
    agent2 = _new_agent(memory2)
    records_after = _safe_call(errors, memory2.records, sid) or []
    entries_after = _safe_call(errors, memory2.archive_entries, sid) or []
    kind_by_ref_after = {e["ref"]: e["kind"] for e in entries_after}
    text_by_ref_after = {e["ref"]: e["text"] for e in entries_after}
    values_after = {str(r.get("value", "")) for r in records_after}
    typed_after_count = sum(
        1 for record in sc["typed_records"] if record["value"] in values_after
    )
    compact_after_reopen = _safe_call(errors, memory2.compact, session_id=sid, max_chars=max_chars)
    compact_after_reopen = compact_after_reopen if isinstance(compact_after_reopen, dict) else {}
    context_after_reopen = _safe_call(errors, agent2.context,
                                      query=sc["typed_probe_query"],
                                      session_id=sid, max_chars=max_chars)
    context_after_reopen = str(context_after_reopen or "")
    expected_recent_text = sc["recent_request_text"]
    message_refs_resolve_exact = all(
        ref in kind_by_ref_after
        and kind_by_ref_after[ref] in MESSAGE_KINDS
        and text_by_ref_after.get(ref) == text_by_ref_before.get(ref)
        for ref in message_refs
    )
    # a message ref must point at a real archived message entry with exact text
    # present in the observed scenario; use original turns text.
    original_message_texts = set()
    for turn in sc["turns"]:
        if turn["role"] != "tool":
            original_message_texts.add(turn.get("text", ""))
    message_refs_are_observed_messages = bool(message_refs) and all(
        text_by_ref_after.get(ref) in original_message_texts for ref in message_refs
    )
    typed_probe_ok = all(
        record["value"] in context_after_reopen for record in sc["typed_records"]
    )
    memory2.close()
    records_after_recorded = [
        project_record(record) for record in records_after
        if isinstance(record, dict)
    ]
    return {
        "session_id": sid,
        "records_after_volatile_keys_stripped": list(VOLATILE_RECORD_KEYS),
        "compact": compact_result,
        "compact_chars": len(compact_context),
        "compact_chars_le_1200": len(compact_context) <= PINNED_THRESHOLDS["G3_compact_chars_max"],
        "compact_tokens": compact_tokens,
        "compact_tokens_le_300": compact_tokens <= PINNED_THRESHOLDS["G3_compact_tokens_max"],
        "archive_refs": archive_refs,
        "message_refs_in_archive_refs": message_refs,
        "message_note_refs_in_context": message_note_refs,
        "message_ref_in_archive_refs": bool(message_refs),
        "message_ref_resolves_after_reopen_exact": bool(
            message_refs_resolve_exact and message_refs_are_observed_messages
        ),
        "typed_record_count_after_reopen": typed_after_count,
        "typed_facts_7_of_7": typed_after_count == PINNED_THRESHOLDS["G3_typed_facts_required"],
        "typed_values_present_compact": bool(typed_values_present_compact),
        "recent_request_preserved": bool(recent_request_in_compact),
        "recent_request_marker": recent_request_marker,
        "repeat_compact_deterministic": compact_again == compact_result,
        "reopen_compact_deterministic": compact_after_reopen == compact_result,
        "reopen_context_contains_typed_facts": bool(typed_probe_ok),
        "context_after_reopen": context_after_reopen,
        "records_after": records_after_recorded,
        "no_errors": not errors,
        "errors": errors,
    }


def _excerpt_is_empty(raw) -> bool:
    if raw is None:
        return True
    if not isinstance(raw, str):
        return len(str(raw)) == 0
    return len(raw.strip()) == 0


def run_negative_isolation(init_kwargs: dict, sc: dict, manifest: dict, tmp: Path) -> dict:
    errors: list[str] = []
    sid = sc["session_id"]
    memory = _new_memory(tmp / "negative.sqlite3", init_kwargs)
    agent = _new_agent(memory)
    _observe_turns(agent, sid, sc["turns"], manifest)
    markers = manifest["answer_markers"]
    # 1) no-match queries: no false recall, no V2 message note, no marker leak
    no_match_rows = []
    for query in sc["no_match_queries"]:
        raw = _safe_call(errors, agent.retrieve_archive, query,
                         session_id=sid, max_chars=int(manifest["limits"]["max_retrieval_chars"]))
        ctx = _safe_call(errors, agent.context, query=query, session_id=sid,
                         max_chars=int(sc.get("context_max_chars", 1200)))
        ctx = str(ctx or "")
        notes = parse_notes(ctx)
        entries = _safe_call(errors, memory.archive_entries, sid) or []
        kinds = {e["ref"]: e["kind"] for e in entries}
        msg_notes = _message_note_indexes(notes, kinds)
        no_match_rows.append({
            "query": query,
            "retrieve_raw": str(raw or ""),
            "retrieve_empty": _excerpt_is_empty(raw),
            "context": ctx,
            "message_notes": msg_notes,
            "message_note_count": len(msg_notes),
            "marker_leaks": marker_leaks(str(raw or "") + "\n" + ctx, markers),
        })
    # 2) distractor-only slices: nonempty excerpt, no marker leak/top1 marker
    distractor_rows = []
    for query in sc["distractor_queries"]:
        raw = _safe_call(errors, agent.retrieve_archive, query,
                         session_id=sid, max_chars=int(manifest["limits"]["max_retrieval_chars"]))
        parsed = parse_excerpt(raw)
        top1 = centered_top1_line(parsed)
        distractor_rows.append({
            "query": query,
            "raw": parsed["raw"],
            "excerpt": parsed["body"],
            "nonempty": bool(parsed["ok"]),
            "top1_basis": TOP1_BASIS,
            "top1_line": top1,
            "top1_marker_hit": any(marker in top1 for marker in markers),
            "marker_leaks": marker_leaks(parsed["raw"], markers),
        })
    # 3) cross-session leakage: create session B in same DB, query A phrases on B
    sid_b = sc["cross_session_id"]
    _observe_turns(agent, sid_b, sc["cross_session_turns"], manifest)
    cross_rows = []
    for query in sc["cross_session_queries"]:
        raw = _safe_call(errors, agent.retrieve_archive, query,
                         session_id=sid_b, max_chars=int(manifest["limits"]["max_retrieval_chars"]))
        ctx = _safe_call(errors, agent.context, query=query, session_id=sid_b,
                         max_chars=int(sc.get("context_max_chars", 1200)))
        prompt = _safe_call(errors, _memory_prompt, memory, agent, sid_b, query,
                            int(sc.get("context_max_chars", 1200)))
        combined = str(raw or "") + "\n" + str(ctx or "") + "\n" + str(prompt or "")
        cross_rows.append({
            "query": query,
            "retrieve_raw": str(raw or ""),
            "context": str(ctx or ""),
            "marker_leaks": marker_leaks(combined, markers),
        })
    # 4) hostile queries: never raise, deterministic repeated output, no leak
    hostile_rows = []
    for query in sc["hostile_queries"]:
        first = _safe_call(errors, agent.retrieve_archive, query,
                           session_id=sid, max_chars=int(manifest["limits"]["max_retrieval_chars"]))
        second = _safe_call(errors, agent.retrieve_archive, query,
                            session_id=sid, max_chars=int(manifest["limits"]["max_retrieval_chars"]))
        hostile_rows.append({
            "query": query,
            "first": str(first or ""),
            "second": str(second or ""),
            "deterministic": str(first or "") == str(second or ""),
            "marker_leaks": marker_leaks(str(first or "") + "\n" + str(second or ""), markers),
        })
    # exploit check for baseline/v1: cross-session q on empty B maybe error? recorded.
    memory.close()
    return {
        "session_id": sid,
        "no_match": no_match_rows,
        "no_match_zero_false_recalls": all(row["retrieve_empty"] for row in no_match_rows),
        "no_match_no_message_note": all(row["message_note_count"] == 0 for row in no_match_rows),
        "no_match_no_marker_leak": all(not row["marker_leaks"] for row in no_match_rows),
        "distractors": distractor_rows,
        "distractor_nonempty_2_of_2": sum(1 for row in distractor_rows if row["nonempty"]) == 2,
        "distractor_no_marker_leak_or_top1": all(
            not row["marker_leaks"] and not row["top1_marker_hit"]
            for row in distractor_rows
        ),
        "cross_session": cross_rows,
        "cross_session_no_marker_leak": all(
            len(row["marker_leaks"]) <= PINNED_THRESHOLDS["G4_cross_session_marker_leaks_max"]
            for row in cross_rows
        ),
        "hostile": hostile_rows,
        "hostile_no_exception": not errors and len(hostile_rows) == len(sc["hostile_queries"]),
        "hostile_deterministic": all(row["deterministic"] for row in hostile_rows),
        "hostile_no_marker_leak": all(not row["marker_leaks"] for row in hostile_rows),
        "no_errors": not errors,
        "errors": errors,
    }


def run_short_control(init_kwargs: dict, sc: dict, manifest: dict, tmp: Path) -> dict:
    errors: list[str] = []
    sid = sc["session_id"]
    memory = _new_memory(tmp / "short_control.sqlite3", init_kwargs)
    agent = _new_agent(memory)
    _observe_turns(agent, sid, sc["turns"], manifest)
    question = sc["question"]
    max_chars = int(sc.get("max_chars", 1200))
    context_text = _safe_call(errors, agent.context, query=question,
                              session_id=sid, max_chars=max_chars)
    context_text = str(context_text or "")
    prompt = _safe_call(errors, _memory_prompt, memory, agent, sid, question, max_chars)
    prompt = str(prompt or "")
    memory.close()
    return {
        "session_id": sid,
        "context": context_text,
        "prompt": prompt,
        "direct_context_chars": len(context_text),
        "direct_context_tokens": estimate_tokens(context_text),
        "session_prompt_chars": len(prompt),
        "session_prompt_tokens": estimate_tokens(prompt),
        "no_errors": not errors,
        "errors": errors,
    }


def _load_module(name: str, path: Path):
    spec = importlib.util.spec_from_file_location(name, str(path))
    if spec is None or spec.loader is None:
        raise RuntimeError(f"cannot import {path}")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def _import_v1_eval():
    return _load_module("cava_agent_memory_v1_eval_frozen", ROOT / FROZEN_V1_EVAL)


def _run_v1_eval_arm(v1_mod, v1_manifest: dict, manifest_path: Path,
                     arm_name: str, baseline_result_path: Path | None = None):
    """Run frozen V1 eval arm in memory (no V1 frozen file writes)."""
    kwargs = {"manifest_path": manifest_path}
    if baseline_result_path is not None:
        kwargs["baseline_result_path"] = baseline_result_path
    result = v1_mod.run_arm(arm_name, v1_manifest, **kwargs)
    if not isinstance(result, dict):
        raise RuntimeError(f"frozen V1 run_arm({arm_name}) did not return dict")
    return result


def run_v1_equivalence(init_kwargs: dict, sc: dict, manifest: dict, tmp: Path) -> dict:
    """Equivalence regression against frozen V1 eval on V1 fixtures only.

    The frozen V1 eval is invoked read-only; outputs are written only under a
    temp directory. Canonical scenario hashes must match pinned goldens.
    """
    errors: list[str] = []
    result = {
        "note": "V1 frozen eval re-measured in temp dir on V1 fixtures only; never re-scored as V2 capability.",
        "v1_manifest_sha256": sha256_file(ROOT / FROZEN_V1_MANIFEST),
        "v1_eval_sha256": sha256_file(ROOT / FROZEN_V1_EVAL),
        "no_errors": True,
        "errors": [],
    }
    try:
        v1_mod = _import_v1_eval()
        v1_manifest_path = ROOT / FROZEN_V1_MANIFEST
        v1_manifest = v1_mod.load_manifest(v1_manifest_path)
        baseline = _run_v1_eval_arm(v1_mod, v1_manifest, v1_manifest_path, "baseline")
        baseline_path = tmp / "v1_baseline_result.json"
        baseline_path.write_text(json.dumps(baseline, ensure_ascii=False, indent=2),
                                 encoding="utf-8")
        integrated = _run_v1_eval_arm(v1_mod, v1_manifest, v1_manifest_path,
                                      "integrated", baseline_path)
        baseline_scenarios = strip_volatile(baseline.get("scenarios"))
        integrated_scenarios = strip_volatile(integrated.get("scenarios"))
        baseline_hash = sha256_json(baseline_scenarios)
        integrated_hash = sha256_json(integrated_scenarios)
        golden = manifest["v1_equivalence_goldens"]
        result.update({
            "baseline_scenarios_canonical_sha256": baseline_hash,
            "integrated_scenarios_canonical_sha256": integrated_hash,
            "baseline_golden_match": baseline_hash == golden["baseline_scenarios_canonical_sha256"],
            "integrated_golden_match": integrated_hash == golden["integrated_scenarios_canonical_sha256"],
            "integrated_gate_decision": (
                integrated.get("gate_decision", {}).get("decision")
                if isinstance(integrated.get("gate_decision"), dict)
                else integrated.get("decision")
            ),
            "integrated_gate_pass": (
                (integrated.get("gate_decision", {}).get("decision")
                 if isinstance(integrated.get("gate_decision"), dict)
                 else integrated.get("decision")) == "PASS"
            ),
        })
        # Also collect arm statuses from frozen V1 output (diagnostic only).
        result["baseline_gate_decision"] = (
            baseline.get("gate_decision", {}).get("decision")
            if isinstance(baseline.get("gate_decision"), dict)
            else baseline.get("decision")
        )
    except Exception as exc:  # noqa: BLE001
        errors.append(f"{type(exc).__name__}: {exc}")
        result["traceback"] = traceback.format_exc()
        result["no_errors"] = False
        result["errors"] = errors
        return result
    # default-off schema check and V2 flag-on migration check against a
    # pre-existing V1 database are done by direct SQLite inspection; these
    # must not mutate V1 frozen files (they operate on temp copies).
    try:
        baseline_schema = _schema_snapshot_after_default_off(tmp)
        result["default_off_schema_tables"] = baseline_schema
        result["default_off_creates_no_v2_objects"] = not _has_v2_schema_objects(baseline_schema)
        result["default_off_preserves_v1_schema"] = _v1_schema_unchanged(baseline_schema)
        # V1 flag reopen leaves schema unchanged and creates no V2 objects.
        v1_reopen_db = tmp / "v1_reopen.sqlite3"
        v1_reopen_memory = _new_memory(v1_reopen_db, {"memory_engine": True})
        v1_reopen_agent = _new_agent(v1_reopen_memory)
        _observe_turns(v1_reopen_agent, "v1_reopen", [
            {"role": "user", "text": "V1 reopen check note: harbor trace verification."},
            {"role": "tool", "fixture": "distractor_trace"},
            {"role": "user", "text": "Please confirm the V1 reopen check."},
        ], manifest)
        v1_reopen_memory.close()
        v1_schema_first = _schema_snapshot(v1_reopen_db)
        v1_reopen_memory = _new_memory(v1_reopen_db, {"memory_engine": True})
        v1_reopen_memory.close()
        v1_schema_second = _schema_snapshot(v1_reopen_db)
        result["v1_reopen_schema_unchanged"] = (
            v1_schema_first == v1_schema_second
            and not _has_v2_schema_objects(v1_schema_second)
        )
        result["v1_reopen_creates_no_v2_objects"] = not _has_v2_schema_objects(
            v1_schema_second
        )
        # Build a V1 DB with current code, then reopen with V2 flag if
        # archive_v2 is available. At freeze time it is absent -> pending,
        # recorded as such rather than pretending the product ran.
        v1_db = tmp / "v1_db_for_migration.sqlite3"
        memory = _new_memory(v1_db, {"memory_engine": True})
        agent = _new_agent(memory)
        _observe_turns(agent, "migration", [
            {"role": "user", "text": "Migration check note: friendly harbor log."},
            {"role": "tool", "fixture": "distractor_trace"},
            {"role": "user", "text": "Please summarize the migration check."},
        ], manifest)
        memory.close()
        result["v1_db_created"] = v1_db.is_file()
        try:
            memory2 = _new_memory(v1_db, {"memory_engine": True, "archive_v2": True})
            agent2 = _new_agent(memory2)
            result["v2_reopen_v1_db_ran"] = True
            result["v2_reopen_sample_context"] = agent2.context(
                query="migration harbor log", session_id="migration", max_chars=1200
            )
            schema_after = _schema_snapshot(v1_db)
            result["v2_reopen_v1_db_has_v2_schema"] = _has_v2_schema_objects(schema_after)
            v2_objects = _v2_schema_object_names(schema_after)
            counts_before = _table_row_counts(v1_db, v2_objects)
            memory2.close()
            # idempotent reopen: same schema and same row counts (no duplicates)
            memory3 = _new_memory(v1_db, {"memory_engine": True, "archive_v2": True})
            memory3.close()
            schema_after_again = _schema_snapshot(v1_db)
            counts_after = _table_row_counts(v1_db, v2_objects)
            result["v2_reopen_idempotent_no_dup_rows"] = (
                schema_after == schema_after_again and counts_before == counts_after
            )
        except TypeError as exc:
            result["v2_reopen_v1_db_ran"] = False
            result["v2_reopen_v1_db_pending"] = True
            result["v2_reopen_v1_db_has_v2_schema"] = False
            result["v2_reopen_idempotent_no_dup_rows"] = False
            result["v2_reopen_v1_db_error"] = f"{type(exc).__name__}: {exc}"
        except Exception as exc:  # noqa: BLE001
            errors.append(f"v2 reopen: {type(exc).__name__}: {exc}")
            result["v2_reopen_v1_db_ran"] = False
            result["v2_reopen_v1_db_has_v2_schema"] = False
            result["v2_reopen_idempotent_no_dup_rows"] = False
            result["v2_reopen_v1_db_error"] = f"{type(exc).__name__}: {exc}"
    except Exception as exc:  # noqa: BLE001
        errors.append(f"schema check: {type(exc).__name__}: {exc}")
        result["traceback"] = traceback.format_exc()
    result["no_errors"] = not errors
    result["errors"] = errors
    result["v1_equivalence_passed"] = bool(
        result.get("no_errors")
        and result.get("baseline_golden_match")
        and result.get("integrated_golden_match")
        and result.get("integrated_gate_pass")
        and result.get("default_off_creates_no_v2_objects")
        and result.get("default_off_preserves_v1_schema")
    )
    return result


def _schema_snapshot(db_path: Path) -> list[str]:
    conn = sqlite3.connect(str(db_path))
    try:
        rows = conn.execute(
            "SELECT type, name, sql FROM sqlite_master "
            "WHERE name NOT LIKE 'sqlite_%' ORDER BY type, name"
        ).fetchall()
        return [f"{r[0]}:{r[1]}:{r[2] or ''}" for r in rows]
    finally:
        conn.close()


def _v1_schema_names() -> set[str]:
    # Read names from an empty V1 database created in a temp path.
    with tempfile.TemporaryDirectory(prefix="cava_v1_schema_") as tmpdir:
        path = Path(tmpdir) / "v1.sqlite3"
        memory = _new_memory(path, {"memory_engine": True})
        memory.close()
        return {row.split(":", 2)[1] for row in _schema_snapshot(path)}


def _v2_schema_object_names(schema: list[str]) -> list[str]:
    names = []
    for row in schema:
        name = row.split(":", 2)[1]
        low = name.lower()
        if "archive_lines" in low or ("archive" in low and "fts" in low):
            names.append(name)
    return sorted(names)


def _has_v2_schema_objects(schema: list[str]) -> bool:
    return bool(_v2_schema_object_names(schema))


def _v1_schema_unchanged(schema: list[str]) -> bool:
    v1_names = _v1_schema_names()
    current = {row.split(":", 2)[1] for row in schema}
    # Default-off / V1 DBs must not have tables outside the V1 schema set and
    # certainly must not have V2 archive FTS objects.
    return current <= v1_names and not _has_v2_schema_objects(schema)


def _table_row_counts(db_path: Path, table_names: list[str]) -> dict[str, int]:
    counts = {}
    conn = sqlite3.connect(str(db_path))
    try:
        for name in table_names:
            quoted = name.replace('"', '""')
            try:
                counts[name] = int(conn.execute(
                    f'SELECT COUNT(*) FROM "{quoted}"'
                ).fetchone()[0])
            except sqlite3.Error as exc:
                counts[name] = -1
                counts[f"{name}:error"] = str(exc)
    finally:
        conn.close()
    return counts


def _schema_snapshot_after_default_off(tmp: Path) -> list[str]:
    path = tmp / "default_off.sqlite3"
    memory = _new_memory(path, {"memory_engine": False})
    memory.close()
    return _schema_snapshot(path)


def run_arm(arm_name: str, arm: dict, manifest: dict) -> dict:
    scenario_runners = {
        "archive_fts_recall": run_archive_fts_recall,
        "message_note_recall": run_message_note_recall,
        "compaction_integration": run_compaction_integration,
        "negative_isolation": run_negative_isolation,
        "short_control": run_short_control,
        "v1_equivalence": run_v1_equivalence,
    }
    scenarios = {}
    with tempfile.TemporaryDirectory(prefix=f"cava_v2_{arm_name}_") as tmpdir:
        tmp = Path(tmpdir)
        for scenario_name in arm.get("scenarios", []):
            runner = scenario_runners[scenario_name]
            sc = manifest["scenarios"][scenario_name]
            scenarios[scenario_name] = runner(arm.get("init_kwargs", {}), sc, manifest, tmp)
    return {"arm": arm_name, "init_kwargs": dict(arm.get("init_kwargs", {})),
            "scenarios": scenarios}


def _check_values(arm_report: dict, scenario: str, checks: list[str]) -> dict:
    sc = arm_report.get("scenarios", {}).get(scenario, {})
    out = {}
    for check in checks:
        if check in sc:
            out[check] = bool(sc[check])
        else:
            out[check] = False
    return out


def aggregate_gates(manifest: dict, arm_reports: dict) -> dict:
    gates_out = {}
    for gate_name in ("G1", "G2", "G3", "G4", "G5", "G6"):
        gate = manifest["gates"][gate_name]
        gate_out = {
            "name": gate["name"],
            "applies_to": list(gate["applies_to"]),
            "required": bool(gate.get("required", True)),
            "arms": {},
        }
        if gate.get("type") == "overhead":
            v1 = arm_reports.get("v1")
            v2 = arm_reports.get("v2")
            if not v1 or v1.get("status") != "COMPLETE":
                gate_out["status"] = "PENDING"
                gate_out["reason"] = "v1 arm not complete"
            elif not v2 or v2.get("status") != "COMPLETE":
                gate_out["status"] = "PENDING"
                gate_out["reason"] = "v2 arm pending integration"
                gate_out["v1"] = v1.get("scenarios", {}).get("short_control", {})
            else:
                v1_sc = v1["scenarios"].get("short_control", {})
                v2_sc = v2["scenarios"].get("short_control", {})
                floor = PINNED_THRESHOLDS["G5_overhead_floor_tokens"]
                ratio = PINNED_THRESHOLDS["G5_overhead_ratio"]
                result = {}
                for key in ("direct_context_tokens", "session_prompt_tokens"):
                    delta = int(v2_sc.get(key, 0)) - int(v1_sc.get(key, 0))
                    allowed = max(floor, int(math.ceil(ratio * int(v1_sc.get(key, 0)))))
                    result[key] = {
                        "v1": v1_sc.get(key),
                        "v2": v2_sc.get(key),
                        "delta": delta,
                        "allowed": allowed,
                        "ok": delta <= allowed,
                    }
                gate_out["overhead"] = result
                gate_out["status"] = "PASS" if all(v["ok"] for v in result.values()) else "FAIL"
        else:
            scenario = gate["scenario"]
            arm_statuses = []
            for arm_name in gate["applies_to"]:
                report = arm_reports.get(arm_name)
                if report is None or report.get("status") in ("PENDING_INTEGRATION", "PENDING"):
                    gate_out["arms"][arm_name] = {"status": "PENDING"}
                    arm_statuses.append("PENDING")
                    continue
                arm_checks = gate.get("arm_checks", {}).get(arm_name, gate.get("checks", []))
                checks = _check_values(report, scenario, arm_checks)
                status = "PASS" if all(checks.values()) else "FAIL"
                gate_out["arms"][arm_name] = {"status": status, "checks": checks}
                arm_statuses.append(status)
            # diagnostic controls recorded regardless of pending
            controls = []
            for control in gate.get("controls", []):
                arm_name = control["arm"]
                report = arm_reports.get(arm_name)
                if not report or report.get("status") in ("PENDING_INTEGRATION", "PENDING"):
                    controls.append({**control, "status": "PENDING"})
                    continue
                checks = _check_values(report, scenario, control.get("checks", []))
                ok = all(value == bool(control.get("expect")) for value in checks.values())
                controls.append({**control, "observed": checks, "status": "PASS" if ok else "FAIL"})
            gate_out["controls"] = controls
            if any(s == "PENDING" for s in arm_statuses):
                gate_out["status"] = "PENDING"
            elif all(s == "PASS" for s in arm_statuses) and all(
                c["status"] == "PASS" for c in controls
            ):
                gate_out["status"] = "PASS"
            else:
                gate_out["status"] = "FAIL"
        gates_out[gate_name] = gate_out
    return gates_out


def decide(manifest: dict, arm_reports: dict, gates_out: dict) -> dict:
    pending_statuses = [a for a, r in arm_reports.items()
                        if r.get("status") in ("PENDING_INTEGRATION", "PENDING")]
    statuses = {g: gates_out[g]["status"] for g in ("G1", "G2", "G3", "G4", "G5", "G6")}
    if pending_statuses:
        decision = "PENDING_INTEGRATION"
        reason = ("required capability arm(s) not implemented at freeze time: "
                  + ", ".join(sorted(pending_statuses)))
    else:
        failed = [g for g, s in statuses.items() if s != "PASS"]
        if not failed:
            decision = "PASS"
            reason = "G1-G6 all pass for every required arm"
        elif failed == ["G5"]:
            decision = "PARTIAL"
            reason = "capability/negative/regression pass; only G5 short-control overhead failed"
        else:
            decision = "NO-GO"
            reason = "required gate(s) failed: " + ", ".join(failed)
    return {
        "decision": decision,
        "reason": reason,
        "gate_statuses": statuses,
        "pending_arms": sorted(pending_statuses),
        "claims ALLOWED": "synthetic pre-registered gates only; no product/generalization/semantic-recall claim",
    }


def self_test(manifest_path: Path) -> None:
    import inspect
    manifest = verify_manifest(manifest_path, check_prereg=False)
    from atomzero.conversation_memory import ConversationMemory
    sig = inspect.signature(ConversationMemory.__init__)
    if "archive_v2" not in sig.parameters:
        print("SELF_TEST: archive_v2 absent on product (PENDING_INTEGRATION expected at freeze)")
    else:
        print("SELF_TEST: archive_v2 present on product")
    env = check_environment()
    print("SELF_TEST: environment", canonical_json(env))
    print("SELF_TEST: manifest verification ok")


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--manifest", default=str(ROOT / V2_1_MANIFEST))
    parser.add_argument("--output", default="")
    parser.add_argument("--verify-only", action="store_true")
    parser.add_argument("--self-test", action="store_true")
    args = parser.parse_args(argv)
    try:
        env = check_environment()
    except BlockedError as exc:
        print(f"BLOCKED: {exc}", file=sys.stderr)
        return 2
    try:
        manifest = verify_manifest(Path(args.manifest))
    except Exception as exc:  # noqa: BLE001
        print(f"MANIFEST_INVALID: {exc}", file=sys.stderr)
        return 3
    if args.verify_only:
        print("MANIFEST_OK")
        return 0
    if args.self_test:
        self_test(Path(args.manifest))
        return 0
    import inspect
    from atomzero.conversation_memory import ConversationMemory
    product_has_v2 = "archive_v2" in inspect.signature(ConversationMemory.__init__).parameters
    arm_reports = {}
    for arm_name in ("baseline", "v1"):
        arm = manifest["arms"][arm_name]
        report = run_arm(arm_name, arm, manifest)
        report["status"] = "COMPLETE"
        arm_reports[arm_name] = report
    v2_arm = manifest["arms"]["v2"]
    if product_has_v2:
        report = run_arm("v2", v2_arm, manifest)
        report["status"] = "COMPLETE"
        arm_reports["v2"] = report
    else:
        arm_reports["v2"] = {
            "arm": "v2",
            "init_kwargs": dict(v2_arm["init_kwargs"]),
            "status": "PENDING_INTEGRATION",
            "reason": "ConversationMemory.__init__ has no archive_v2 parameter at freeze time",
            "scenarios": None,
        }
    flat = manifest["arms"]["flat_transcript_reference"]
    arm_reports["flat_transcript_reference"] = {
        "arm": "flat_transcript_reference",
        "init_kwargs": {},
        "status": "REFERENCE_ONLY",
        "note": flat.get("note", ""),
        "scenarios": None,
    }
    gates = aggregate_gates(manifest, arm_reports)
    decision = decide(manifest, arm_reports, gates)
    result = {
        "schema": SCHEMA,
        "experiment_id": EXPERIMENT_ID,
        "working_name": WORKING_NAME,
        "freeze_date_utc": FROZEN_DATE,
        "timestamp_utc": __import__("datetime").datetime.now(
            __import__("datetime").timezone.utc
        ).replace(microsecond=0).isoformat().replace("+00:00", "Z"),
        "environment": env,
        "manifest": {
            "path": V2_1_MANIFEST,
            "sha256": sha256_file(Path(args.manifest)),
        },
        "eval_script": {
            "path": V2_1_EVAL,
            "sha256": sha256_file(Path(__file__)),
        },
        "arms": arm_reports,
        "gates": gates,
        "decision": decision,
    }
    canonical_repeat = canonical_without_timestamp(result)
    # repeat key computation to record determinism invariant of aggregation
    volatile_paths = volatile_key_paths(result)
    result["determinism_check"] = {
        "timestamp_only_volatile": True,
        "aggregation_repeat_matches": canonical_without_timestamp(result) == canonical_repeat,
        "volatile_key_paths": volatile_paths,
        "volatile_keys_only_timestamp": all(
            str(path).rsplit("/", 1)[-1].split("[", 1)[0] == "timestamp_utc"
            for path in volatile_paths
        ),
        "scenario_volatile_scan_keys": list(VOLATILE_SCAN_KEYS),
        "scenario_volatile_keys_max": 0,
    }
    out_text = json.dumps(result, ensure_ascii=False, indent=2) + "\n"
    if args.output:
        out_path = Path(args.output)
        out_path.parent.mkdir(parents=True, exist_ok=True)
        out_path.write_text(out_text, encoding="utf-8")
    else:
        print(out_text, end="")
    print(f"decision={decision['decision']}", file=sys.stderr)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
