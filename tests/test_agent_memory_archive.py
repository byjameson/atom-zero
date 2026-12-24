"""Tests for the opt-in Cava Agent Memory V1 archive/compaction engine."""
from __future__ import annotations

import hashlib
import json
import re

from atomzero.cava_agent import CavaAgent
from atomzero.conversation_memory import ConversationMemory


def _log(line_count: int = 120, marker_line: int = 60,
         marker: str = (
             "ERROR [build] migration checksum drift code=MIG-7741 "
             "artifact=ledger-core"),
         tag: str = "build") -> str:
    lines = []
    for index in range(1, line_count + 1):
        if index == marker_line:
            lines.append(marker)
        else:
            lines.append(
                f"2026-12-24T10:00:{index % 60:02d}Z INFO [{tag}] "
                f"step={index:04d} status=passed")
    return "\n".join(lines) + "\n"


def test_default_off_preserves_behavior_and_creates_no_archive_table(
        tmp_path) -> None:
    db_path = tmp_path / "memory.sqlite"
    memory = ConversationMemory(str(db_path))
    try:
        assert memory.memory_engine is False
        tables = {
            row[0] for row in memory.db.execute(
                "SELECT name FROM sqlite_master WHERE type='table'")
        }
        assert "archive_entries" not in tables
        result = memory.add_turn(
            "s", "user", "Never use paid cloud GPUs for this project.")
        assert set(result) == {"event", "records", "transitions"}
        assert memory.context("s", include_ids=False) == (
            "ACTIVE CONSTRAINTS\n"
            "- Never use paid cloud GPUs for this project.")
        tool_text = _log()
        memory.add_turn("s", "tool", tool_text, source="tool")
        facts = memory.records("s", "fact", "active")
        assert any(row["value"] == tool_text for row in facts)
        assert memory.archive_entries("s") == []
        assert memory.retrieve_archive(
            "migration checksum drift", session_id="s") == ""
        assert memory.compact("s")["archive_refs"] == []
    finally:
        memory.close()


def test_archive_entry_is_lossless_and_ref_is_deterministic(tmp_path) -> None:
    text = _log(140, 64, marker="ERROR [build] marker token=STATE-1")
    db_path = tmp_path / "archive.sqlite"
    memory = ConversationMemory(str(db_path), memory_engine=True)
    try:
        memory.add_turn(
            "proj", "tool", text, source="tool", label="build_log")
        entries = memory.archive_entries("proj")
        assert len(entries) == 1
        entry = entries[0]
        assert entry["session_id"] == "proj"
        assert entry["ordinal"] == 1
        assert entry["kind"] == "tool"
        assert entry["label"] == "build_log"
        assert entry["line_count"] == len(text.splitlines())
        assert entry["chars"] == len(text)
        assert entry["text"] == text
        digest = hashlib.sha256(text.encode("utf-8")).hexdigest()
        assert entry["content_hash"] == digest
        assert entry["ref"] == "arch-" + digest[:12]
        assert re.fullmatch(r"arch-[0-9a-f]{12}", entry["ref"])
    finally:
        memory.close()

    other_db = tmp_path / "other.sqlite"
    other = ConversationMemory(str(other_db), memory_engine=True)
    try:
        other.add_turn(
            "proj", "tool", text, source="tool", label="build_log")
        assert other.archive_entries("proj")[0]["ref"] == entry["ref"]
    finally:
        other.close()

    reopened = ConversationMemory(str(db_path), memory_engine=True)
    try:
        assert reopened.archive_entries("proj") == entries
    finally:
        reopened.close()


def test_retrieve_archive_line_slice_exact_bounds_and_reopen(tmp_path) -> None:
    marker = (
        "ERROR [build] migration checksum drift code=MIG-7741 "
        "artifact=ledger-core")
    text = _log(160, 73, marker=marker)
    db_path = tmp_path / "retrieve.sqlite"
    memory = ConversationMemory(str(db_path), memory_engine=True)
    try:
        memory.add_turn("s", "tool", text, source="tool")
        other_text = _log(
            40, 10, marker="ERROR [other] migration checksum drift OTHER-1",
            tag="other")
        memory.add_turn("other", "tool", other_text, source="tool")

        query = "migration checksum drift code in the build log"
        result = memory.retrieve_archive(query, session_id="s", max_chars=600)
        match = re.match(
            r"^\[archive:([^\]]+) lines (\d+)-(\d+)\]\n", result)
        assert match is not None
        assert match.group(1).startswith("arch-")
        first, last = int(match.group(2)), int(match.group(3))
        assert first <= 73 <= last
        source_lines = text.splitlines()
        assert result[match.end():] == "\n".join(
            source_lines[first - 1:last])
        assert marker in result
        assert "OTHER-1" not in result
        assert len(result) <= 600

        for limit in (120, 80, 32, 8, 0):
            bounded = memory.retrieve_archive(
                "migration checksum drift code", session_id="s",
                max_chars=limit)
            assert len(bounded) <= limit
        assert memory.retrieve_archive(
            "nonexistenttokenxyz", session_id="s") == ""
        assert memory.retrieve_archive("", session_id="s") == ""
        assert memory.retrieve_archive(
            "migration checksum", session_id="missing") == ""
        assert memory.retrieve_archive(
            query, session_id="s", max_chars=600) == result
    finally:
        memory.close()

    reopened = ConversationMemory(str(db_path), memory_engine=True)
    try:
        assert reopened.retrieve_archive(
            query, session_id="s", max_chars=600) == result
        assert reopened.retrieve_archive(
            query, session_id="other", max_chars=600) != result
    finally:
        reopened.close()


