import sys
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO / "src"))

import pytest

from atomzero.agent_bridge import (
    build_task_packet,
    check_summary,
    render_markdown,
)


def _packet():
    action = {
        "action_id": "imp-01",
        "kind": "fix_claims",
        "title": "Fix claims",
        "detail": "Make the claims test pass.",
        "acceptance": "pytest passes",
        "requires_human": True,
    }
    return build_task_packet(
        action,
        allowed_files=["src/atomzero/claims.py"],
        checks=[
            "pytest:tests/test_claims.py",
            "aisc:docs/aisc/x.toml",
            "manual:docs/review.md",
        ],
    )


def test_summary_counts():
    summary = check_summary(_packet())
    assert summary == {"total": 3, "pytest": 1, "aisc": 1, "manual": 1}


def test_markdown_contains_summary():
    markdown = render_markdown(_packet())
    lowered = markdown.lower()
    assert "check summary" in lowered
    assert "3" in markdown
    assert "pytest" in lowered


def test_invalid_checks_raise():
    with pytest.raises(ValueError):
        check_summary({"checks": []})
    with pytest.raises(ValueError):
        check_summary({"checks": ["bogus"]})
