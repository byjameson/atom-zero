"""Hidden audit63 tests: DocMemory.sync_directory('.') empty default prefix.

Target: atomzero/doc_memory.py::DocMemory.sync_directory(). The default
prefix is ``prefix or root.name``; for a valid relative directory path ``.``
(or ``Path('.')``) ``root.name`` is empty, so _clean_collection_prefix raises
ValueError("prefix cannot be empty") instead of syncing the current directory
under its real directory name. Syncing a relative directory must resolve a
non-empty default prefix; explicit prefix, recursive/prune behavior and
invalid path errors stay unchanged.

CPU-only, deterministic, self-contained.
"""
from __future__ import annotations

from pathlib import Path

import pytest

from atomzero.doc_memory import DocMemory


def _docs_dir(tmp_path):
    root = tmp_path / "notesdir"
    root.mkdir()
    (root / "a.txt").write_text("Alpha launch checklist item.", encoding="utf-8")
    (root / "b.txt").write_text("Beta rollout notes item.", encoding="utf-8")
    return root


# ---------------------------------------------------------------- defects

def test_defect_sync_dot_string_uses_real_directory_name(tmp_path, monkeypatch):
    root = _docs_dir(tmp_path)
    monkeypatch.chdir(root)
    mem = DocMemory(tmp_path / "docs.db")
    result = mem.sync_directory(".")
    assert result["prefix"] == "notesdir"
    assert result["files"] == 2
    assert result["failed"] == 0
    sources = sorted(item["source"] for item in result["results"])
    assert sources == ["notesdir/a.txt", "notesdir/b.txt"]


def test_defect_sync_dot_path_object_uses_real_directory_name(
        tmp_path, monkeypatch):
    root = _docs_dir(tmp_path)
    monkeypatch.chdir(root)
    mem = DocMemory(tmp_path / "docs.db")
    result = mem.sync_directory(Path("."))
    assert result["prefix"] == "notesdir"
    assert sorted(item["source"] for item in result["results"]) == [
        "notesdir/a.txt", "notesdir/b.txt"]


def test_defect_sync_dot_chunks_are_searchable(tmp_path, monkeypatch):
    root = _docs_dir(tmp_path)
    monkeypatch.chdir(root)
    mem = DocMemory(tmp_path / "docs.db")
    result = mem.sync_directory(".")
    assert result["chunks"] >= 2
    hits = mem.search("Alpha launch")
    assert hits
    assert hits[0]["source"].startswith("notesdir/")


def test_defect_sync_dot_second_run_skips_unchanged(tmp_path, monkeypatch):
    root = _docs_dir(tmp_path)
    monkeypatch.chdir(root)
    mem = DocMemory(tmp_path / "docs.db")
    first = mem.sync_directory(".")
    second = mem.sync_directory(".")
    assert first["prefix"] == second["prefix"] == "notesdir"
    assert second["skipped"] == 2
    assert second["files"] == 2


def test_defect_sync_dot_recursive_false_only_top_files(tmp_path, monkeypatch):
    root = _docs_dir(tmp_path)
    (root / "sub").mkdir()
    (root / "sub" / "c.txt").write_text("Gamma nested item.", encoding="utf-8")
    monkeypatch.chdir(root)
    mem = DocMemory(tmp_path / "docs.db")
    result = mem.sync_directory(".", recursive=False)
    assert result["prefix"] == "notesdir"
    assert sorted(item["source"] for item in result["results"]) == [
        "notesdir/a.txt", "notesdir/b.txt"]


def test_defect_sync_dot_prunes_removed_file_under_real_prefix(
        tmp_path, monkeypatch):
    root = _docs_dir(tmp_path)
    monkeypatch.chdir(root)
    mem = DocMemory(tmp_path / "docs.db")
    mem.sync_directory(".")
    (root / "b.txt").unlink()
    result = mem.sync_directory(".")
    assert result["prefix"] == "notesdir"
    assert len(result["pruned"]) == 1
    sources = sorted(item["source"] for item in mem.sources())
    assert sources == ["notesdir/a.txt"]


# ---------------------------------------------------------------- controls

def test_control_absolute_path_default_prefix_unchanged(tmp_path):
    root = _docs_dir(tmp_path)
    mem = DocMemory(tmp_path / "docs.db")
    result = mem.sync_directory(root)
    assert result["prefix"] == "notesdir"
    assert result["files"] == 2


def test_control_explicit_prefix_override_unchanged(tmp_path, monkeypatch):
    root = _docs_dir(tmp_path)
    monkeypatch.chdir(root)
    mem = DocMemory(tmp_path / "docs.db")
    result = mem.sync_directory(".", prefix="custom")
    assert result["prefix"] == "custom"
    assert sorted(item["source"] for item in result["results"]) == [
        "custom/a.txt", "custom/b.txt"]


def test_control_relative_named_subdir_unchanged(tmp_path, monkeypatch):
    _docs_dir(tmp_path)
    monkeypatch.chdir(tmp_path)
    mem = DocMemory(tmp_path / "docs.db")
    result = mem.sync_directory("notesdir")
    assert result["prefix"] == "notesdir"
    assert result["files"] == 2


def test_control_missing_path_still_raises(tmp_path):
    mem = DocMemory(tmp_path / "docs.db")
    with pytest.raises(ValueError, match="not a directory"):
        mem.sync_directory(tmp_path / "missing")


def test_control_non_directory_file_still_raises(tmp_path):
    target = tmp_path / "plain.txt"
    target.write_text("x", encoding="utf-8")
    mem = DocMemory(tmp_path / "docs.db")
    with pytest.raises(ValueError, match="not a directory"):
        mem.sync_directory(target)
