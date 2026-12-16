import sys
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO / "src"))

from atomzero.version_diff import audit_document_diff


def test_two_changed_blocks_keep_the_boolean_and_the_separate_count():
    report = audit_document_diff("A\n\nB", "C\n\nD")
    summary = report["summary"]
    assert summary["changed"] is True
    assert summary["changed_blocks"] == 2
    assert type(summary["changed_blocks"]) is int
    assert len(report["changes"]["changed"]) == 2


def test_identical_documents_report_no_changes():
    report = audit_document_diff("A\n\nB", "A\n\nB")
    summary = report["summary"]
    assert summary["changed"] is False
    assert summary["changed_blocks"] == 0
    assert report["changes"]["changed"] == []


def test_pure_addition_keeps_changed_true_with_zero_changed_blocks():
    report = audit_document_diff("A", "A\n\nB", old_label="v1",
                                 new_label="v2")
    summary = report["summary"]
    assert summary["changed"] is True
    assert summary["changed_blocks"] == 0
    assert summary["added"] == 1
    assert summary["removed"] == 0
    assert report["changes"]["added"] == ["B"]
    assert report["old_label"] == "v1"
    assert report["new_label"] == "v2"
    assert report["weights_changed"] is False
    assert report["method"] == "deterministic_block_diff_v1"


def test_one_changed_block_keeps_existing_summary_behavior():
    changed = audit_document_diff("The price is 10.", "The price is 12.")
    summary = changed["summary"]
    assert summary["changed"] is True
    assert summary["changed_blocks"] == 1
    assert changed["changes"]["changed"][0] == {
        "old": "The price is 10.",
        "new": "The price is 12.",
    }


def test_removed_paragraph_still_counts_as_removed():
    report = audit_document_diff("A\n\nB\n\nC", "A\n\nC")
    summary = report["summary"]
    assert summary["changed"] is True
    assert summary["changed_blocks"] == 0
    assert summary["removed"] == 1
    assert report["changes"]["removed"] == ["B"]
