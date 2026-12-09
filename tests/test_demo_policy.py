"""Guard the retired 63M demo from returning to current docs."""
from __future__ import annotations

from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
CURRENT_DOCS = [
    "README.md",
    "pyproject.toml",
    "docs/MODEL_CARD.md",
    "docs/MODEL_CARD_150M.md",
    "docs/MODEL_CARD_150M_340.md",
    "docs/MODEL_CARD_150M_350.md",
    "docs/MODEL_CARD_300M.md",
    "docs/PROJECT_OVERVIEW.md",
    "docs/REVIEWER_KIT.md",
    "docs/DEMO_POLICY.md",
    "site/index.html",
]
OLD_DEMO = "modelscope.cn/studios/byjameson/atomzerodemo"


def test_old_demo_is_not_advertised() -> None:
    for name in CURRENT_DOCS:
        text = (ROOT / name).read_text(encoding="utf-8")
        assert OLD_DEMO not in text, name


def test_current_surfaces_do_not_call_63m_the_demo() -> None:
    for name in ("README.md", "site/index.html"):
        text = (ROOT / name).read_text(encoding="utf-8")
        assert "63M CPU demo" not in text, name
        assert "Try the live demo" not in text, name


def test_demo_policy_exists() -> None:
    policy = (ROOT / "docs/DEMO_POLICY.md").read_text(encoding="utf-8")
    assert "retired" in policy.lower()
    assert "current model" in policy.lower()


def test_packaging_points_to_policy_not_demo() -> None:
    text = (ROOT / "pyproject.toml").read_text(encoding="utf-8")
    assert "Demo Policy" in text
    assert "Live Demo" not in text
