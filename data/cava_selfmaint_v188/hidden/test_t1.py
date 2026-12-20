"""Hidden tests for doc_memory stale duplicate source replacement."""
import pytest

from atomzero.doc_memory import DocMemory, SourceNotFound


def test_sync_directory_removes_stale_source_when_file_becomes_duplicate(tmp_path):
    root = tmp_path / "notes"
    root.mkdir()
    (root / "a.txt").write_text(
        "The launch code is L-7781.", encoding="utf-8")
    (root / "b.txt").write_text(
        "The warranty period is 24 months.", encoding="utf-8")
    mem = DocMemory(tmp_path / "docs.db")
    try:
        first = mem.sync_directory(root, prefix="notes")
        assert first["chunks"] == 2
        assert {item["source"] for item in mem.sources()} == {
            "notes/a.txt", "notes/b.txt"}
        (root / "b.txt").write_text(
            "The launch code is L-7781.", encoding="utf-8")
        second = mem.sync_directory(root, prefix="notes")
        assert second["duplicates"] == 1
        sources = {item["source"] for item in mem.sources()}
        assert sources == {"notes/a.txt"}
        assert mem.stats()["sources"] == 1
        assert mem.search("warranty period") == []
        with pytest.raises(SourceNotFound):
            mem.source_evidence("notes/b.txt")
        status = mem.directory_status(root, prefix="notes")
        assert status["added"] == 1
        assert status["changed"] == 0
        assert status["unchanged"] == 1
    finally:
        mem.close()


def test_add_file_result_dedupe_removes_previous_source_contents(tmp_path):
    notes = tmp_path / "notes"
    notes.mkdir()
    duplicate = notes / "b.txt"
    duplicate.write_text("The launch code is L-7781.", encoding="utf-8")
    mem = DocMemory(tmp_path / "docs.db")
    try:
        mem.add_text("notes/a.txt", "The launch code is L-7781.")
        mem.add_text("notes/b.txt", "The warranty period is 24 months.")
        result = mem.add_file_result(
            duplicate, dedupe_across_sources=True, source="notes/b.txt")
        assert result["skipped"] is True
        assert result["duplicate_of"][0]["source"] == "notes/a.txt"
        sources = {item["source"] for item in mem.sources()}
        assert sources == {"notes/a.txt"}
        assert mem.search("warranty period") == []
    finally:
        mem.close()


def test_fresh_duplicate_is_still_skipped_and_repeat_sync_is_stable(tmp_path):
    root = tmp_path / "notes"
    root.mkdir()
    (root / "a.txt").write_text(
        "The launch code is L-7781.", encoding="utf-8")
    (root / "copy.txt").write_text(
        "The launch code is L-7781.", encoding="utf-8")
    mem = DocMemory(tmp_path / "docs.db")
    try:
        first = mem.sync_directory(root, prefix="notes")
        assert first["chunks"] == 1
        assert first["duplicates"] == 1
        assert {item["source"] for item in mem.sources()} == {"notes/a.txt"}
        second = mem.sync_directory(root, prefix="notes")
        assert second["chunks"] == 0
        assert second["skipped"] == 2
        assert second["duplicates"] == 1
        assert {item["source"] for item in mem.sources()} == {"notes/a.txt"}
    finally:
        mem.close()
