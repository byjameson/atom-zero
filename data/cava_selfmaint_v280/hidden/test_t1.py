"""Self-contained hidden tests for DocMemory.integrity read-only transaction."""
from __future__ import annotations

import sqlite3

import pytest

from atomzero.doc_memory import DocMemory


def _open_memory(tmp_path, name="docs.db"):
    mem = DocMemory(tmp_path / name)
    mem.add_text("a.txt", "The launch code is L-7781.", title="A")
    return mem


def _insert_meta(connection, source):
    connection.execute(
        "INSERT INTO doc_meta(source, kind, source_url, teacher, model, "
        "verified, created, reviewer, verified_at) "
        "VALUES (?, 'document', '', '', '', 1, '', '', '')", (source,))


def test_integrity_leaves_no_open_transaction_on_clean_index(tmp_path):
    mem = _open_memory(tmp_path)
    try:
        assert mem.con.in_transaction is False
        result = mem.integrity()
        assert result["ok"] is True
        assert result["chunks"] == 1
        assert mem.con.in_transaction is False
    finally:
        mem.close()


def test_integrity_leaves_no_open_transaction_on_empty_index(tmp_path):
    mem = DocMemory(tmp_path / "empty.db")
    try:
        assert mem.con.in_transaction is False
        result = mem.integrity()
        assert result["ok"] is True
        assert result["chunks"] == 0
        assert mem.con.in_transaction is False
    finally:
        mem.close()


def test_integrity_does_not_block_independent_writer(tmp_path):
    path = tmp_path / "docs.db"
    mem = _open_memory(tmp_path)
    try:
        assert mem.integrity()["ok"] is True
        other = sqlite3.connect(str(path), timeout=0.25)
        try:
            _insert_meta(other, "b.txt")
            other.commit()
        except sqlite3.OperationalError as exc:
            pytest.fail(f"integrity left the database write-locked: {exc}")
        finally:
            other.close()
    finally:
        mem.close()


def test_integrity_after_orphan_report_does_not_leave_transaction(tmp_path):
    mem = _open_memory(tmp_path)
    try:
        mem.con.execute("DELETE FROM doc_meta WHERE source = 'a.txt'")
        _insert_meta(mem.con, "ghost.txt")
        mem.con.commit()
        result = mem.integrity()
        assert result["ok"] is False
        assert result["missing_meta"] == 1
        assert result["orphan_meta"] == 1
        assert mem.con.in_transaction is False
    finally:
        mem.close()


def test_repeated_integrity_calls_leave_connection_clean(tmp_path):
    mem = _open_memory(tmp_path)
    try:
        for _ in range(3):
            assert mem.integrity()["ok"] is True
            assert mem.con.in_transaction is False
    finally:
        mem.close()


def test_control_clean_integrity_report(tmp_path):
    mem = _open_memory(tmp_path)
    try:
        result = mem.integrity()
        assert result["ok"] is True
        assert result["issues"] == []
        assert result["chunks"] == 1
        assert result["sources"] == 1
        assert result["meta"] == 1
        assert result["empty_chunks"] == 0
    finally:
        mem.close()


def test_control_orphan_violations_are_still_reported(tmp_path):
    mem = _open_memory(tmp_path)
    try:
        mem.con.execute("DELETE FROM doc_meta WHERE source = 'a.txt'")
        _insert_meta(mem.con, "ghost.txt")
        mem.con.execute(
            "INSERT INTO doc_vectors(doc_rowid, model, dim, vec) "
            "VALUES (9999, 'x', 1, ?)", (b"\x00",))
        mem.con.execute(
            "INSERT INTO doc_chunk_meta(doc_rowid, page, section) "
            "VALUES (9999, NULL, '')")
        mem.con.commit()
        result = mem.integrity()
        assert result["ok"] is False
        assert result["missing_meta"] == 1
        assert result["orphan_meta"] == 1
        assert result["orphan_vectors"] == 1
        assert result["orphan_chunk_meta"] == 1
        assert len(result["issues"]) >= 4
    finally:
        mem.close()


def test_control_integrity_does_not_change_index_rows(tmp_path):
    mem = _open_memory(tmp_path)
    try:
        before = {
            table: mem.con.execute(f"SELECT COUNT(*) FROM {table}").fetchone()[0]
            for table in ("docs", "doc_meta", "doc_vectors", "doc_chunk_meta")
        }
        result = mem.integrity()
        after = {
            table: mem.con.execute(f"SELECT COUNT(*) FROM {table}").fetchone()[0]
            for table in ("docs", "doc_meta", "doc_vectors", "doc_chunk_meta")
        }
        assert result["ok"] is True
        assert before == after
    finally:
        mem.close()


def test_control_caller_open_transaction_is_preserved(tmp_path):
    mem = _open_memory(tmp_path)
    try:
        _insert_meta(mem.con, "pending.txt")
        assert mem.con.in_transaction is True
        assert mem.integrity()["ok"] is False  # orphan source metadata
        assert mem.con.in_transaction is True
        mem.con.rollback()
        assert mem.con.in_transaction is False
    finally:
        mem.close()


def test_control_teacher_note_counts_unchanged(tmp_path):
    mem = DocMemory(tmp_path / "teachers.db")
    try:
        mem.add_text(
            "teacher://x/1", "Teacher answer.",
            title="Teacher", meta={"kind": "teacher", "verified": False})
        result = mem.integrity()
        assert result["ok"] is True
        assert result["teacher_notes"] == 1
        assert result["unverified_teacher_notes"] == 1
    finally:
        mem.close()
