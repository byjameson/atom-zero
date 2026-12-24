#!/usr/bin/env python3
"""Agent Memory Gate V1: deterministic, CPU-only eval harness (no LLM/network).

Pre-registered evaluation for the Cava Agent memory branch
(``research/cava-agent-memory-v1``, base ``df433097``). It exercises the public
``CavaAgent`` / ``ConversationMemory`` / ``AgentSession`` APIs with scripted
turns and static frozen fixtures. Nothing here calls a model, the network or a
Node runtime.

Arms
----
``baseline``
    Current product code: ``ConversationMemory(path)`` + ``CavaAgent``.
``integrated``
    Opt-in memory engine contract frozen in the manifest:
    ``ConversationMemory(path, memory_engine=True)`` + ``CavaAgent`` exposing
    ``retrieve_archive(...)`` and ``compact(...)``. On the pre-integration
    baseline those hooks are missing, so the integrated arm is reported as
    unavailable instead of being faked.

What is measured
----------------
* ``direct_context``: ``agent.context(question, session_id=..., max_chars=4000)``
  (the facade context compiler at its default budget).
* ``session_prompt``: ``AgentSession._prompt_with_context(question)`` after
  ``agent.wire_session_context()`` using a real ``AgentSession`` constructed
  with ``model=None, tokenizer=None`` (the actual model-facing prompt path,
  which caps the injected context at ``context_max_chars=1200``).
* ``archive_retrieval``: ``agent.retrieve_archive(question, ..., max_chars=600)``
  when the integrated contract exists (a scripted tool retrieval, not an LLM).
* Token estimate: ``ceil(len(text) / 4)`` over Python ``str`` code points.

Usage
-----
``python research/agent_memory_eval.py --arm baseline``
``python research/agent_memory_eval.py --arm integrated`` (after implementation)
``python research/agent_memory_eval.py --verify-only``
"""
from __future__ import annotations

import argparse
import hashlib
import inspect
import json
import math
import platform
import sqlite3
import sys
import tempfile
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SRC = ROOT / "src"
if str(SRC) not in sys.path:
    sys.path.insert(0, str(SRC))

MANIFEST_PATH = ROOT / "research" / "agent_memory_v1_eval_manifest.json"
DEFAULT_BASELINE_PATH = (
    ROOT / "research" / "results" / "agent_memory_v1_baseline.json")
DEFAULT_INTEGRATED_PATH = (
    ROOT / "research" / "results" / "agent_memory_v1_integrated.json")

SCENARIO_NAMES = (
    "long_tool_output",
    "compaction_reconstruction",
    "cross_session_recall",
    "short_control",
)


# ---------------------------------------------------------------- primitives
def estimate_tokens(text: str) -> int:
    """Frozen estimator: ``ceil(len(text) / 4)`` over code points."""
    return (len(str(text)) + 3) // 4


