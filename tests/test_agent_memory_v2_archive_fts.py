"""Tests for Cava Agent Memory V2: FTS5 line index + message archive notes."""
from __future__ import annotations

import sqlite3
from pathlib import Path

from atomzero.cava_agent import CavaAgent
from atomzero.conversation_memory import ConversationMemory


def _tables(path: Path) -> set[str]:
    conn = sqlite3.connect(str(path))
    try:
        return {row[0] for row in conn.execute(
            "SELECT name FROM sqlite_master "
            "WHERE name NOT LIKE 'sqlite_%'")}
    finally:
        conn.close()


def _v2_objects(path: Path) -> list[str]:
    conn = sqlite3.connect(str(path))
    try:
        names = [row[0] for row in conn.execute(
            "SELECT name FROM sqlite_master "
            "WHERE name NOT LIKE 'sqlite_%' ORDER BY name")]
    finally:
        conn.close()
    return sorted(n for n in names if "archive_lines" in n.lower())


def _row_counts(path: Path, names: list[str]) -> dict[str, int]:
    conn = sqlite3.connect(str(path))
    try:
        counts = {}
        for name in names:
            quoted = name.replace('"', '""')
            counts[name] = int(conn.execute(
                f'SELECT COUNT(*) FROM "{quoted}"').fetchone()[0])
        return counts
    finally:
        conn.close()


def test_archive_v2_schema_only_with_memory_engine_and_flag(tmp_path):
    default = tmp_path / "default.sqlite3"
    ConversationMemory(str(default)).close()
    assert not any("archive_lines" in n for n in _tables(default))

    v1 = tmp_path / "v1.sqlite3"
    ConversationMemory(str(v1), memory_engine=True).close()
    assert not any("archive_lines" in n for n in _tables(v1))

    flag_only = tmp_path / "flag_only.sqlite3"
    ConversationMemory(str(flag_only), archive_v2=True).close()
    assert not any("archive_lines" in n for n in _tables(flag_only))

    v2 = tmp_path / "v2.sqlite3"
    ConversationMemory(str(v2), memory_engine=True, archive_v2=True).close()
    assert "archive_lines_fts" in _tables(v2)


def test_archive_v2_fts_retrieves_exact_slice(tmp_path):
    path = tmp_path / "fts.sqlite3"
    memory = ConversationMemory(
        str(path), memory_engine=True, archive_v2=True)
    agent = CavaAgent(memory=memory)
    lines = [f"filler {i:04d} pulse quartz velvet mirror canyon copper"
             for i in range(1, 21)]
    lines[9] = "HARBOR-ROUTE-917 primary gateway ledger note harbor state line 0010"
    agent.observe("tool", "\n".join(lines), session_id="s", source="tool")
    raw = memory.retrieve_archive(
        "harbor route ledger note harbor state", session_id="s", max_chars=600)
    header, body = raw.split("\n", 1)
    assert header.startswith("[archive:arch-")
    assert header.endswith("lines 9-11]")
    assert body == "\n".join(lines[8:11])
    assert len(raw) <= 600
    again = memory.retrieve_archive(
        "harbor route ledger note harbor state", session_id="s", max_chars=600)
    assert again == raw
    memory.close()


def test_archive_v2_hostile_queries_are_safe_and_deterministic(tmp_path):
    path = tmp_path / "hostile.sqlite3"
    memory = ConversationMemory(
        str(path), memory_engine=True, archive_v2=True)
    agent = CavaAgent(memory=memory)
    agent.observe(
        "user",
        "Session A control note: routine operational archive baton.",
        session_id="a")
    agent.observe(
        "assistant", "Session A operational archive noted.", session_id="a")
    hostile = [",", "*", "AND", "NEAR", "-x", "",
               'title:("harbor" OR *) AND -NEAR', "\u0130stanbul harbor"]
    for query in hostile:
        first = memory.retrieve_archive(query, session_id="a", max_chars=600)
        second = memory.retrieve_archive(query, session_id="a", max_chars=600)
        assert isinstance(first, str)
        assert first == second
    assert memory.retrieve_archive("", session_id="a", max_chars=600) == ""
    memory.close()


def test_archive_v2_session_isolation(tmp_path):
    path = tmp_path / "isolation.sqlite3"
    memory = ConversationMemory(
        str(path), memory_engine=True, archive_v2=True)
    memory.add_turn(
        "a", "user", "alpha session note BLUE-HARBOR-7741 early phrase")
    memory.add_turn(
        "b", "user", "beta session note orchard backup verification stable")
    raw_b = memory.retrieve_archive(
        "BLUE-HARBOR-7741 early phrase", session_id="b", max_chars=600)
    assert "BLUE-HARBOR-7741" not in raw_b
    raw_a = memory.retrieve_archive(
        "BLUE-HARBOR-7741 early phrase", session_id="a", max_chars=600)
    assert "BLUE-HARBOR-7741" in raw_a
    memory.close()


