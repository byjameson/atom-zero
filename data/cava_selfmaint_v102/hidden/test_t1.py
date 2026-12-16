import json
import sys
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO / "src"))

from atomzero import instruction_verifier as iv


def test_main_holdout_resolves_repo_data_root(tmp_path):
    out = tmp_path / "holdout37.json"
    code = iv.main(["--holdout", "37", "--out", str(out)])
    assert code == 0
    report = json.loads(out.read_text(encoding="utf-8"))
    assert "h37" in report
    assert report["h37"]["total"] > 0
    assert report["h37"]["kind_ok"] > 0


def test_main_train_resolves_repo_data_root(capsys):
    code = iv.main(["--train"])
    assert code == 0
    payload = json.loads(capsys.readouterr().out)
    assert "train" in payload
    assert payload["train"]["total"] > 0
    assert payload["train"]["kind_ok"] > 0


def test_main_without_flags_keeps_empty_report_shape(capsys):
    code = iv.main([])
    assert code == 0
    payload = json.loads(capsys.readouterr().out)
    assert payload == {}
