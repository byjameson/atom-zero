import json

from atomzero.self_code import audit_report, audit_tree, main, propose_patch


def _write(root, relative, text):
    path = root / relative
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding="utf-8")
    return path


def test_audit_finds_code_boundaries_without_string_false_positives(tmp_path):
    _write(tmp_path, "src/pkg/mod.py", '''\
import subprocess


def risky(expression):
    """Never use eval() here."""
    subprocess.run(["echo", expression], shell=True)
    return eval(expression)


def broad():
    try:
        return 1 / 0
    except Exception:
        return None
# TODO: narrow this
''')
    _write(tmp_path, "tests/test_mod.py", '''\
from datetime import datetime


def test_now():
    assert datetime.now().year > 2000
''')
    findings = audit_tree(tmp_path)
    kinds = [item["kind"] for item in findings]
    assert "shell_true" in kinds
    assert "dangerous_builtin" in kinds
    assert "broad_exception" in kinds
    assert "todo_marker" in kinds
    assert "wall_clock_test" in kinds
    # The parser sees real calls, so model.eval() and strings are ignored.
    _write(tmp_path, "src/pkg/torch_like.py", '''\
class Model:
    def eval(self):
        return self

Model().eval()
TEXT = "shell=True and eval( are just words"
''')
    assert "shell_true" not in [
        item["kind"] for item in audit_tree(tmp_path)
        if item["path"] == "src/pkg/torch_like.py"]


def test_tuple_form_broad_exceptions_are_flagged(tmp_path):
    _write(tmp_path, "src/pkg/mod.py", '''\
def broad_tuple():
    try:
        return 1
    except (RuntimeError, Exception):
        return None


def bound_broad_tuple():
    try:
        return 1
    except (BaseException, ValueError) as exc:
        return str(exc)


def narrow_tuple():
    try:
        return 1
    except (RuntimeError, ValueError):
        return None


def bound_broad():
    try:
        return 1
    except Exception as exc:
        return str(exc)
''')
    broad = [
        item for item in audit_tree(tmp_path)
        if item["kind"] == "broad_exception"]
    assert [item["line"] for item in broad] == [4, 11, 25]


def test_audit_is_deterministic_and_bounded(tmp_path):
    body = "\n".join(
        f"def f{index}():\n    try:\n        return {index}\n"
        "    except Exception:\n        return None\n"
        for index in range(5))
    _write(tmp_path, "src/pkg/mod.py", body)
    first = audit_tree(tmp_path, max_per_kind=2)
    second = audit_tree(tmp_path, max_per_kind=2)
    assert first == second
    assert len(first) == 2
    assert len({item["finding_id"] for item in first}) == 2


def test_proposals_are_bounded_and_human_gated(tmp_path):
    _write(tmp_path, "src/pkg/mod.py", '''\
def broad():
    try:
        return 1
    except Exception:
        return None
''')
    findings = audit_tree(tmp_path)
    medium = [item for item in findings if item["kind"] == "broad_exception"][0]
    proposal = propose_patch(medium)
    assert proposal["allowed_files"] == [
        "src/pkg/mod.py", "tests/test_mod.py"]
    assert proposal["checks"] == ["pytest:tests/test_mod.py"]
    assert proposal["requires_human"] is True
    assert proposal["auto_apply"] is False
    assert proposal["weights_changed"] is False
    assert proposal["risk"] == "medium"

    high = dict(medium, kind="dangerous_builtin", severity="high")
    high_proposal = propose_patch(high)
    assert high_proposal["risk"] == "high"
    assert high_proposal["checks"] == []
    assert high_proposal["requires_human"] is True


def test_ignore_all_on_same_line_and_previous_line(tmp_path):
    _write(tmp_path, "src/pkg/mod.py", '''\
def same(expression):
    return eval(expression)  # Self-Code: IGNORE


def previous():
    try:
        return 1
    # self-code: ignore
    except Exception:
        return None
''')
    assert audit_tree(tmp_path) == []


def test_ignore_all_hides_todo_markers(tmp_path):
    _write(tmp_path, "src/pkg/mod.py", '''\
# self-code: ignore
# TODO: hidden
# FIXME: visible
''')
    findings = audit_tree(tmp_path)
    assert [(item["kind"], item["line"]) for item in findings] == [
        ("todo_marker", 3)]