def test_cross_session_archive_recall_after_reopen(tmp_path) -> None:
    db_path = tmp_path / "cross.sqlite"
    first_text = _log(80, 30, marker="ERROR [a] ALPHAONLY-7741")
    second_text = _log(90, 50, marker="ERROR [b] BETAONLY-7741",
                       tag="beta")
    memory = ConversationMemory(str(db_path), memory_engine=True)
    try:
        memory.add_turn("session-a", "tool", first_text, source="tool")
        memory.add_turn("session-b", "tool", second_text, source="tool")
    finally:
        memory.close()

    reopened = ConversationMemory(str(db_path), memory_engine=True)
    try:
        alpha = reopened.retrieve_archive(
            "ALPHAONLY", session_id="session-a", max_chars=600)
        beta = reopened.retrieve_archive(
            "BETAONLY", session_id="session-b", max_chars=600)
        assert "ALPHAONLY" in alpha
        assert "ALPHAONLY" not in beta
        assert "BETAONLY" in beta
        assert reopened.retrieve_archive(
            "ALPHAONLY", session_id="session-b", max_chars=600) == ""
    finally:
        reopened.close()


def test_engine_context_compresses_giant_tool_output_and_keeps_typed_facts(
        tmp_path) -> None:
    marker = (
        "ERROR [deploy] worker retry budget exhausted limit=RETRY-5521 "
        "region=eu-central")
    sentinel = "FILLER-SENTINEL-" + ("x" * 240)
    log = _log(220, 140, marker=marker, tag="deploy")
    log = log.replace("step=0001 status=passed",
                      f"step=0001 status=passed {sentinel}")
    assert sentinel in log

    db_path = tmp_path / "context.sqlite"
    memory = ConversationMemory(str(db_path), memory_engine=True)
    agent = CavaAgent(memory=memory)
    try:
        agent.observe(
            "user", "Never delete the audit ledger records during compaction.",
            session_id="s")
        agent.observe("tool", log, session_id="s", source="tool")
        agent.observe(
            "assistant",
            "the staging checksum verification passed on the release gate",
            session_id="s", source="agent")
        agent.observe(
            "assistant",
            "the rollback snapshot finished on the staging host",
            session_id="s", source="agent")

        facts = memory.records("s", "fact", "active")
        giant = [row for row in facts if row["value"] == log]
        normal = [
            row for row in facts
            if row["value"] == (
                "the staging checksum verification passed on the release gate")
        ]
        assert len(giant) == 1
        assert len(normal) == 1
        giant_tags = json.loads(giant[0]["tags"])
        assert "tool_archive" in giant_tags
        assert any(tag.startswith("archive:") for tag in giant_tags)
        assert "tool_archive" not in json.loads(normal[0]["tags"])

        query = "worker retry budget exhausted in the deploy log"
        context = agent.context(query, session_id="s", max_chars=4000)
        assert len(context) <= 4000
        assert "Never delete the audit ledger records during compaction." in (
            context)
        assert "FACTS" in context
        assert ("the staging checksum verification passed on the release gate"
                in context)
        assert ("the rollback snapshot finished on the staging host"
                in context)
        assert "ARCHIVE" in context
        tool_entry = [
            entry for entry in memory.archive_entries("s")
            if entry["kind"] == "tool"
        ][0]
        assert f"[archive:{tool_entry['ref']}]" in context
        assert marker in context
        assert sentinel not in context
        assert log not in context

        assert agent.context(query, session_id="s", max_chars=4000) == context
        bounded = agent.context(query, session_id="s", max_chars=120)
        assert len(bounded) <= 120
    finally:
        memory.close()

    reopened_memory = ConversationMemory(str(db_path), memory_engine=True)
    reopened_agent = CavaAgent(memory=reopened_memory)
    try:
        assert reopened_agent.context(
            query, session_id="s", max_chars=4000) == context
    finally:
        reopened_memory.close()


