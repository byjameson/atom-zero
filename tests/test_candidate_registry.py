import json

from research import candidate_registry


def _gate(decision="promotable"):
    return {"decision": decision,
            "summary": {"candidate_content_loss": 0.62,
                        "candidate_exact_match": 0.84,
                        "candidate_key_copy_rate": 0.88,
                        "candidate_safety_pass_rate": 1.0},
            "checks": {"safety_ok": {"status": "pass"}}}


def test_decide_passes_when_all_bars_hold():
    decision, reasons = candidate_registry.decide(
        _gate(), 0, {"product_ok": True}, {
            "both_rate": 0.905, "zero_overlap_rate": 0.34})
    assert decision == "promotable"
    assert reasons == []


def test_decide_rejects_each_failed_bar():
    decision, reasons = candidate_registry.decide(
        _gate("not_promotable"), 1, {"product_ok": False}, {
            "both_rate": 0.79, "zero_overlap_rate": 0.36})
    assert decision == "not_promotable"
    assert set(reasons) == {"checkpoint_gate", "self_harm",
                            "product_suite", "multi_both", "drift"}


def test_register_appends_one_jsonl_row(tmp_path):
    path = tmp_path / "candidates.jsonl"
    entry = {"candidate": "checkpoints/c1", "parent": "checkpoints/p1",
             "seed": 13, "decision": "promotable",
             "created": "2026-11-30T00:00:00+00:00"}
    row = candidate_registry.register(entry, path)
    again = candidate_registry.register(entry, path)
    assert row["id"] == again["id"]
    lines = path.read_text(encoding="utf-8").splitlines()
    assert len(lines) == 2
    assert json.loads(lines[0])["candidate"] == "checkpoints/c1"


def test_decide_rejects_parent_drift_even_when_absolute_bars_pass():
    decision, reasons = candidate_registry.decide(
        _gate(), 0, {"product_ok": True},
        {"both_rate": 0.955, "zero_overlap_rate": 0.1875,
         "final_rate": 0.975},
        parent_both=0.94, parent_drift=0.16, parent_final=0.97)
    assert decision == "not_promotable"
    assert "drift_above_parent" in reasons


def test_decide_accepts_candidate_that_beats_parent():
    decision, reasons = candidate_registry.decide(
        _gate(), 0, {"product_ok": True},
        {"both_rate": 0.945, "zero_overlap_rate": 0.155,
         "final_rate": 0.975},
        parent_both=0.94, parent_drift=0.16, parent_final=0.97)
    assert decision == "promotable"
    assert reasons == []


def test_decide_rejects_parent_final_regression():
    decision, reasons = candidate_registry.decide(
        _gate(), 0, {"product_ok": True},
        {"both_rate": 0.95, "zero_overlap_rate": 0.15,
         "final_rate": 0.96},
        parent_both=0.94, parent_drift=0.16, parent_final=0.97)
    assert decision == "not_promotable"
    assert "multi_final_below_parent" in reasons


def test_decide_ignores_missing_optional_gates():
    decision, reasons = candidate_registry.decide(
        _gate(), None, {}, {})
    assert decision == "promotable"
    assert reasons == []
