import sys
from pathlib import Path

import pytest

REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO / "src"))

from atomzero.agent_bridge import check_targets


def test_three_targets_sorted():
    packet = {"checks": ["pytest:tests/test_claims.py",
                         "manual:docs/runbook.md",
                         "aisc:spec/main.toml"]}
    assert check_targets(packet) == ["docs/runbook.md", "spec/main.toml",
                                     "tests/test_claims.py"]


def test_duplicates_collapsed():
    packet = {"checks": ["pytest:tests/test_a.py",
                         "pytest: tests/test_a.py",
                         "manual:docs/a.md"]}
    assert check_targets(packet) == ["docs/a.md", "tests/test_a.py"]


def test_malformed_packet_raises():
    with pytest.raises(ValueError):
        check_targets({})
    with pytest.raises(ValueError):
        check_targets({"checks": []})
    with pytest.raises(ValueError):
        check_targets({"checks": ["shell:rm -rf /"]})
