import sys
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO / "src"))

from atomzero.version_diff import _render, audit_document_diff


def test_human_render_reports_changed_block_count_not_boolean():
    report = audit_document_diff("old text", "new text")
    text = _render(report)
    assert "~1 = 0" in text
    assert "~True" not in text
    assert "~False" not in text


def test_human_render_counts_multiple_changed_blocks():
    report = audit_document_diff("A\n\nB", "C\n\nD")
    text = _render(report)
    assert "~2 = 0" in text
    assert "+0 -0" in text
    assert report["changes"]["changed"] == [
        {"old": "A", "new": "C"},
        {"old": "B", "new": "D"},
    ]


def test_human_render_uses_zero_for_added_or_identical_blocks():
    added = audit_document_diff("A", "A\n\nB")
    added_text = _render(added)
    assert "+1 -0" in added_text
    assert "~0 = 1" in added_text
    assert "~True" not in added_text

    identical = audit_document_diff("A\n\nB", "A\n\nB")
    identical_text = _render(identical)
    assert "~0 = 2" in identical_text
    assert "~False" not in identical_text
