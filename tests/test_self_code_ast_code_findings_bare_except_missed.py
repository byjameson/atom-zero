"""Hidden tests for self_code._ast_code_findings bare except detection.

Defect: _ast_code_findings flags except Exception/BaseException (and tuples
containing them) as broad_exception, but an ast.ExceptHandler with type None
(bare ``except:``) produces an empty name set and is silently missed even
though it catches BaseException and is the broadest handler form.
"""
from __future__ import annotations

from atomzero.self_code import audit_tree


def _write(root, relative, text):
    path = root / relative
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding="utf-8")
    return path


def test_bare_except_is_reported_as_broad_exception(tmp_path):
    _write(tmp_path, "src/pkg/mod.py", (
        "def f():\n"
        "    try:\n"
        "        return 1\n"
        "    except:\n"
        "        return None\n"
    ))
    findings = audit_tree(tmp_path)
    assert [(item["kind"], item["severity"], item["line"])
            for item in findings] == [("broad_exception", "medium", 4)]


def test_bare_except_alongside_narrow_handler_is_reported(tmp_path):
    _write(tmp_path, "src/pkg/mod.py", (
        "def f():\n"
        "    try:\n"
        "        return 1\n"
        "    except ValueError:\n"
        "        return 2\n"
        "    except:\n"
        "        return None\n"
    ))
    findings = [
        item for item in audit_tree(tmp_path)
        if item["kind"] == "broad_exception"]
    assert [item["line"] for item in findings] == [6]


def test_bare_except_in_test_file_is_reported(tmp_path):
    _write(tmp_path, "tests/test_mod.py", (
        "def test_f():\n"
        "    try:\n"
        "        return 1\n"
        "    except:\n"
        "        return None\n"
    ))
    assert [item["kind"] for item in audit_tree(tmp_path)] == [
        "broad_exception"]


def test_control_bare_except_is_suppressed_by_same_line_comment(tmp_path):
    _write(tmp_path, "src/pkg/mod.py", (
        "def f():\n"
        "    try:\n"
        "        return 1\n"
        "    except:  # self-code: ignore\n"
        "        return None\n"
    ))
    assert audit_tree(tmp_path) == []


def test_control_bare_except_is_suppressed_by_previous_line_comment(tmp_path):
    _write(tmp_path, "src/pkg/mod.py", (
        "def f():\n"
        "    try:\n"
        "        return 1\n"
        "    # self-code: ignore\n"
        "    except:\n"
        "        return None\n"
    ))
    assert audit_tree(tmp_path) == []


def test_control_exception_and_tuple_handlers_still_reported(tmp_path):
    _write(tmp_path, "src/pkg/mod.py", (
        "def f():\n"
        "    try:\n"
        "        return 1\n"
        "    except Exception:\n"
        "        return None\n"
        "def g():\n"
        "    try:\n"
        "        return 1\n"
        "    except (ValueError, BaseException):\n"
        "        return None\n"
    ))
    findings = [
        item for item in audit_tree(tmp_path)
        if item["kind"] == "broad_exception"]
    assert [item["line"] for item in findings] == [4, 9]


def test_control_narrow_handlers_remain_clean(tmp_path):
    _write(tmp_path, "src/pkg/mod.py", (
        "def f():\n"
        "    try:\n"
        "        return 1\n"
        "    except ValueError:\n"
        "        return None\n"
        "def g():\n"
        "    try:\n"
        "        return 1\n"
        "    except (ValueError, TypeError):\n"
        "        return None\n"
    ))
    assert audit_tree(tmp_path) == []


def test_control_bare_except_finding_is_deterministic(tmp_path):
    _write(tmp_path, "src/pkg/mod.py", (
        "def f():\n"
        "    try:\n"
        "        return 1\n"
        "    except:\n"
        "        return None\n"
    ))
    first = audit_tree(tmp_path)
    second = audit_tree(tmp_path)
    assert first == second
    assert len(first) == 1
    assert first[0]["path"] == "src/pkg/mod.py"
    assert first[0]["finding_id"].startswith("sc-")
