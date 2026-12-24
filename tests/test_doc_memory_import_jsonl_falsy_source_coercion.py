"""Hidden audit77 tests: DocMemory.import_jsonl falsy source coercion.

Target: atomzero/doc_memory.py::DocMemory.import_jsonl(). `record.get(
"source", "")` defaults only for missing keys; explicit None/False/0 sources are
stringified into "None"/"False"/"0" and imported as bogus provenance instead of
failing the line with "source is required". Falsy source metadata must be
rejected as a failed line; valid/truthy sources, trimming, export/import
roundtrip, malformed records and blank-line handling stay unchanged.
CPU-only deterministic.
"""
from __future__ import annotations

import json

from atomzero.doc_memory import DocMemory


def _record(source, text="hello world", **extra):
    record = {"source": source, "blocks": [{"text": text}]}
    record.update(extra)
    return json.dumps(record)


def _write(path, lines):
    path.write_text("\n".join(lines) + "\n", encoding="utf-8")
    return path


def _memory(tmp_path):
    return DocMemory(tmp_path / "docs.db")


# ---------------------------------------------------------------- defects

def test_defect_none_source_rejected(tmp_path):
    mem = _memory(tmp_path)
    try:
        path = _write(tmp_path / "none.jsonl", [_record(None)])
        result = mem.import_jsonl(path)
        assert result["sources"] == 0
        assert result["chunks"] == 0
        assert result["failed"] == 1
        assert result["errors"][0]["line"] == 1
        assert "source is required" in result["errors"][0]["error"]
        assert mem.sources() == []
    finally:
        mem.close()


def test_defect_false_and_zero_sources_rejected(tmp_path):
    mem = _memory(tmp_path)
    try:
        path = _write(tmp_path / "falsy.jsonl", [
            _record(False, "first doc"),
            _record(0, "second doc"),
        ])
        result = mem.import_jsonl(path)
        assert result["sources"] == 0
        assert result["chunks"] == 0
        assert result["failed"] == 2
        assert [err["line"] for err in result["errors"]] == [1, 2]
        assert mem.sources() == []
    finally:
        mem.close()


def test_defect_mixed_falsy_and_valid_sources_keep_valid(tmp_path):
    mem = _memory(tmp_path)
    try:
        path = _write(tmp_path / "mixed.jsonl", [
            _record(None, "falsy none doc"),
            _record("good.txt", "valid doc text"),
            _record(False, "falsy false doc"),
            _record(0, "falsy zero doc"),
        ])
        result = mem.import_jsonl(path)
        assert result["sources"] == 1
        assert result["chunks"] == 1
        assert result["failed"] == 3
        assert [err["line"] for err in result["errors"]] == [1, 3, 4]
        assert [item["source"] for item in mem.sources()] == ["good.txt"]
    finally:
        mem.close()


def test_defect_falsy_source_literals_never_stored(tmp_path):
    mem = _memory(tmp_path)
    try:
        path = _write(tmp_path / "literals.jsonl", [
            _record(None), _record(False), _record(0),
        ])
        result = mem.import_jsonl(path)
        stored = {item["source"] for item in mem.sources()}
        assert stored == set()
        assert result["failed"] == 3
        assert {"None", "False", "0"}.isdisjoint(stored)
    finally:
        mem.close()


# ---------------------------------------------------------------- controls

def test_control_valid_trimmed_and_truthy_numeric_sources(tmp_path):
    mem = _memory(tmp_path)
    try:
        path = _write(tmp_path / "valid.jsonl", [
            _record("  doc.txt  ", "trimmed source doc"),
            _record(123, "numeric source doc"),
            _record("  Doc.TXT ", "case preserved doc"),
        ])
        result = mem.import_jsonl(path)
        assert result["sources"] == 3
        assert result["failed"] == 0
        assert result["errors"] == []
        assert sorted(item["source"] for item in mem.sources()) == [
            "123", "Doc.TXT", "doc.txt"]
    finally:
        mem.close()


def test_control_missing_and_blank_sources_rejected(tmp_path):
    mem = _memory(tmp_path)
    try:
        path = _write(tmp_path / "blank.jsonl", [
            json.dumps({"blocks": [{"text": "missing source"}]}),
            _record("   ", "blank source doc"),
        ])
        result = mem.import_jsonl(path)
        assert result["sources"] == 0
        assert result["failed"] == 2
        assert all("source is required" in err["error"]
                   for err in result["errors"])
    finally:
        mem.close()


def test_control_invalid_blocks_and_malformed_records(tmp_path):
    mem = _memory(tmp_path)
    try:
        path = _write(tmp_path / "bad.jsonl", [
            _record("a.txt", blocks=[]),
            json.dumps([1, 2, 3]),
            "{not json",
        ])
        result = mem.import_jsonl(path)
        assert result["sources"] == 0
        assert result["failed"] == 3
        assert [err["line"] for err in result["errors"]] == [1, 2, 3]
        assert "blocks must be a non-empty list" in result["errors"][0]["error"]
        assert "record must be an object" in result["errors"][1]["error"]
    finally:
        mem.close()


def test_control_blank_lines_ignored(tmp_path):
    mem = _memory(tmp_path)
    try:
        path = tmp_path / "blanks.jsonl"
        path.write_text(
            "\n   \n" + _record("a.txt", "alpha beta gamma") + "\n\n",
            encoding="utf-8")
        result = mem.import_jsonl(path)
        assert result["sources"] == 1
        assert result["chunks"] == 1
        assert result["failed"] == 0
        assert result["errors"] == []
    finally:
        mem.close()


def test_control_export_import_roundtrip_provenance(tmp_path):
    mem = DocMemory(tmp_path / "source.db")
    try:
        mem.add_blocks("manual.pdf", [
            {"text": "The launch code is L-7781.", "page": 4,
             "section": "Launch"}], title="Manual",
            meta={"kind": "teacher", "verified": False})
        backup = tmp_path / "backup.jsonl"
        exported = mem.export_jsonl(backup)
        assert exported["sources"] == 1
        assert exported["chunks"] == 1
    finally:
        mem.close()
    restored = DocMemory(tmp_path / "restored.db")
    try:
        imported = restored.import_jsonl(backup)
        assert imported["sources"] == 1
        assert imported["chunks"] == 1
        assert imported["failed"] == 0
        listed = {item["source"]: item for item in restored.sources()}
        assert listed["manual.pdf"]["page_start"] == 4
        assert listed["manual.pdf"]["verified"] is False
        evidence = restored.source_evidence("manual.pdf", page=4)
        assert "L-7781" in evidence["data"][0]["chunk"]
        assert evidence["data"][0]["section"] == "Launch"
    finally:
        restored.close()
