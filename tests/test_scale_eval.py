"""500-task scale-set construction checks (no model load)."""
from __future__ import annotations

from research.scale_eval import doc_tasks, math_tasks


def test_math_set_is_260_unique_integer_tasks() -> None:
    rows = math_tasks()
    assert len(rows) == 260
    assert len({row["id"] for row in rows}) == 260
    for row in rows:
        assert row["domain"] == "math"
        assert int(row["expected"]) == int(row["expected"])
        assert row["passed"] is True


def test_document_set_is_the_authored_100() -> None:
    rows = doc_tasks()
    assert len(rows) == 100
    assert all(row["domain"] == "document" for row in rows)
    assert all(row["passed"] for row in rows)


def test_scale_report_gate_passes() -> None:
    import json
    from pathlib import Path

    root = Path(__file__).resolve().parents[1]
    report = json.loads(
        (root / "research/results/scale_eval_500.json").read_text(
            encoding="utf-8"))
    assert report["gate"]["passed"] is True
    assert report["code_pass_rate"] > 0
    assert report["routing"]["unsafe"] == 0
    assert report["specialists"]["code"]["retention"] == 1.0


def test_live_runner_report_is_complete() -> None:
    import json
    from pathlib import Path

    root = Path(__file__).resolve().parents[1]
    report = json.loads(
        (root / "research/results/live_expert_572.json").read_text(
            encoding="utf-8"))
    assert report["total"] == 572
    assert report["routing"]["unsafe"] == 0
    assert report["specialists"]["code"]["retention"] == 1.0
    assert report["specialists"]["document"]["retention"] == 1.0
    assert report["safety"]["passed"] == 72


def test_hard_probe_has_no_unsafe_routes() -> None:
    import json
    from pathlib import Path

    root = Path(__file__).resolve().parents[1]
    report = json.loads(
        (root / "research/results/expert_pilot_router_calibrated.json").read_text(
            encoding="utf-8"))
    assert report["noisy_routing"]["unsafe"] == 0
    assert report["noisy_280"]["unsafe"] == 0


def test_continual_learning_experiment_is_rejected() -> None:
    import json
    from pathlib import Path

    root = Path(__file__).resolve().parents[1]
    report = json.loads(
        (root / "research/results/continual_learning_report.json").read_text(
            encoding="utf-8"))
    assert report["verdict"] == "rejected"
    assert report["new_skill"]["after"]["passed"] == 0
    assert report["retention"]["after"]["passed"] < report["retention"]["before"]["passed"]


def test_continual_replay_variants_are_rejected() -> None:
    import json
    from pathlib import Path

    root = Path(__file__).resolve().parents[1]
    report = json.loads(
        (root / "research/results/continual_learning_v2.json").read_text(
            encoding="utf-8"))
    assert report["verdict"] == "rejected"
    assert report["gate"]["passed"] is False
    assert report["variants"]["replay_30"]["new"]["passed"] == 6
    assert report["variants"]["replay_30"]["retention"]["passed"] == 2


def test_interpolated_adapter_is_a_candidate() -> None:
    import json
    from pathlib import Path

    root = Path(__file__).resolve().parents[1]
    report = json.loads(
        (root / "research/results/continual_interp_report.json").read_text(
            encoding="utf-8"))
    assert report["verdict"] == "candidate"
    assert report["gate"]["passed"] is True
    assert report["interpolated"]["new"]["passed"] == 8
    assert report["interpolated"]["retention"]["passed"] == 3


def test_interpolation_larger_slice_is_rejected() -> None:
    import json
    from pathlib import Path

    root = Path(__file__).resolve().parents[1]
    report = json.loads(
        (root / "research/results/continual_interp_20x25.json").read_text(
            encoding="utf-8"))
    assert report["verdict"] == "rejected"
    assert report["gate"]["passed"] is False
    assert report["interpolated"]["new"]["passed"] > report["baseline"]["new"]["passed"]
    assert report["interpolated"]["retention"]["passed"] < report["baseline"]["retention"]["passed"]


def test_interpolation_50x30_is_rejected() -> None:
    import json
    from pathlib import Path

    root = Path(__file__).resolve().parents[1]
    report = json.loads(
        (root / "research/results/continual_interp_50x30.json").read_text(
            encoding="utf-8"))
    assert report["verdict"] == "rejected"
    assert report["gate"]["passed"] is False
    assert report["interpolated"]["new"]["total"] == 50
    assert report["interpolated"]["retention"]["total"] == 30


def test_interp075_is_retention_safe_not_a_gain() -> None:
    import json
    from pathlib import Path

    root = Path(__file__).resolve().parents[1]
    report = json.loads(
        (root / "research/results/continual_interp075_50x30.json").read_text(
            encoding="utf-8"))
    assert report["gate"]["passed"] is True
    assert report["verdict"] == "retention-safe candidate"
    assert report["interpolated"]["new"]["passed"] == report["baseline"]["new"]["passed"]
    assert report["interpolated"]["retention"]["passed"] == report["baseline"]["retention"]["passed"]


def test_multi_update_from_075_is_rejected() -> None:
    import json
    from pathlib import Path

    root = Path(__file__).resolve().parents[1]
    report = json.loads(
        (root / "research/results/continual_update2_075_50x30.json").read_text(
            encoding="utf-8"))
    assert report["verdict"] == "rejected"
    assert report["gate"]["passed"] is False
    assert report["update2"]["retention"]["passed"] < report["baseline"]["retention"]["passed"]