def test_archive_v2_message_notes_context_vs_v1_control(tmp_path):
    path = tmp_path / "message_note.sqlite3"
    memory = ConversationMemory(
        str(path), memory_engine=True, archive_v2=True)
    agent = CavaAgent(memory=memory)
    agent.observe(
        "user",
        "Early loading bay override phrase is BLUE-HARBOR-7741; "
        "keep it for audit recall.",
        session_id="s")
    agent.observe(
        "assistant",
        "Recorded early loading bay override phrase BLUE-HARBOR-7741 for audit.",
        session_id="s")
    agent.observe("user", "Proceed with routine inventory checks.", session_id="s")
    agent.observe(
        "tool",
        "\n".join(f"filler {i:04d} pulse quartz" for i in range(1, 20)),
        session_id="s", source="tool")
    context = agent.context(
        query="Which early loading bay override phrase was recorded?",
        session_id="s", max_chars=1200)
    assert "BLUE-HARBOR-7741" in context
    assert "- [archive:arch-" in context
    assert " user: " in context
    assert len(context) <= 1200
    unrelated = agent.context(
        query="zebra nebula shortcut", session_id="s", max_chars=1200)
    assert "BLUE-HARBOR-7741" not in unrelated
    memory.close()

    v1_path = tmp_path / "message_note_v1.sqlite3"
    v1 = ConversationMemory(str(v1_path), memory_engine=True)
    agent1 = CavaAgent(memory=v1)
    agent1.observe(
        "user",
        "Early loading bay override phrase is BLUE-HARBOR-7741; "
        "keep it for audit recall.",
        session_id="s")
    agent1.observe(
        "assistant",
        "Recorded early loading bay override phrase BLUE-HARBOR-7741 for audit.",
        session_id="s")
    v1_context = agent1.context(
        query="Which early loading bay override phrase was recorded?",
        session_id="s", max_chars=1200)
    assert "BLUE-HARBOR-7741" not in v1_context
    v1.close()


def test_archive_v2_compact_adds_message_refs_and_preserves_state(tmp_path):
    path = tmp_path / "compact.sqlite3"
    memory = ConversationMemory(
        str(path), memory_engine=True, archive_v2=True)
    agent = CavaAgent(memory=memory)
    typed = [
        ("preference", "TYPED-V2-001 retention fact alpha"),
        ("preference", "TYPED-V2-002 retention fact beta"),
        ("constraint", "TYPED-V2-003 retention fact gamma"),
        ("constraint", "TYPED-V2-004 retention fact delta"),
        ("fact", "TYPED-V2-005 retention fact epsilon"),
        ("fact", "TYPED-V2-006 retention fact zeta"),
        ("decision", "TYPED-V2-007 retention fact eta"),
    ]
    for index, (record_type, value) in enumerate(typed, 1):
        memory.add_record("s", record_type, f"typed_fact_{index}", value)
    agent.observe("user", "Compaction regression opening note.", session_id="s")
    agent.observe(
        "tool",
        "\n".join(f"filler {i:04d} pulse quartz" for i in range(1, 30)),
        session_id="s", source="tool")
    agent.observe(
        "user",
        "Please verify routine backup checksum after reopening; "
        "keep REF-Q7-COMPACT-2041 in mind.",
        session_id="s")
    agent.observe(
        "assistant", "Backup checksum verification queued for reopen.",
        session_id="s")
    result = memory.compact(session_id="s", max_chars=1200)
    context = result["context"]
    assert len(context) <= 1200
    for _, value in typed:
        assert value in context
    assert "REF-Q7-COMPACT-2041" in context
    entries = {entry["ref"]: entry for entry in memory.archive_entries("s")}
    message_refs = [
        ref for ref in result["archive_refs"]
        if entries[ref]["kind"] in ("user", "assistant", "system", "message")
    ]
    assert message_refs
    before = {ref: entries[ref]["text"] for ref in message_refs}
    assert memory.compact(session_id="s", max_chars=1200) == result
    memory.close()

    reopened = ConversationMemory(
        str(path), memory_engine=True, archive_v2=True)
    entries_after = {
        entry["ref"]: entry for entry in reopened.archive_entries("s")}
    assert all(
        entries_after[ref]["text"] == before[ref] for ref in message_refs)
    assert reopened.compact(session_id="s", max_chars=1200) == result
    reopened.close()


def test_archive_v2_migration_from_v1_is_idempotent(tmp_path):
    path = tmp_path / "migrate.sqlite3"
    v1 = ConversationMemory(str(path), memory_engine=True)
    v1.add_turn("s", "user", "Migration check note: friendly harbor log.")
    v1.add_turn("s", "assistant", "Noted for migration.")
    v1.add_turn(
        "s", "user", "early loading bay override phrase BLUE-HARBOR-7741")
    v1.close()
    assert "archive_lines_fts" not in _tables(path)

    memory = ConversationMemory(
        str(path), memory_engine=True, archive_v2=True)
    assert "archive_lines_fts" in _tables(path)
    raw = memory.retrieve_archive(
        "early loading bay override phrase", session_id="s", max_chars=600)
    assert "BLUE-HARBOR-7741" in raw
    v2_objects = _v2_objects(path)
    counts_before = _row_counts(path, v2_objects)
    memory.close()

    memory2 = ConversationMemory(
        str(path), memory_engine=True, archive_v2=True)
    memory2.close()
    assert _row_counts(path, v2_objects) == counts_before


def test_archive_v2_line_index_covers_all_archive_lines(tmp_path):
    path = tmp_path / "line_count.sqlite3"
    memory = ConversationMemory(
        str(path), memory_engine=True, archive_v2=True)
    memory.add_turn("s", "user", "one line")
    memory.add_turn("s", "tool", "a\nb\nc", source="tool")
    expected = sum(
        len(str(entry["text"]).splitlines())
        for entry in memory.archive_entries("s"))
    conn = sqlite3.connect(str(path))
    try:
        actual = int(conn.execute(
            "SELECT COUNT(*) FROM archive_lines_fts").fetchone()[0])
    finally:
        conn.close()
    assert actual == expected
    memory.close()
