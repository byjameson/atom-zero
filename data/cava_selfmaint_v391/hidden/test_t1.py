"""Hidden tests for doc_memory.DocMemory.stats distinct-source counting.

Defect: stats() reports "sources": len(self.sources()), while sources() groups
rows by (source, title) and integrity()["sources"] counts COUNT(DISTINCT
source). Appending a second title for the same source with replace=False
therefore makes stats() report more sources than actually exist.
"""
from __future__ import annotations

from atomzero.doc_memory import DocMemory


def test_stats_counts_distinct_source_when_second_title_appended(tmp_path):
    mem = DocMemory(tmp_path / "docs.db")
    try:
        mem.add_text("doc.txt", "first part", title="First")
        mem.add_text("doc.txt", "second part", title="Second", replace=False)
        assert mem.stats()["sources"] == 1
        assert mem.integrity()["sources"] == 1
        assert len(mem.sources()) == 2
        assert mem.stats()["chunks"] == 2
    finally:
        mem.close()


def test_stats_three_titles_same_source(tmp_path):
    mem = DocMemory(tmp_path / "docs.db")
    try:
        for title, text in (("A", "alpha"), ("B", "beta"), ("C", "gamma")):
            mem.add_text("multi.txt", text, title=title, replace=False)
        assert mem.stats()["sources"] == 1
        assert mem.stats()["chunks"] == 3
    finally:
        mem.close()


def test_stats_mixed_sources_with_multiple_titles(tmp_path):
    mem = DocMemory(tmp_path / "docs.db")
    try:
        mem.add_text("one.txt", "first", title="One A")
        mem.add_text("one.txt", "second", title="One B", replace=False)
        mem.add_text("two.txt", "third", title="Two")
        stats = mem.stats()
        assert stats["sources"] == 2
        assert stats["chunks"] == 3
        assert stats["sources"] == mem.integrity()["sources"]
    finally:
        mem.close()


def test_stats_same_source_same_title_append(tmp_path):
    mem = DocMemory(tmp_path / "docs.db")
    try:
        mem.add_text("doc.txt", "first", title="Same")
        mem.add_text("doc.txt", "second", title="Same", replace=False)
        assert mem.stats()["sources"] == 1
        assert mem.stats()["chunks"] == 2
    finally:
        mem.close()


def test_stats_default_title_and_explicit_title_same_source(tmp_path):
    mem = DocMemory(tmp_path / "docs.db")
    try:
        mem.add_text("notes/doc.txt", "first")
        mem.add_text("notes/doc.txt", "second", title="Other", replace=False)
        assert mem.stats()["sources"] == 1
        assert mem.stats()["chunks"] == 2
    finally:
        mem.close()


def test_stats_after_replace_true_still_one_source(tmp_path):
    mem = DocMemory(tmp_path / "docs.db")
    try:
        mem.add_text("doc.txt", "first", title="Old")
        mem.add_text("doc.txt", "second", title="New", replace=True)
        assert mem.stats()["sources"] == 1
        assert mem.stats()["chunks"] == 1
    finally:
        mem.close()


def test_stats_after_forget_removes_source(tmp_path):
    mem = DocMemory(tmp_path / "docs.db")
    try:
        mem.add_text("one.txt", "first", title="A")
        mem.add_text("one.txt", "second", title="B", replace=False)
        mem.add_text("two.txt", "third", title="C")
        mem.forget("one.txt")
        stats = mem.stats()
        assert stats["sources"] == 1
        assert stats["chunks"] == 1
    finally:
        mem.close()


def test_stats_empty_memory(tmp_path):
    mem = DocMemory(tmp_path / "docs.db")
    try:
        stats = mem.stats()
        assert stats["sources"] == 0
        assert stats["chunks"] == 0
    finally:
        mem.close()


def test_stats_control_single_source_unchanged(tmp_path):
    mem = DocMemory(tmp_path / "docs.db")
    try:
        mem.add_text("launch.txt", "The launch code is L-7781.", title="Launch")
        stats = mem.stats()
        assert stats["sources"] == 1
        assert stats["chunks"] == 1
        assert stats["path"] == str(mem.path)
    finally:
        mem.close()


def test_stats_is_repeatable_and_read_only(tmp_path):
    mem = DocMemory(tmp_path / "docs.db")
    try:
        mem.add_text("doc.txt", "first", title="A")
        mem.add_text("doc.txt", "second", title="B", replace=False)
        first = mem.stats()
        second = mem.stats()
        assert first == second
        assert first["sources"] == 1
    finally:
        mem.close()