def sha256_bytes(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def sha256_file_lf(path: Path) -> str:
    """SHA-256 after normalizing CRLF to LF."""
    data = Path(path).read_bytes().replace(b"\r\n", b"\n")
    return sha256_bytes(data)


def utc_timestamp() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


def load_manifest(path: Path = MANIFEST_PATH) -> dict:
    return json.loads(Path(path).read_text(encoding="utf-8"))


def verify_manifest_fixtures(manifest: dict, root: Path = ROOT) -> dict[str, str]:
    """Fail closed unless frozen fixture bytes/lines/markers match the manifest."""
    problems: list[str] = []
    loaded: dict[str, str] = {}
    for fixture_id, spec in manifest["fixtures"].items():
        path = Path(root) / spec["path"]
        if not path.is_file():
            problems.append(f"{fixture_id}: missing {spec['path']}")
            continue
        # Manifest pins are LF-normalized so a Windows CRLF checkout cannot
        # change fixture bytes, lengths or metrics.
        data = path.read_bytes().replace(b"\r\n", b"\n")
        try:
            text = data.decode("utf-8")
        except UnicodeDecodeError as exc:
            problems.append(f"{fixture_id}: not utf-8 ({exc})")
            continue
        if len(data) != spec["bytes"]:
            problems.append(
                f"{fixture_id}: bytes {len(data)} != {spec['bytes']}")
        if sha256_bytes(data) != spec["sha256"]:
            problems.append(f"{fixture_id}: sha256 mismatch")
        lines = text.splitlines()
        if len(lines) != spec["lines"]:
            problems.append(
                f"{fixture_id}: lines {len(lines)} != {spec['lines']}")
        line_no = int(spec["marker_line"])
        if not (1 <= line_no <= len(lines)) or lines[line_no - 1] != spec["marker"]:
            problems.append(
                f"{fixture_id}: marker line {line_no} mismatch")
        loaded[fixture_id] = text
    if problems:
        raise ValueError(
            "frozen manifest fixture verification failed: "
            + "; ".join(problems))
    return loaded


def _import_worktree_atomzero():
    import atomzero
    from atomzero.agent_runtime import AgentSession
    from atomzero.cava_agent import CavaAgent
    from atomzero.conversation_memory import ConversationMemory

    module_file = Path(atomzero.__file__).resolve()
    try:
        relative = module_file.relative_to(ROOT.resolve()).as_posix()
    except ValueError as exc:
        raise RuntimeError(
            f"atomzero was imported from outside this worktree: {module_file}"
        ) from exc
    return {
        "CavaAgent": CavaAgent,
        "ConversationMemory": ConversationMemory,
        "AgentSession": AgentSession,
        "atomzero_module": relative,
    }


def environment_info(mods: dict) -> dict:
    return {
        "python_version": platform.python_version(),
        "python_implementation": platform.python_implementation(),
        "platform_system": platform.system(),
        "platform_machine": platform.machine(),
        "sqlite_version": sqlite3.sqlite_version,
        "atomzero_module": mods["atomzero_module"],
        "network_used": False,
        "llm_used": False,
        "node_used": False,
    }


# --------------------------------------------------------------- contracts
def contract_status(mods: dict) -> dict:
    """Detect whether the frozen integrated-arm API contract exists."""
    missing: list[str] = []
    try:
        params = inspect.signature(
            mods["ConversationMemory"].__init__).parameters
        if "memory_engine" not in params:
            missing.append("ConversationMemory.__init__(memory_engine=...)")
    except (TypeError, ValueError):
        missing.append("ConversationMemory.__init__ signature")
    for name in ("retrieve_archive", "compact"):
        if not callable(getattr(mods["CavaAgent"], name, None)):
            missing.append(f"CavaAgent.{name}")
    return {"available": not missing, "missing": missing}


def make_agent(arm: str, db_path: str, mods: dict):
    CavaAgent = mods["CavaAgent"]
    ConversationMemory = mods["ConversationMemory"]
    if arm == "baseline":
        memory = ConversationMemory(str(db_path))
    elif arm == "integrated":
        memory = ConversationMemory(str(db_path), memory_engine=True)
    else:
        raise ValueError(f"unknown arm: {arm}")
    agent = CavaAgent(memory=memory)
    return agent, memory


def build_agent_session(agent, session_id: str, tmpdir: str, mods: dict):
    """Attach a real model-less AgentSession and wire the current context path."""
    session = mods["AgentSession"](
        session_id,
        Path(tmpdir) / "agent_session_memory.json",
        model=None,
        tokenizer=None,
    )
    agent.session = session
    agent.wire_session_context(session_id=session_id)
    return session


def safe_retrieve(agent, query: str, session_id: str, max_chars: int):
    """Call the optional archive retrieval hook; never crash the eval."""
    fn = getattr(agent, "retrieve_archive", None)
    if not callable(fn):
        return "", None
    try:
        value = fn(query, session_id=session_id, max_chars=max_chars)
    except Exception as exc:  # noqa: BLE001 - recorded as a failed check
        return "", f"{type(exc).__name__}: {exc}"
    if value is None:
        return "", None
    return str(value), None


def resolve_turns(turns: list[dict], fixtures: dict[str, str]) -> list[dict]:
    resolved: list[dict] = []
    for turn in turns:
        item = {
            "role": turn["role"],
            "text": (fixtures[turn["fixture"]] if "fixture" in turn
                     else str(turn["text"])),
        }
        for key in ("label", "source"):
            if key in turn:
                item[key] = turn[key]
        resolved.append(item)
    return resolved


def apply_turns(agent, session_id: str, turns: list[dict]) -> None:
    for turn in turns:
        role = turn["role"]
        if role == "user":
            agent.observe("user", turn["text"], session_id=session_id)
        elif role == "assistant":
            agent.observe(
                "assistant", turn["text"], session_id=session_id,
                source=turn.get("source", "agent"))
        elif role == "tool":
            agent.observe(
                "tool", turn["text"], session_id=session_id, source="tool")
        else:
            raise ValueError(f"unknown turn role: {role}")


def flat_reference(turns: list[dict], question: str) -> str:
    """Non-product reference: full transcript replay + question, verbatim."""
    parts = [f"{turn['role']}: {turn['text']}" for turn in turns]
    parts.append(f"user: {question}")
    return "\n".join(parts)


# --------------------------------------------------------------- scenarios
def run_long_tool_output(arm: str, manifest: dict, fixtures: dict[str, str],
                         mods: dict) -> dict:
    sc = manifest["scenarios"]["long_tool_output"]
    limits = manifest["limits"]
    thresholds = manifest["thresholds"]["long_tool_output"]
    sid = sc["session_id"]
    turns = resolve_turns(sc["turns"], fixtures)
    rows: list[dict] = []
    with tempfile.TemporaryDirectory(prefix="cava_mem_v1_a_") as td:
        agent, memory = make_agent(arm, ":memory:", mods)
        try:
            apply_turns(agent, sid, turns)
            session = build_agent_session(agent, sid, td, mods)
            for query in sc["questions"]:
                question = query["question"]
                marker = query["expected_marker"]
                direct = str(agent.context(
                    question, session_id=sid,
                    max_chars=limits["direct_context_max_chars"]))
                prompt = str(session._prompt_with_context(question))
                retrieval, retrieval_error = safe_retrieve(
                    agent, question, sid,
                    limits["archive_retrieval_max_chars"])
                flat = flat_reference(turns, question)

                recovery_direct = marker in direct
                recovery_prompt = marker in prompt
                recovery_retrieval = marker in retrieval
                recovery_paths = [
                    name for name, ok in (
                        ("direct_context", recovery_direct),
                        ("session_prompt", recovery_prompt),
                        ("archive_retrieval", recovery_retrieval),
                    ) if ok
                ]
                effective_context = len(direct) + len(retrieval)
                effective_prompt = len(prompt) + len(retrieval)
                rows.append({
                    "id": query["id"],
                    "question": question,
                    "expected_marker": marker,
                    "fixture": query.get("fixture"),
                    "marker_line": query.get("marker_line"),
                    "direct_context_chars": len(direct),
                    "direct_context_tokens": estimate_tokens(direct),
                    "direct_context_truncated": direct.endswith("[truncated]"),
                    "session_prompt_chars": len(prompt),
                    "session_prompt_tokens": estimate_tokens(prompt),
                    "retrieval_chars": len(retrieval),
                    "retrieval_tokens": estimate_tokens(retrieval),
                    "retrieval_error": retrieval_error,
                    "effective_context_chars": effective_context,
                    "effective_context_tokens": (effective_context + 3) // 4,
                    "effective_prompt_chars": effective_prompt,
                    "effective_prompt_tokens": (effective_prompt + 3) // 4,
                    "recovery_direct_context": recovery_direct,
                    "recovery_session_prompt": recovery_prompt,
                    "recovery_archive_retrieval": recovery_retrieval,
                    "recovery_effective": bool(recovery_paths),
                    "recovery_paths": recovery_paths,
                    "flat_reference_chars": len(flat),
                    "flat_reference_tokens": estimate_tokens(flat),
                })
        finally:
            try:
                memory.close()
            except Exception:  # noqa: BLE001
                pass

    def total(key: str) -> int:
        return sum(int(row[key]) for row in rows)

    metrics = {
        "question_count": len(rows),
        "recovery_pass_count": sum(
            1 for row in rows if row["recovery_effective"]),
        "direct_context_recovery_count": sum(
            1 for row in rows if row["recovery_direct_context"]),
        "session_prompt_recovery_count": sum(
            1 for row in rows if row["recovery_session_prompt"]),
        "archive_retrieval_recovery_count": sum(
            1 for row in rows if row["recovery_archive_retrieval"]),
        "sum_direct_context_chars": total("direct_context_chars"),
        "sum_direct_context_tokens": total("direct_context_tokens"),
        "sum_session_prompt_chars": total("session_prompt_chars"),
        "sum_session_prompt_tokens": total("session_prompt_tokens"),
        "sum_retrieval_chars": total("retrieval_chars"),
        "sum_retrieval_tokens": total("retrieval_tokens"),
        "sum_effective_context_chars": total("effective_context_chars"),
        "sum_effective_context_tokens": total("effective_context_tokens"),
        "sum_effective_prompt_chars": total("effective_prompt_chars"),
        "sum_effective_prompt_tokens": total("effective_prompt_tokens"),
        "sum_flat_reference_chars": total("flat_reference_chars"),
        "sum_flat_reference_tokens": total("flat_reference_tokens"),
        "tool_output_total_chars": sum(
            len(fixtures[fid]) for fid in sc["fixture_ids"]),
        "tool_output_total_lines": sum(
            len(fixtures[fid].splitlines()) for fid in sc["fixture_ids"]),
    }
    checks = {
        "all_recovery_effective": bool(rows) and all(
            row["recovery_effective"] for row in rows),
        "required_recovery_pass_count_met": (
            metrics["recovery_pass_count"]
            >= thresholds["required_recovery_pass_count"]),
        "archive_retrieval_bounded": all(
            row["retrieval_chars"] <= thresholds["max_retrieval_chars"]
            for row in rows),
        "retrieval_errors_none": (
            True if arm == "baseline" else all(
                row["retrieval_error"] is None for row in rows)),
    }
    return {
        "arm": arm,
        "questions": rows,
        "metrics": metrics,
        "checks": checks,
    }


def _extract_compaction(result) -> tuple[str, list[str], bool]:
    if not isinstance(result, dict):
        return "", [], False
    context_value = result.get("context")
    refs_value = result.get("archive_refs")
    context = context_value if isinstance(context_value, str) else ""
    refs = ([str(ref) for ref in refs_value]
            if isinstance(refs_value, list) else [])
    valid = (isinstance(context_value, str)
             and isinstance(refs_value, list))
    return context, refs, valid


def run_compaction_reconstruction(arm: str, manifest: dict,
                                  fixtures: dict[str, str],
                                  mods: dict) -> dict:
    sc = manifest["scenarios"]["compaction_reconstruction"]
    thresholds = manifest["thresholds"]["compaction_reconstruction"]
    sid = sc["session_id"]
    turns = resolve_turns(sc["turns"], fixtures)
    budget_chars = thresholds["budget_chars"]
    budget_tokens = thresholds["budget_tokens"]
    required_values = sc["required_fact_values"]
    expected_marker = sc["archive_expected_marker"]

    compaction_error = None
    compaction_available = False
    compaction_result_valid = False
    comp1 = comp2 = comp3 = None

    with tempfile.TemporaryDirectory(prefix="cava_mem_v1_b_") as td:
        db_path = Path(td) / "memory.sqlite"
        agent, memory = make_agent(arm, str(db_path), mods)
        try:
            apply_turns(agent, sid, turns)
            plain_context = str(agent.context(
                sc["compaction_query"], session_id=sid,
                max_chars=budget_chars))
            retrieval, retrieval_error = safe_retrieve(
                agent, sc["archive_marker_query"], sid,
                thresholds["max_retrieval_chars"])

            compact_fn = getattr(agent, "compact", None)
            if arm == "integrated" and callable(compact_fn):
                compaction_available = True
                try:
                    comp1 = compact_fn(sid, max_chars=budget_chars)
                    comp2 = compact_fn(sid, max_chars=budget_chars)
                except Exception as exc:  # noqa: BLE001
                    compaction_error = f"{type(exc).__name__}: {exc}"
                if comp1 is not None:
                    try:
                        memory.close()
                        reopened_memory = mods["ConversationMemory"](
                            str(db_path), memory_engine=True)
                        try:
                            reopened_agent = mods["CavaAgent"](
                                memory=reopened_memory)
                            comp3 = reopened_agent.compact(
                                sid, max_chars=budget_chars)
                        finally:
                            reopened_memory.close()
                    except Exception as exc:  # noqa: BLE001
                        detail = f"reopen: {type(exc).__name__}: {exc}"
                        compaction_error = (
                            detail if compaction_error is None
                            else compaction_error + "; " + detail)
        finally:
            try:
                memory.close()
            except Exception:  # noqa: BLE001
                pass

    if arm == "integrated":
        context, refs, compaction_result_valid = _extract_compaction(comp1)
        if comp1 is not None and not compaction_result_valid:
            compaction_error = (
                compaction_error or "compact() result must contain "
                "str 'context' and list 'archive_refs'")
        context_chars = len(context)
        context_tokens = estimate_tokens(context)
        repeat_context = ""
        reopen_context = ""
        if comp2 is not None:
            repeat_context, _, _ = _extract_compaction(comp2)
        if comp3 is not None:
            reopen_context, _, _ = _extract_compaction(comp3)
        if compaction_error is not None or not compaction_result_valid:
            deterministic_repeat = False if compaction_available else None
            deterministic_reopen = False if compaction_available else None
        else:
            deterministic_repeat = (repeat_context == context)
            deterministic_reopen = (
                comp3 is not None and reopen_context == context)
    else:
        context = plain_context
        refs = []
        context_chars = len(context)
        context_tokens = estimate_tokens(context)
        deterministic_repeat = None
        deterministic_reopen = None

    facts_present = sum(1 for value in required_values if value in context)
    archive_pointer_present = bool(refs) and any(
        ref and ref in context for ref in refs)
    marker_in_plain = expected_marker in plain_context
    marker_in_retrieval = expected_marker in retrieval
    flat = flat_reference(turns, sc["compaction_query"])
    max_retrieval_chars = thresholds["max_retrieval_chars"]

    checks = {
        "compaction_available": compaction_available,
        "compaction_result_valid": (
            compaction_result_valid if arm == "integrated" else None),
        "facts_preserved": facts_present == len(required_values),
        "recent_user_request_preserved": (
            sc["recent_user_request"] in context),
        "archive_pointer_present": archive_pointer_present,
        "archive_retrieval_available": (
            marker_in_plain or marker_in_retrieval),
        "bounded_chars": context_chars <= budget_chars,
        "bounded_tokens": context_tokens <= budget_tokens,
        "retrieval_bounded": len(retrieval) <= max_retrieval_chars,
        "retrieval_errors_none": retrieval_error is None,
        "deterministic_repeat": deterministic_repeat,
        "deterministic_reopen": deterministic_reopen,
    }
    metrics = {
        "budget_chars": budget_chars,
        "budget_tokens": budget_tokens,
        "full_transcript_chars": len(flat),
        "full_transcript_tokens": estimate_tokens(flat),
        "budget_overflow_chars": max(0, len(flat) - budget_chars),
        "turns_over_budget": sum(
            1 for turn in turns if len(turn["text"]) > budget_chars),
        "context_chars": context_chars,
        "context_tokens": context_tokens,
        "plain_context_chars": len(plain_context),
        "plain_context_tokens": estimate_tokens(plain_context),
        "plain_context_truncated": plain_context.endswith("[truncated]"),
        "required_facts_total": len(required_values),
        "required_facts_present": facts_present,
        "archive_ref_count": len(refs),
        "archive_pointer_present": archive_pointer_present,
        "archive_marker_in_plain_context": marker_in_plain,
        "archive_marker_in_retrieval": marker_in_retrieval,
        "retrieval_chars": len(retrieval),
        "retrieval_tokens": estimate_tokens(retrieval),
        "retrieval_error": retrieval_error,
        "compaction_available": compaction_available,
        "compaction_result_valid": compaction_result_valid,
        "compaction_error": compaction_error,
    }
    return {
        "arm": arm,
        "metrics": metrics,
        "checks": checks,
    }


def run_cross_session_recall(arm: str, manifest: dict,
                             fixtures: dict[str, str],
                             mods: dict) -> dict:
    sc = manifest["scenarios"]["cross_session_recall"]
    limits = manifest["limits"]
    thresholds = manifest["thresholds"]["cross_session_recall"]
    sid = sc["session_id"]
    turns = resolve_turns(sc["session_one_turns"], fixtures)
    expected_marker = sc["archive_expected_marker"]
    query_results: dict[str, dict] = {}

    with tempfile.TemporaryDirectory(prefix="cava_mem_v1_c_") as td:
        db_path = Path(td) / "project_memory.sqlite"
        agent1, memory1 = make_agent(arm, str(db_path), mods)
        try:
            apply_turns(agent1, sid, turns)
        finally:
            try:
                memory1.close()
            except Exception:  # noqa: BLE001
                pass

        agent2, memory2 = make_agent(arm, str(db_path), mods)
        try:
            for key, spec in sc["queries"].items():
                context = str(agent2.context(
                    spec["query"], session_id=sid,
                    max_chars=limits["direct_context_max_chars"]))
                query_results[key] = {
                    "query": spec["query"],
                    "expected": spec["expected"],
                    "context_chars": len(context),
                    "context_tokens": estimate_tokens(context),
                    "expected_present": spec["expected"] in context,
                }
            archive_context = str(agent2.context(
                sc["archive_query"], session_id=sid,
                max_chars=limits["direct_context_max_chars"]))
            retrieval, retrieval_error = safe_retrieve(
                agent2, sc["archive_query"], sid,
                thresholds["max_retrieval_chars"])
            events = memory2.export(sid)["events"]
            raw_tool_event_persisted = any(
                event.get("role") == "tool"
                and expected_marker in str(event.get("text", ""))
                for event in events)
            search_rows = agent2.search(
                sc["archive_query"], session_id=sid, limit=10)
            marker_in_search = any(
                expected_marker in str(row.get("value", ""))
                for row in search_rows)
            marker_in_context = expected_marker in archive_context
            marker_in_retrieval = expected_marker in retrieval
            archive_recalled = marker_in_context or marker_in_retrieval
        finally:
            try:
                memory2.close()
            except Exception:  # noqa: BLE001
                pass

    typed = {key: query_results[key]["expected_present"]
             for key in ("constraint", "decision", "fact")}
    checks = {
        "typed_constraint_recalled": typed["constraint"],
        "typed_decision_recalled": typed["decision"],
        "typed_fact_recalled": typed["fact"],
        "typed_recall_all": all(typed.values()),
        "archive_marker_recalled": archive_recalled,
        "archive_retrieval_bounded": (
            len(retrieval) <= thresholds["max_retrieval_chars"]),
        "retrieval_errors_none": retrieval_error is None,
    }
    metrics = {
        "typed_queries": query_results,
        "archive_context_chars": len(archive_context),
        "archive_context_tokens": estimate_tokens(archive_context),
        "retrieval_chars": len(retrieval),
        "retrieval_tokens": estimate_tokens(retrieval),
        "retrieval_error": retrieval_error,
        "raw_tool_event_persisted": raw_tool_event_persisted,
        "archive_marker_in_context": marker_in_context,
        "archive_marker_in_search": marker_in_search,
        "archive_marker_in_retrieval": marker_in_retrieval,
        "search_result_count": len(search_rows),
    }
    return {
        "arm": arm,
        "queries": query_results,
        "metrics": metrics,
        "checks": checks,
    }


def run_short_control(arm: str, manifest: dict, fixtures: dict[str, str],
                      mods: dict) -> dict:
    sc = manifest["scenarios"]["short_control"]
    limits = manifest["limits"]
    sid = sc["session_id"]
    turns = resolve_turns(sc["turns"], fixtures)
    question = sc["question"]
    expected = sc["expected_constraint"]
    with tempfile.TemporaryDirectory(prefix="cava_mem_v1_d_") as td:
        agent, memory = make_agent(arm, ":memory:", mods)
        try:
            apply_turns(agent, sid, turns)
            session = build_agent_session(agent, sid, td, mods)
            direct = str(agent.context(
                question, session_id=sid,
                max_chars=limits["direct_context_max_chars"]))
            prompt = str(session._prompt_with_context(question))
            active_constraints = memory.records(sid, "constraint", "active")
            constraint_extracted = any(
                row["value"] == expected for row in active_constraints)
        finally:
            try:
                memory.close()
            except Exception:  # noqa: BLE001
                pass
    checks = {
        "constraint_extracted": constraint_extracted,
        "constraint_in_context": expected in direct,
        "constraint_in_session_prompt": expected in prompt,
    }
    metrics = {
        "context_chars": len(direct),
        "context_tokens": estimate_tokens(direct),
        "session_prompt_chars": len(prompt),
        "session_prompt_tokens": estimate_tokens(prompt),
        "question_chars": len(question),
        "question_tokens": estimate_tokens(question),
        "active_constraint_records": len(active_constraints),
        "expected_constraint_chars": len(expected),
    }
    return {
        "arm": arm,
        "metrics": metrics,
        "checks": checks,
    }


RUNNERS = {
    "long_tool_output": run_long_tool_output,
    "compaction_reconstruction": run_compaction_reconstruction,
    "cross_session_recall": run_cross_session_recall,
    "short_control": run_short_control,
}


# ------------------------------------------------------------------- gate
def _scenario_pack(manifest: dict, baseline_result: dict,
                   integrated_result: dict) -> tuple[list[str], list[str], dict]:
    correctness: list[str] = []
    efficiency: list[str] = []
    evidence: dict = {}
    thresholds = manifest["thresholds"]
    base_scenarios = baseline_result.get("scenarios") or {}
    int_scenarios = integrated_result.get("scenarios") or {}

    # Scenario A: long tool output.
    a = int_scenarios.get("long_tool_output")
    a_base = base_scenarios.get("long_tool_output")
    if not isinstance(a, dict) or not isinstance(a_base, dict):
        correctness.append("long_tool_output: missing scenario result")
    else:
        checks = a.get("checks") or {}
        for key in ("all_recovery_effective",
                    "required_recovery_pass_count_met",
                    "archive_retrieval_bounded",
                    "retrieval_errors_none"):
            if checks.get(key) is not True:
                correctness.append(
                    f"long_tool_output.{key}={checks.get(key)!r}")
        am = a.get("metrics") or {}
        bm = a_base.get("metrics") or {}
        thr = thresholds["long_tool_output"]
        base_tokens = bm.get("sum_direct_context_tokens") or 0
        eff_tokens = am.get("sum_effective_context_tokens") or 0
        flat_tokens = bm.get("sum_flat_reference_tokens") or 0
        eff_prompt_tokens = am.get("sum_effective_prompt_tokens") or 0
        ratio_base = (eff_tokens / base_tokens) if base_tokens else None
        ratio_flat = (eff_prompt_tokens / flat_tokens) if flat_tokens else None
        max_base = thr[
            "max_effective_context_tokens_ratio_vs_baseline_direct"]
        max_flat = thr[
            "max_effective_prompt_tokens_ratio_vs_flat_reference"]
        if ratio_base is None or ratio_base > max_base:
            efficiency.append(
                "long_tool_output.effective_context_tokens_ratio_vs_"
                f"baseline_direct={ratio_base!r} > {max_base}")
        if ratio_flat is None or ratio_flat > max_flat:
            efficiency.append(
                "long_tool_output.effective_prompt_tokens_ratio_vs_"
                f"flat_reference={ratio_flat!r} > {max_flat}")
        evidence["long_tool_output"] = {
            "recovery_pass_count": am.get("recovery_pass_count"),
            "baseline_direct_context_tokens": base_tokens,
            "integrated_effective_context_tokens": eff_tokens,
            "ratio_vs_baseline_direct": ratio_base,
            "reduction_vs_baseline_direct": (
                None if ratio_base is None else round(1.0 - ratio_base, 6)),
            "flat_reference_tokens": flat_tokens,
            "integrated_effective_prompt_tokens": eff_prompt_tokens,
            "ratio_vs_flat_reference": ratio_flat,
            "reduction_vs_flat_reference": (
                None if ratio_flat is None else round(1.0 - ratio_flat, 6)),
        }

    # Scenario B: compaction reconstruction.
    b = int_scenarios.get("compaction_reconstruction")
    if not isinstance(b, dict):
        correctness.append("compaction_reconstruction: missing scenario result")
    else:
        checks = b.get("checks") or {}
        for key in (
            "compaction_available",
            "compaction_result_valid",
            "facts_preserved",
            "recent_user_request_preserved",
            "archive_pointer_present",
            "archive_retrieval_available",
            "bounded_chars",
            "bounded_tokens",
            "retrieval_bounded",
            "retrieval_errors_none",
            "deterministic_repeat",
            "deterministic_reopen",
        ):
            if checks.get(key) is not True:
                correctness.append(
                    f"compaction_reconstruction.{key}={checks.get(key)!r}")
        bm = b.get("metrics") or {}
        evidence["compaction_reconstruction"] = {
            "context_chars": bm.get("context_chars"),
            "context_tokens": bm.get("context_tokens"),
            "budget_chars": bm.get("budget_chars"),
            "budget_tokens": bm.get("budget_tokens"),
            "required_facts_present": bm.get("required_facts_present"),
            "required_facts_total": bm.get("required_facts_total"),
            "archive_ref_count": bm.get("archive_ref_count"),
        }

    # Scenario C: cross-session recall.
    c = int_scenarios.get("cross_session_recall")
    if not isinstance(c, dict):
        correctness.append("cross_session_recall: missing scenario result")
    else:
        checks = c.get("checks") or {}
        for key in (
            "typed_constraint_recalled",
            "typed_decision_recalled",
            "typed_fact_recalled",
            "typed_recall_all",
            "archive_marker_recalled",
            "archive_retrieval_bounded",
            "retrieval_errors_none",
        ):
            if checks.get(key) is not True:
                correctness.append(
                    f"cross_session_recall.{key}={checks.get(key)!r}")
        cm = c.get("metrics") or {}
        evidence["cross_session_recall"] = {
            "typed_queries": cm.get("typed_queries"),
            "archive_marker_in_context": cm.get("archive_marker_in_context"),
            "archive_marker_in_retrieval": cm.get(
                "archive_marker_in_retrieval"),
            "archive_marker_in_search": cm.get("archive_marker_in_search"),
        }

    # Scenario D: short cold-start control.
    d = int_scenarios.get("short_control")
    d_base = base_scenarios.get("short_control")
    if not isinstance(d, dict) or not isinstance(d_base, dict):
        correctness.append("short_control: missing scenario result")
    else:
        checks = d.get("checks") or {}
        for key in ("constraint_extracted",
                    "constraint_in_context",
                    "constraint_in_session_prompt"):
            if checks.get(key) is not True:
                correctness.append(
                    f"short_control.{key}={checks.get(key)!r}")
        dm = d.get("metrics") or {}
        dbm = d_base.get("metrics") or {}
        thr = thresholds["short_control"]
        ratio_max = thr["max_overhead_ratio"]
        floor_tokens = thr["overhead_floor_tokens"]
        overhead_detail = {}
        for label, key in (("context", "context_tokens"),
                           ("session_prompt", "session_prompt_tokens")):
            base_value = dbm.get(key) or 0
            int_value = dm.get(key) or 0
            if base_value <= 0:
                efficiency.append(
                    f"short_control.baseline_{key} missing/nonpositive")
                overhead_detail[label] = {
                    "baseline_tokens": base_value,
                    "integrated_tokens": int_value,
                    "delta_tokens": int_value - base_value,
                    "allowed_delta_tokens": None,
                }
                continue
            allowed = max(floor_tokens,
                          math.ceil(ratio_max * base_value))
            delta = int_value - base_value
            if delta > allowed:
                efficiency.append(
                    f"short_control.{label}_overhead_tokens={delta} > "
                    f"{allowed} (baseline={base_value}, "
                    f"integrated={int_value})")
            overhead_detail[label] = {
                "baseline_tokens": base_value,
                "integrated_tokens": int_value,
                "delta_tokens": delta,
                "allowed_delta_tokens": allowed,
            }
        evidence["short_control"] = overhead_detail

    return correctness, efficiency, evidence


def evaluate_gate(manifest: dict, baseline_result: dict,
                  integrated_result: dict) -> dict:
    """Apply the frozen PASS / PARTIAL / NO-GO decision rule."""
    correctness, efficiency, evidence = _scenario_pack(
        manifest, baseline_result, integrated_result)
    if correctness:
        decision = "NO-GO"
    elif efficiency:
        decision = "PARTIAL"
    else:
        decision = "PASS"
    return {
        "decision": decision,
        "correctness_failures": correctness,
        "efficiency_failures": efficiency,
        "evidence": evidence,
        "baseline_arm": baseline_result.get("arm"),
        "integrated_arm": integrated_result.get("arm"),
        "gate_id": manifest["gate_id"],
        "rule": ("PASS = all correctness checks and efficiency/overhead gates; "
                 "PARTIAL = all correctness checks pass but >=1 efficiency/"
                 "overhead gate fails; NO-GO = any correctness check fails "
                 "or integration contract is missing."),
    }


# -------------------------------------------------------------- entrypoints
def _frozen_metadata(manifest_path: Path, manifest: dict) -> dict:
    return {
        "manifest": {
            "path": "research/agent_memory_v1_eval_manifest.json",
            "sha256_lf": sha256_file_lf(manifest_path),
        },
        "fixtures": {
            fixture_id: {
                "path": spec["path"],
                "sha256": spec["sha256"],
                "bytes": spec["bytes"],
                "lines": spec["lines"],
                "marker_line": spec["marker_line"],
            }
            for fixture_id, spec in manifest["fixtures"].items()
        },
    }


def run_arm(arm: str, manifest: dict,
            manifest_path: Path = MANIFEST_PATH,
            baseline_result_path: Path | None = None) -> dict:
    """Run one arm and return the machine-readable result dict."""
    fixtures = verify_manifest_fixtures(manifest, ROOT)
    mods = _import_worktree_atomzero()
    contract = contract_status(mods)
    timestamp = utc_timestamp()
    base = {
        "gate_id": manifest["gate_id"],
        "version": manifest["version"],
        "arm": arm,
        "timestamp_utc": timestamp,
        "base_commit": manifest["base_commit"],
        "branch": manifest["branch"],
        "token_estimator": manifest["token_estimator"],
        "environment": environment_info(mods),
        "frozen": _frozen_metadata(manifest_path, manifest),
        "limits": manifest["limits"],
        "thresholds": manifest["thresholds"],
        "integrated_contract": contract,
    }

    if arm == "baseline":
        scenarios = {
            name: RUNNERS[name](arm, manifest, fixtures, mods)
            for name in SCENARIO_NAMES
        }
        base["scenarios"] = scenarios
        base["gate_decision"] = {
            "decision": "PENDING_INTEGRATION",
            "reason": ("baseline arm only; PASS/NO-GO/PARTIAL is computed by "
                       "the integrated arm against this frozen baseline."),
        }
        return base

    if arm != "integrated":
        raise ValueError(f"unknown arm: {arm}")

    if not contract["available"]:
        base["scenarios"] = {}
        base["gate_decision"] = {
            "decision": "NO-GO",
            "correctness_failures": [
                "integration contract missing: "
                + ", ".join(contract["missing"])],
            "efficiency_failures": [],
            "evidence": {},
            "gate_id": manifest["gate_id"],
        }
        return base

    scenarios = {
        name: RUNNERS[name](arm, manifest, fixtures, mods)
        for name in SCENARIO_NAMES
    }
    base["scenarios"] = scenarios
    if baseline_result_path is None:
        base["gate_decision"] = {
            "decision": "INCOMPLETE",
            "reason": "baseline result JSON path was not provided",
        }
        return base
    baseline_path = Path(baseline_result_path)
    baseline_result = json.loads(baseline_path.read_text(encoding="utf-8"))
    gate = evaluate_gate(manifest, baseline_result, base)
    gate["baseline_result"] = {
        "path": (baseline_path.name
                 if baseline_path.parent.name == "results"
                 else str(baseline_path)),
        "sha256_lf": sha256_file_lf(baseline_path),
    }
    base["gate_decision"] = gate
    return base


def write_json_lf(path: Path, payload: dict) -> None:
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    text = json.dumps(payload, indent=2, ensure_ascii=False) + "\n"
    path.write_bytes(text.encode("utf-8"))


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        description="Agent Memory Gate V1 deterministic eval harness")
    parser.add_argument("--arm", choices=("baseline", "integrated"),
                        default="baseline")
    parser.add_argument("--manifest", default=str(MANIFEST_PATH))
    parser.add_argument("--output", default=None)
    parser.add_argument("--baseline", default=str(DEFAULT_BASELINE_PATH))
    parser.add_argument("--verify-only", action="store_true")
    args = parser.parse_args(argv)

    manifest_path = Path(args.manifest).resolve()
    manifest = load_manifest(manifest_path)
    verify_manifest_fixtures(manifest, ROOT)
    if args.verify_only:
        print("manifest fixtures verified")
        return 0

    if args.arm == "baseline":
        output_path = (Path(args.output) if args.output
                       else DEFAULT_BASELINE_PATH)
        result = run_arm("baseline", manifest, manifest_path)
    else:
        output_path = (Path(args.output) if args.output
                       else DEFAULT_INTEGRATED_PATH)
        result = run_arm(
            "integrated", manifest, manifest_path, Path(args.baseline))

    write_json_lf(output_path, result)
    summary = {
        "arm": result["arm"],
        "output": str(output_path),
        "gate_decision": result["gate_decision"],
    }
    print(json.dumps(summary, indent=2, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
