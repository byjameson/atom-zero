"""Self-contained hidden tests for ResearchQueue._load non-UTF-8 queue files."""
from __future__ import annotations

import json
import tempfile
from pathlib import Path

import pytest

from atomzero.research_queue import ResearchQueue, ResearchQueueError


def _path(tag):
    root = Path(tempfile.mkdtemp(prefix=f"v283_rq_load_{tag}_"))
    return root / "queue.json"


def test_utf16_queue_file_raises_research_queue_error():
    path = _path("utf16")
    path.write_bytes("[]".encode("utf-16"))
    with pytest.raises(ResearchQueueError):
        ResearchQueue(path)


def test_invalid_utf8_queue_file_raises_research_queue_error():
    path = _path("invalid")
    path.write_bytes(b"[\xff\xfe]")
    with pytest.raises(ResearchQueueError):
        ResearchQueue(path)


def test_utf16_queue_with_entries_raises_research_queue_error():
    path = _path("utf16_entries")
    payload = [{"id": "r0001", "topic": "Ankara", "status": "pending"}]
    path.write_bytes(json.dumps(payload).encode("utf-16"))
    with pytest.raises(ResearchQueueError):
        ResearchQueue(path)


def test_non_utf8_error_leaves_queue_file_unchanged():
    path = _path("unchanged")
    original = "[]".encode("utf-16")
    path.write_bytes(original)
    with pytest.raises(ResearchQueueError):
        ResearchQueue(path)
    assert path.read_bytes() == original


def test_control_missing_queue_file_is_empty():
    path = _path("missing")
    queue = ResearchQueue(path)
    assert queue.list() == []
    assert not path.exists()


def test_control_valid_utf8_and_bom_queue_files_load():
    path = _path("bom")
    payload = [{"id": "r0001", "topic": "Ankara", "status": "pending"}]
    path.write_bytes(b"\xef\xbb\xbf" + json.dumps(payload).encode("utf-8"))
    queue = ResearchQueue(path)
    loaded = queue.list()
    assert loaded == payload
    assert loaded is not payload


def test_control_malformed_json_raises_research_queue_error():
    path = _path("bad_json")
    path.write_text("{not json", encoding="utf-8")
    with pytest.raises(ResearchQueueError):
        ResearchQueue(path)


def test_control_non_list_json_raises_research_queue_error():
    path = _path("object")
    path.write_text(json.dumps({"items": []}), encoding="utf-8")
    with pytest.raises(ResearchQueueError):
        ResearchQueue(path)


def test_control_non_object_entry_raises_research_queue_error():
    path = _path("bad_entry")
    path.write_text(json.dumps([{"id": "r0001"}, "legacy-entry"]),
                    encoding="utf-8")
    with pytest.raises(ResearchQueueError):
        ResearchQueue(path)


def test_control_malformed_entry_file_is_not_rewritten():
    path = _path("preserve")
    original = json.dumps([{"id": "r0001"}, "legacy-entry"])
    path.write_text(original, encoding="utf-8")
    with pytest.raises(ResearchQueueError):
        ResearchQueue(path)
    assert path.read_text(encoding="utf-8") == original
