import copy
import json
import sys
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO / "src"))

from atomzero.jobs import JobSpec


def _payload():
    return {
        "job_id": "job-31",
        "command": ["python", "train.py"],
        "image": "img",
        "inputs": {"a.txt": "a" * 64},
        "outputs": ["out.txt"],
        "env": {"MODE": "test"},
        "timeout_s": 60,
        "redundancy": 2,
    }


def test_from_dict_copies_nested_collections():
    payload = _payload()
    spec = JobSpec.from_dict(payload)
    payload["command"].append("--extra")
    payload["inputs"]["b.txt"] = "b" * 64
    payload["outputs"].append("other.txt")
    payload["env"]["MODE"] = "changed"
    assert spec.command == ["python", "train.py"]
    assert spec.inputs == {"a.txt": "a" * 64}
    assert spec.outputs == ["out.txt"]
    assert spec.env == {"MODE": "test"}


def test_from_dict_purity_and_round_trip():
    payload = _payload()
    before = copy.deepcopy(payload)
    spec = JobSpec.from_dict(payload)
    assert payload == before
    assert JobSpec.from_dict(spec.to_dict()) == spec
    assert spec.digest() == JobSpec.from_dict(spec.to_dict()).digest()


def test_from_dict_missing_fields_and_types_unchanged():
    for bad in ({"job_id": "j"}, {"command": ["x"]}, {"image": "i"}):
        try:
            JobSpec.from_dict(bad)
        except ValueError:
            pass
        else:
            raise AssertionError("missing required fields must raise")
    try:
        JobSpec.from_dict("not-an-object")
    except TypeError:
        pass
    else:
        raise AssertionError("non-object payload must raise TypeError")


def test_from_dict_scalar_values_preserved():
    payload = _payload()
    spec = JobSpec.from_dict(payload)
    assert spec.job_id == "job-31"
    assert spec.timeout_s == 60
    assert spec.redundancy == 2
