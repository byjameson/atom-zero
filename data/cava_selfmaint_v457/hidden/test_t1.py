"""Hidden audit74 tests: experts.LocalRegistry.list deep JSON recursion.

Target: atomzero/experts.py::LocalRegistry.list(). json.loads is wrapped only
for (OSError, UnicodeDecodeError, JSONDecodeError, ValueError); deeply nested
valid JSON raises RecursionError, aborting the whole listing instead of
returning a row with error='malformed manifest'. Deep manifest JSON must
become a malformed-manifest row without aborting other rows; valid manifests,
malformed/non-object JSON, invalid UTF-8 and other controls stay unchanged.
CPU-only deterministic.
"""
from __future__ import annotations

import json

from atomzero.experts import LocalRegistry

DEEP_ARRAY = "[" * 1200 + "]" * 1200
DEEP_OBJECT = '{"a":' * 1200 + "1" + "}" * 1200


def _write_manifest(root, name, version, text):
    path = root / name / version / "manifest.json"
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding="utf-8")
    return path


# ---------------------------------------------------------------- defects

def test_defect_deep_array_manifest_returns_malformed_row(tmp_path):
    root = tmp_path / "registry"
    _write_manifest(root, "deep", "1.0.0", DEEP_ARRAY)
    _write_manifest(root, "good", "2.0.0", json.dumps({
        "name": "good-expert", "version": "2.0.0",
        "license": "Apache-2.0"}))
    rows = LocalRegistry(root).list()
    assert len(rows) == 2
    deep = next(row for row in rows if row["name"] == "deep")
    good = next(row for row in rows if row["name"] == "good-expert")
    assert deep["version"] == "1.0.0"
    assert deep["license"] is None
    assert deep["error"] == "malformed manifest"
    assert good["name"] == "good-expert"
    assert good["version"] == "2.0.0"
    assert good["license"] == "Apache-2.0"
    assert "error" not in good


def test_defect_deep_object_manifest_returns_malformed_row(tmp_path):
    root = tmp_path / "registry"
    _write_manifest(root, "deep", "1.0.0", DEEP_OBJECT)
    rows = LocalRegistry(root).list()
    assert len(rows) == 1
    assert rows[0]["name"] == "deep"
    assert rows[0]["version"] == "1.0.0"
    assert rows[0]["error"] == "malformed manifest"


def test_defect_deep_manifest_does_not_abort_later_rows(tmp_path):
    root = tmp_path / "registry"
    _write_manifest(root, "aaa", "1.0.0", DEEP_ARRAY)
    _write_manifest(root, "mid", "1.0.0", json.dumps({"license": "MIT"}))
    _write_manifest(root, "zzz", "1.0.0", DEEP_OBJECT)
    rows = LocalRegistry(root).list()
    names = [row["name"] for row in rows]
    assert names == ["aaa", "mid", "zzz"]
    assert rows[0]["error"] == "malformed manifest"
    assert "error" not in rows[1]
    assert rows[1]["license"] == "MIT"
    assert rows[2]["error"] == "malformed manifest"


def test_defect_deep_manifest_row_path_is_parent_directory(tmp_path):
    root = tmp_path / "registry"
    target = tmp_path / "registry" / "deep" / "9.9.9"
    _write_manifest(root, "deep", "9.9.9", DEEP_ARRAY)
    rows = LocalRegistry(root).list()
    assert rows[0]["path"] == str(target)
    assert rows[0]["error"] == "malformed manifest"


# ---------------------------------------------------------------- controls

def test_control_malformed_and_non_object_json_unchanged(tmp_path):
    root = tmp_path / "registry"
    _write_manifest(root, "broken", "1.0.0", "{not json")
    _write_manifest(root, "array", "1.0.0", "[1, 2, 3]")
    _write_manifest(root, "string", "1.0.0", '"just a string"')
    rows = LocalRegistry(root).list()
    by_name = {row["name"]: row for row in rows}
    for name in ("broken", "array", "string"):
        assert by_name[name]["error"] == "malformed manifest"
        assert by_name[name]["license"] is None


def test_control_invalid_utf8_manifest_unchanged(tmp_path):
    root = tmp_path / "registry"
    path = root / "badenc" / "1.0.0" / "manifest.json"
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(b"\xff\xfe\x00not utf8")
    rows = LocalRegistry(root).list()
    assert len(rows) == 1
    assert rows[0]["error"] == "malformed manifest"


def test_control_valid_manifest_fields_and_fallbacks_unchanged(tmp_path):
    root = tmp_path / "registry"
    _write_manifest(root, "full", "1.0.0", json.dumps({
        "name": "full-expert", "version": "1.2.3",
        "license": "CC-BY-4.0", "extra_key": "ignored"}))
    _write_manifest(root, "slug", "2.0.0", json.dumps({"license": ""}))
    _write_manifest(root, "empty", "3.0.0", "{}")
    rows = LocalRegistry(root).list()
    by_dir = {row["path"].replace("\\", "/").rsplit("/", 2)[-2]: row
              for row in rows}
    assert by_dir["full"]["name"] == "full-expert"
    assert by_dir["full"]["version"] == "1.2.3"
    assert by_dir["full"]["license"] == "CC-BY-4.0"
    assert "error" not in by_dir["full"]
    # When payload name/version is missing, directory name/version are kept.
    assert by_dir["slug"]["name"] == "slug"
    assert by_dir["slug"]["version"] == "2.0.0"
    assert by_dir["slug"]["license"] == ""
    assert by_dir["empty"]["name"] == "empty"
    assert by_dir["empty"]["version"] == "3.0.0"
    assert by_dir["empty"]["license"] is None


def test_control_only_name_version_manifests_are_listed(tmp_path):
    root = tmp_path / "registry"
    _write_manifest(root, "kept", "1.0.0", "{}")
    flat = root / "flat" / "manifest.json"
    flat.parent.mkdir(parents=True, exist_ok=True)
    flat.write_text("{}", encoding="utf-8")
    deeper = root / "a" / "b" / "c" / "manifest.json"
    deeper.parent.mkdir(parents=True, exist_ok=True)
    deeper.write_text("{}", encoding="utf-8")
    rows = LocalRegistry(root).list()
    assert [row["name"] for row in rows] == ["kept"]


def test_control_empty_registry_and_ordering_unchanged(tmp_path):
    root = tmp_path / "registry"
    registry = LocalRegistry(root)
    assert registry.list() == []
    _write_manifest(root, "zeta", "1.0.0", "{}")
    _write_manifest(root, "alpha", "1.0.0", "{}")
    _write_manifest(root, "alpha", "0.9.0", "{}")
    rows = registry.list()
    assert [(row["name"], row["version"]) for row in rows] == [
        ("alpha", "0.9.0"), ("alpha", "1.0.0"), ("zeta", "1.0.0")]
