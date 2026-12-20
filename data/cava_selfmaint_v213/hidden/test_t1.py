"""Hidden tests for WeeklyReportArchive._load malformed entry rejection."""
from __future__ import annotations

import pytest

from atomzero.weekly_reports import WeeklyReportArchive, WeeklyReportError


def _v211_wr_write(path, payload):
    import json

    text = json.dumps(payload)
    path.write_text(text, encoding="utf-8")
    return text


@pytest.mark.parametrize(
    "bad", ["corrupt", 123, None, [], ["nested"], False])
def test_load_rejects_non_object_entries_not_drops(tmp_path, bad):
    path = tmp_path / "v211_index.json"
    original = _v211_wr_write(path, [{
        "id": "w0001", "name": "a.md", "path": "a.md",
        "exported_at": "2026-11-21T09:00:00Z"}, bad])
    with pytest.raises(WeeklyReportError):
        WeeklyReportArchive(path)
    assert path.read_text(encoding="utf-8") == original


def test_load_rejects_non_object_entry_in_reports_object(tmp_path):
    path = tmp_path / "v211_index_obj.json"
    _v211_wr_write(path, {
        "version": 1,
        "reports": [{"id": "w0001", "name": "a.md", "path": "a.md"}, 7],
    })
    with pytest.raises(WeeklyReportError):
        WeeklyReportArchive(path)


def test_control_valid_object_and_list_entries_load(tmp_path):
    entries = [
        {"id": "w0001", "name": "a.md", "path": "a.md",
         "exported_at": "2026-11-21T09:00:00Z"},
        {"id": "w0002", "name": "b.md", "path": "b.md",
         "exported_at": "2026-11-22T09:00:00Z"},
    ]
    list_path = tmp_path / "v211_valid_list.json"
    _v211_wr_write(list_path, entries)
    archive = WeeklyReportArchive(list_path)
    assert [item["id"] for item in archive.list()] == ["w0002", "w0001"]

    obj_path = tmp_path / "v211_valid_obj.json"
    _v211_wr_write(obj_path, {"version": 1, "reports": entries})
    archive = WeeklyReportArchive(obj_path)
    assert [item["id"] for item in archive.list()] == ["w0002", "w0001"]


def test_control_bom_valid_index_still_loads(tmp_path):
    path = tmp_path / "v211_bom.json"
    raw = ('[{"id": "w0001", "name": "a.md", "path": "a.md"}]')
    path.write_bytes(b"\xef\xbb\xbf" + raw.encode("utf-8"))
    archive = WeeklyReportArchive(path)
    assert [item["id"] for item in archive.list()] == ["w0001"]


def test_control_invalid_json_still_rejected(tmp_path):
    path = tmp_path / "v211_bad_json.json"
    path.write_text("not-json", encoding="utf-8")
    with pytest.raises(WeeklyReportError):
        WeeklyReportArchive(path)


def test_control_object_without_reports_still_rejected(tmp_path):
    path = tmp_path / "v211_no_reports.json"
    _v211_wr_write(path, {"version": 1, "entries": [{"id": "w0001"}]})
    with pytest.raises(WeeklyReportError):
        WeeklyReportArchive(path)


def test_control_missing_index_file_is_empty(tmp_path):
    archive = WeeklyReportArchive(tmp_path / "v211_missing.json")
    assert archive.list() == []