def test_ignore_all_hides_markdown_todo(tmp_path):
    _write(tmp_path, "docs/notes.md",
           "# self-code: ignore\nTODO: hidden\n\n# TODO: visible\n")
    assert [item["line"] for item in audit_tree(tmp_path)] == [4]


def test_kind_specific_ignore_keeps_unlisted_kinds(tmp_path):
    _write(tmp_path, "src/pkg/mod.py", '''\
def broad():
    try:
        return 1
    except Exception:  # self-code: ignore broad_exception,shell_true TODO
        return None
''')
    findings = audit_tree(tmp_path)
    assert [item["kind"] for item in findings] == ["todo_marker"]


def test_wrong_kind_does_not_hide_finding(tmp_path):
    _write(tmp_path, "src/pkg/mod.py", '''\
def broad():
    try:
        return 1
    # self-code: ignore todo_marker
    except Exception:
        return None
''')
    findings = audit_tree(tmp_path)
    assert [item["kind"] for item in findings] == ["broad_exception"]


def test_audit_report_summary_and_json(tmp_path, capsys):
    _write(tmp_path, "src/pkg/mod.py", "def f():\n    return 1\n# FIXME later\n")
    report = audit_report(tmp_path, propose=True)
    assert report["summary"]["findings"] == 1
    assert report["summary"]["proposals"] == 1
    assert report["counts"] == {"todo_marker": 1}
    assert report["auto_apply"] is False
    assert report["weights_changed"] is False

    assert main(["--root", str(tmp_path), "--json"]) == 0
    payload = json.loads(capsys.readouterr().out)
    assert payload["counts"] == {"todo_marker": 1}


def test_per_kind_cap_keeps_the_best_ranked_findings(tmp_path):
    from atomzero.self_code import audit_tree

    (tmp_path / "docs").mkdir()
    (tmp_path / "src").mkdir()
    (tmp_path / "docs" / "notes.md").write_text("TODO a\nTODO b\n",
                                               encoding="utf-8")
    (tmp_path / "src" / "mod.py").write_text("# TODO src\n",
                                            encoding="utf-8")
    findings = audit_tree(tmp_path, max_per_kind=2)
    assert [finding["path"] for finding in findings] == [
        "src/mod.py", "docs/notes.md"]


def test_a_string_marker_does_not_suppress(tmp_path):
    from atomzero.self_code import audit_tree

    (tmp_path / "src").mkdir()
    (tmp_path / "src" / "mod.py").write_text(
        'NOTE = "# self-code: ignore"\n'
        "subprocess.run(cmd, shell=True)\n", encoding="utf-8")
    assert [finding["kind"] for finding in audit_tree(tmp_path)] == [
        "shell_true"]


def test_a_comment_marker_still_suppresses(tmp_path):
    from atomzero.self_code import audit_tree

    (tmp_path / "src").mkdir()
    (tmp_path / "src" / "mod.py").write_text(
        "subprocess.run(cmd, shell=True)  # self-code: ignore\n",
        encoding="utf-8")
    assert audit_tree(tmp_path) == []


def test_findings_on_one_line_get_distinct_ids(tmp_path):
    from atomzero.self_code import audit_tree

    (tmp_path / "src").mkdir()
    (tmp_path / "src" / "mod.py").write_text(
        "import subprocess\n"
        "subprocess.run(['a'], shell=True); subprocess.run(['b'], shell=True)\n",
        encoding="utf-8")
    ids = [finding["finding_id"] for finding in audit_tree(tmp_path)]
    assert len(ids) == len(set(ids))


def test_shell_true_is_attributed_to_its_argument_line(tmp_path):
    from atomzero.self_code import audit_tree

    (tmp_path / "src").mkdir()
    (tmp_path / "src" / "mod.py").write_text(
        "import subprocess\nsubprocess.run(\n    cmd,\n"
        "    shell=True)  # self-code: ignore shell_true\n", encoding="utf-8")
    assert audit_tree(tmp_path) == []


def test_proposals_do_not_check_tests_outside_their_scope(tmp_path):
    from atomzero.self_code import audit_report

    (tmp_path / "docs").mkdir()
    (tmp_path / "docs" / "notes.md").write_text("TODO: later\n",
                                               encoding="utf-8")
    proposals = audit_report(tmp_path, propose=True)["proposals"]
    assert proposals
    assert proposals[0]["checks"] == []
