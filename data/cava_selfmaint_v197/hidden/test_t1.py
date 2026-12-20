"""Hidden tests for DocMemory.find_by_content_sha hex digest validation."""
from __future__ import annotations

import hashlib

import pytest

from atomzero.doc_memory import DocMemory


TEXT = "The launch code is L-7781."


def _mem_with_duplicate(tmp_path):
    mem = DocMemory(tmp_path / "docs.db")
    mem.add_text("a.txt", TEXT, title="A")
    mem.add_text("b.txt", TEXT, title="B")
    sha = hashlib.sha256(TEXT.encode("utf-8")).hexdigest()
    return mem, sha


def test_non_hex_64_char_digest_is_rejected(tmp_path):
    mem, sha = _mem_with_duplicate(tmp_path)
    try:
        assert len(sha) == 64
        for bad in ("g" * 64, "0" * 63 + "z", "G" * 64, "!" * 64):
            with pytest.raises(ValueError, match="hex digest"):
                mem.find_by_content_sha(bad)
    finally:
        mem.close()


def test_uppercase_hex_digest_matches_stored_lowercase(tmp_path):
    mem, sha = _mem_with_duplicate(tmp_path)
    try:
        result = mem.find_by_content_sha(sha.upper())
        assert [row["source"] for row in result] == ["a.txt", "b.txt"]
        assert all(row["chunks"] == 1 for row in result)
    finally:
        mem.close()


def test_control_valid_lowercase_digest_and_exclusion(tmp_path):
    mem, sha = _mem_with_duplicate(tmp_path)
    try:
        result = mem.find_by_content_sha("  " + sha + "  ")
        assert [row["source"] for row in result] == ["a.txt", "b.txt"]
        excluded = mem.find_by_content_sha(sha, exclude_source="a.txt")
        assert [row["source"] for row in excluded] == ["b.txt"]
        assert mem.find_by_content_sha("f" * 64) == []
    finally:
        mem.close()


def test_control_short_and_long_digests_still_raise(tmp_path):
    mem, _ = _mem_with_duplicate(tmp_path)
    try:
        for bad in ("not-a-sha", "", "a" * 63, "a" * 65):
            with pytest.raises(ValueError, match="hex digest"):
                mem.find_by_content_sha(bad)
    finally:
        mem.close()
