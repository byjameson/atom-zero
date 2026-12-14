import sys
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO / "src"))

import pytest

from atomzero.agent_bridge import (
    build_task_packet,
    check_kinds,
    render_markdown,
)


def _packet():
    action = {
        "action_id": "imp-03",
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


def test_kinds_list():
    assert check_kinds(_packet()) == ["aisc", "manual", "pytest"]


def test_markdown_contains_kinds():
    markdown = render_markdown(_packet())
    lowered = markdown.lower()
    assert "check kinds" in lowered
    assert "pytest" in lowered
    assert "manual" in lowered


def test_invalid_checks_raise():
    with pytest.raises(ValueError):
        check_kinds({"checks": []})
    with pytest.raises(ValueError):
        check_kinds({"checks": ["bogus"]})
