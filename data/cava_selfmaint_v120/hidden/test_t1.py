import sys
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO / "src"))

from atomzero.self_code import _ast_code_findings, audit_tree


def test_bare_now_and_today_do_not_abort_audit_tree(tmp_path):
    tests_dir = tmp_path / "tests"
    tests_dir.mkdir()
    (tests_dir / "test_clock.py").write_text(
        "def test_now():\n"
        "    now()\n"
        "\n"
        "\n"
        "def test_today():\n"
        "    today()\n",
        encoding="utf-8",
    )
    assert audit_tree(tmp_path) == []


def test_attribute_clock_calls_are_still_flagged():
    source = (
        "from datetime import date, datetime\n"
        "\n"
        "\n"
        "def test_clock():\n"
        "    datetime.now()\n"
        "    date.today()\n"
    )
    findings = _ast_code_findings(
        "tests/test_clock.py", source, is_test=True)
    wall = [finding for finding in findings
            if finding["kind"] == "wall_clock_test"]
    assert len(wall) == 2
    assert [finding["line"] for finding in wall] == [5, 6]