def test_compact_reconstruction_deterministic_bounded_and_reopen(
        tmp_path) -> None:
    logs = [
        _log(180, 45, marker=(
            "ERROR [build] migration checksum drift code=MIG-7741 "
            "artifact=ledger-core"), tag="build"),
        _log(190, 95, marker=(
            "WARN [cache] key invalidation token=CACHE-3390 "
            "namespace=runner-primary"), tag="test"),
        _log(200, 150, marker=(
            "ERROR [deploy] worker retry budget exhausted limit=RETRY-5521 "
            "region=eu-central"), tag="deploy"),
    ]
    required = [
        "Never delete the audit ledger records during compaction.",
        "We decided to keep the memory engine pure Python and offline.",
        "I prefer concise archive notes with line ranges.",
        "check the memory gate baseline results before editing the code",
        "the staging checksum verification passed on the release gate",
        "the rollback snapshot finished on the staging host",
        "the memory gate dry run passed on the local host",
    ]
    final_request = (
        "Final request: summarize the session state for the night shift "
        "handoff.")
    db_path = tmp_path / "compact.sqlite"
    memory = ConversationMemory(str(db_path), memory_engine=True)
    agent = CavaAgent(memory=memory)
    try:
        agent.observe("user", required[0], session_id="s")
        agent.observe("user", required[1], session_id="s")
        agent.observe("user", required[2], session_id="s")
        agent.observe("user", required[3], session_id="s")
        for index in range(3):
            agent.observe(
                "tool", logs[index], session_id="s", source="tool",
                label=f"log_{index}")
            agent.observe(
                "assistant", required[4 + index], session_id="s",
                source="agent")
        agent.observe("user", final_request, session_id="s")

        result = agent.compact("s", max_chars=1200)
        assert isinstance(result, dict)
        assert isinstance(result["context"], str)
        assert isinstance(result["archive_refs"], list)
        context = result["context"]
        assert len(context) <= 1200
        assert (len(context) + 3) // 4 <= 300
        for value in required:
            assert value in context
        assert final_request in context
        assert result["archive_refs"]
        assert any(ref in context for ref in result["archive_refs"])
        assert len(result["archive_refs"]) == 3
        for log in logs:
            assert log not in context
        for record in memory.records("s"):
            assert record["id"] not in context

        assert agent.compact("s", max_chars=1200) == result
        small = agent.compact("s", max_chars=200)
        assert len(small["context"]) <= 200
        assert agent.compact("s", max_chars=200) == small
    finally:
        memory.close()

    reopened_memory = ConversationMemory(str(db_path), memory_engine=True)
    reopened_agent = CavaAgent(memory=reopened_memory)
    try:
        assert reopened_agent.compact("s", max_chars=1200) == result
        assert reopened_agent.retrieve_archive(
            "migration checksum drift code in the build log",
            session_id="s", max_chars=600) != ""
    finally:
        reopened_memory.close()


def test_enabling_engine_backfills_existing_db_archive(tmp_path) -> None:
    marker = "ERROR [old] migration checksum drift code=OLD-55"
    text = _log(90, 45, marker=marker, tag="old")
    db_path = tmp_path / "legacy.sqlite"
    legacy = ConversationMemory(str(db_path))
    try:
        legacy.add_turn("s", "tool", text, source="tool")
        legacy.add_turn(
            "s", "user", "Never use paid cloud GPUs for this project.")
        assert legacy.archive_entries("s") == []
    finally:
        legacy.close()

    memory = ConversationMemory(str(db_path), memory_engine=True)
    try:
        entries = memory.archive_entries("s")
        assert [entry["ordinal"] for entry in entries] == [1, 2]
        assert any(
            entry["text"] == text and entry["kind"] == "tool"
            for entry in entries)
        assert len(memory.records("s", "constraint", "active")) == 1
        context = memory.context(
            "s", query="migration checksum drift old", max_chars=4000)
        assert "Never use paid cloud GPUs for this project." in context
        assert "ARCHIVE" in context
        assert text not in context
        retrieval = memory.retrieve_archive(
            "migration checksum drift code", session_id="s", max_chars=600)
        assert marker in retrieval
    finally:
        memory.close()

    reopened = ConversationMemory(str(db_path), memory_engine=True)
    try:
        assert len(reopened.archive_entries("s")) == 2
    finally:
        reopened.close()


def test_cava_agent_delegates_archive_and_wire_session_context(tmp_path) -> None:
    class FakeSession:
        def __init__(self) -> None:
            self.context_provider = None

        def chat(self, text: str) -> dict:
            return {"reply": "ok", "tool_calls": [], "sources": []}

    log = _log(100, 40, marker="ERROR [wire] WIRE-MARKER-9")
    memory = ConversationMemory(
        str(tmp_path / "wire.sqlite"), memory_engine=True)
    session = FakeSession()
    agent = CavaAgent(memory=memory, session=session)
    try:
        agent.observe("user", "Never use paid cloud GPUs for this project.",
                      session_id="s")
        agent.observe("tool", log, session_id="s", source="tool")
        wired = agent.wire_session_context(session_id="s")
        assert wired is session
        via_wire = session.context_provider("WIRE-MARKER-9")
        assert via_wire == agent.context("WIRE-MARKER-9", session_id="s")
        assert "ARCHIVE" in via_wire
        assert agent.retrieve_archive(
            "WIRE-MARKER-9", session_id="s", max_chars=600) == (
                memory.retrieve_archive(
                    "WIRE-MARKER-9", session_id="s", max_chars=600))
        assert agent.compact("s", max_chars=1200) == memory.compact(
            "s", max_chars=1200)
    finally:
        memory.close()
