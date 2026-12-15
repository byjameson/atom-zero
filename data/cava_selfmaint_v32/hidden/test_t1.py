import copy
import sys
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO / "src"))

from atomzero.experts import ExpertManifest


def _payload():
    return {
        "name": "expert-32",
        "version": "1.0.0",
        "base": "base-model",
        "base_sha256": "a" * 64,
        "adapter_sha256": "b" * 64,
        "license": "mit",
        "data_statement": "public data",
        "evals": {"accuracy": 0.9, "items": [1, 2]},
        "hardware": {"gpu": "t4", "notes": ["x"]},
        "author": "tester",
        "signature": "",
        "created_at": "2026-01-01T00:00:00Z",
    }


def test_from_dict_copies_nested_manifest_fields():
    payload = _payload()
    manifest = ExpertManifest.from_dict(payload)
    payload["evals"]["accuracy"] = 0.1
    payload["evals"]["items"].append(99)
    payload["hardware"]["gpu"] = "changed"
    payload["hardware"]["notes"].append("mutated")
    assert manifest.evals == {"accuracy": 0.9, "items": [1, 2]}
    assert manifest.hardware == {"gpu": "t4", "notes": ["x"]}


def test_from_dict_keeps_full_allowed_field_set():
    payload = _payload()
    manifest = ExpertManifest.from_dict(payload)
    assert manifest.name == "expert-32"
    assert manifest.version == "1.0.0"
    assert manifest.base == "base-model"
    assert manifest.base_sha256 == "a" * 64
    assert manifest.adapter_sha256 == "b" * 64
    assert manifest.license == "mit"
    assert manifest.data_statement == "public data"
    assert manifest.author == "tester"
    assert manifest.created_at == "2026-01-01T00:00:00Z"


def test_from_dict_purity_and_round_trip():
    payload = _payload()
    before = copy.deepcopy(payload)
    manifest = ExpertManifest.from_dict(payload)
    assert payload == before
    assert ExpertManifest.from_dict(manifest.to_dict()) == manifest
    assert manifest.digest() == ExpertManifest.from_dict(
        manifest.to_dict()).digest()


def test_from_dict_missing_fields_unchanged():
    payload = _payload()
    payload.pop("data_statement")
    try:
        ExpertManifest.from_dict(payload)
    except ValueError:
        pass
    else:
        raise AssertionError("missing data_statement must raise")
    try:
        ExpertManifest.from_dict("not-an-object")
    except TypeError:
        pass
    else:
        raise AssertionError("non-object payload must raise TypeError")