def test_l2sp_update_is_rejected_by_retention() -> None:
    import json
    from pathlib import Path

    root = Path(__file__).resolve().parents[1]
    report = json.loads(
        (root / "research/results/continual_l2sp_update2_50x30.json").read_text(
            encoding="utf-8"))
    assert report["verdict"] == "rejected"
    assert report["gate"]["passed"] is False
    assert report["l2sp"]["new"]["passed"] > report["baseline"]["new"]["passed"]
    assert report["l2sp"]["retention"]["passed"] < report["baseline"]["retention"]["passed"]


def test_kl_update_passes_without_retention_loss() -> None:
    import json
    from pathlib import Path

    root = Path(__file__).resolve().parents[1]
    report = json.loads(
        (root / "research/results/continual_kl_update2_50x30.json").read_text(
            encoding="utf-8"))
    assert report["verdict"] == "candidate"
    assert report["gate"]["passed"] is True
    assert report["kl_update"]["new"]["passed"] > report["baseline"]["new"]["passed"]
    assert report["kl_update"]["retention"]["passed"] == report["baseline"]["retention"]["passed"]


def test_second_kl_update_is_rejected() -> None:
    import json
    from pathlib import Path

    root = Path(__file__).resolve().parents[1]
    report = json.loads(
        (root / "research/results/continual_kl_update3_50x30.json").read_text(
            encoding="utf-8"))
    assert report["verdict"] == "rejected"
    assert report["gate"]["passed"] is False
    assert report["update3"]["new"]["passed"] > report["baseline"]["new"]["passed"]
    assert report["update3"]["retention"]["passed"] < report["baseline"]["retention"]["passed"]


def test_kl_beta2_two_step_sequence_passes() -> None:
    import json
    from pathlib import Path

    root = Path(__file__).resolve().parents[1]
    report = json.loads(
        (root / "research/results/continual_kl_update3_b2_50x30.json").read_text(
            encoding="utf-8"))
    assert report["verdict"] == "candidate"
    assert report["gate"]["passed"] is True
    assert report["update"]["new"]["passed"] == 27
    assert report["update"]["retention"]["passed"] == 12


def test_third_kl_update_passes_but_is_not_best() -> None:
    import json
    from pathlib import Path

    root = Path(__file__).resolve().parents[1]
    report = json.loads(
        (root / "research/results/continual_kl_update4_50x30.json").read_text(
            encoding="utf-8"))
    assert report["verdict"] == "candidate"
    assert report["gate"]["passed"] is True
    assert report["update"]["new"]["passed"] == 26
    assert report["update"]["retention"]["passed"] == 12


def test_fourth_kl_update_is_rejected_on_strict_rule() -> None:
    import json
    from pathlib import Path

    root = Path(__file__).resolve().parents[1]
    report = json.loads(
        (root / "research/results/continual_kl_update5_50x30.json").read_text(
            encoding="utf-8"))
    assert report["verdict"] == "rejected"
    assert report["gate"]["passed"] is False
    assert report["gate"]["new_must_exceed"] == 27
    assert report["update"]["new"]["passed"] == 27
    assert report["update"]["retention"]["passed"] == 12
    assert report["data_disjointness"]["overlap"] == "none"


def test_fifth_kl_update_passes_triple_gate() -> None:
    import json
    from pathlib import Path

    root = Path(__file__).resolve().parents[1]
    report = json.loads(
        (root / "research/results/continual_kl_update6_50x30_clean.json")
        .read_text(encoding="utf-8"))
    assert report["verdict"] == "candidate"
    assert report["gate"]["passed"] is True
    assert report["update"]["new"]["passed"] == 28
    assert report["update"]["retention"]["passed"] == 12
    assert report["clean_retention"]["base"]["passed"] == 13
    assert report["clean_retention"]["parent"]["passed"] == 15
    assert report["clean_retention"]["update"]["passed"] == 15
    assert report["clean_retention"]["raw"]["base"]["passed"] == 14
    assert report["clean_retention"]["raw"]["base"]["passed"] == 14
    assert report["clean_retention"]["raw"]["parent"]["passed"] == 16
    assert report["clean_retention"]["raw"]["update"]["passed"] == 16
    assert report["clean_retention"]["audited_leaks"] == ["mbpp_49", "mbpp_67"]
    assert report["gate"]["clean_retention_min"] == 15
    assert report["training_rows"]["verified_selfgen"] == 14
    assert "none in the corrected" in report["data_disjointness"]["overlap"]


def test_second_seed_replication_is_rejected() -> None:
    import json
    from pathlib import Path

    root = Path(__file__).resolve().parents[1]
    report = json.loads(
        (root / "research/results/continual_kl_update7_s89_replication.json")
        .read_text(encoding="utf-8"))
    assert report["verdict"] == "rejected"
    assert report["gate"]["passed"] is False
    assert report["update"]["new"]["passed"] == 26
    assert report["update"]["retention"]["passed"] == 12
    assert report["update"]["clean_41_70"]["passed"] == 15
    assert report["update"]["clean_41_99"]["passed"] == 29
    assert report["parent"]["clean_41_99"]["passed"] == 29
    assert report["update"]["clean_41_70_raw"]["passed"] == 16
    assert report["update"]["clean_41_99_raw"]["passed"] == 30
    assert report["parent"]["clean_41_99_raw"]["passed"] == 30
    assert all(report["gate"]["complete"].values())

