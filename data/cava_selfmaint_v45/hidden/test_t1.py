import copy
import sys
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO / "src"))

from atomzero.jobs import JobReceipt

PAYLOAD = {
    "job_id": "job-45",
    "spec_digest": "a" * 64,
    "provider": "local",
    "status": "ok",
    "returncode": 0,
    "outputs": {"out.txt": "b" * 64},
    "started_at": "2026-12-15T10:00:00",
    "finished_at": "2026-12-15T10:01:00",
    "signature": "",
}


def _payload():
    return copy.deepcopy(PAYLOAD)


def test_outputs_are_independent():
    payload = _payload()
    receipt = JobReceipt.from_dict(payload)
    payload["outputs"]["out.txt"] = "c" * 64
    payload["outputs"]["extra.txt"] = "d" * 64
    assert receipt.outputs == {"out.txt": "b" * 64}


def test_purity_and_round_trip():
    payload = _payload()
    before = copy.deepcopy(payload)
    receipt = JobReceipt.from_dict(payload)
    assert payload == before
    assert JobReceipt.from_dict(receipt.to_dict()) == receipt


def test_scalars_and_defaults_preserved():
    receipt = JobReceipt.from_dict(_payload())
    assert receipt.job_id == "job-45"
    assert receipt.status == "ok"
    assert receipt.returncode == 0
    assert receipt.started_at == "2026-12-15T10:00:00"
    assert receipt.signature == ""


def test_missing_and_type_errors_unchanged():
    payload = _payload()
    payload.pop("returncode")
    try:
        JobReceipt.from_dict(payload)
    except ValueError:
        pass
    else:
        raise AssertionError("missing returncode must raise")
    try:
        JobReceipt.from_dict("not-an-object")
    except TypeError:
        pass
    else:
        raise AssertionError("non-object payload must raise TypeError")
