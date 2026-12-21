"""Hidden tests for doctor.check_docs_index non-mutating validation."""
from __future__ import annotations

import sqlite3
from pathlib import Path

from atomzero.doctor import check_docs_index
from atomzero.doc_memory import DocMemory


def _tables(path: Path) -> list[str]:
    con = sqlite3.connect(f"file:{path.as_posix()}?mode=ro", uri=True)
    try:
        return sorted(row[0] for row in con.execute(
            "SELECT name FROM sqlite_master WHERE type = 'table'"))
    finally:
        con.close()


def test_empty_existing_file_fails_without_being_initialized(tmp_path):
    path = tmp_path / "empty.db"
    path.write_bytes(b"")
    result = check_docs_index(path)
    assert result.status == "fail"
    assert path.read_bytes() == b""


def test_unrelated_sqlite_file_fails_without_schema_mutation(tmp_path):
    path = tmp_path / "other.db"
    con = sqlite3.connect(str(path))
    con.execute("CREATE TABLE keep_me (value INTEGER)")
    con.execute("INSERT INTO keep_me VALUES (7)")
    con.commit()
    con.close()
    before = path.read_bytes()
    result = check_docs_index(path)
    assert result.status == "fail"
    assert _tables(path) == ["keep_me"]
    assert path.read_bytes() == before


def test_partial_schema_file_fails_without_adding_tables_or_columns(tmp_path):
    path = tmp_path / "partial.db"
    con = sqlite3.connect(str(path))
    con.execute("CREATE TABLE doc_meta (source TEXT PRIMARY KEY)")
    con.commit()
    con.close()
    before = path.read_bytes()
    result = check_docs_index(path)
    assert result.status == "fail"
    assert _tables(path) == ["doc_meta"]
    assert path.read_bytes() == before


def test_control_absent_index_is_ok_and_not_created(tmp_path):
    path = tmp_path / "missing.db"
    result = check_docs_index(path)
    assert result.status == "ok"
    assert "no index yet" in result.detail
    assert not path.exists()


def test_control_existing_valid_index_is_ok(tmp_path):
    path = tmp_path / "valid.db"
    memory = DocMemory(path)
    try:
        memory.add_text("a.txt", "The launch code is L-7781.")
    finally:
        memory.close()
    result = check_docs_index(path)
    assert result.status == "ok"
    assert "1 chunks, 1 sources" in result.detail


def test_control_existing_orphan_vector_still_fails(tmp_path):
    path = tmp_path / "orphan.db"
    memory = DocMemory(path)
    memory.add_text("a.txt", "The launch code is L-7781.")
    memory.con.execute(
        "INSERT INTO doc_vectors(doc_rowid, model, dim, vec) "
        "VALUES (9999, 'x', 1, ?)", (b"\x00",))
    memory.con.commit()
    memory.close()
    result = check_docs_index(path)
    assert result.status == "fail"
    assert "orphan vector" in result.detail
