"""Tests for the deterministic maintenance-candidate finder."""
import sys
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO))

from research.issue_finder import scan_text, scan_tree


def test_finds_dict_comprehension_over_self_entries():
    source = '''
class Registry:
    def list(self):
        return [{key: value for key, value in item.items()}
                for item in self.items]
'''
    found = scan_text("m.py", source)
    assert [(c.function, c.pattern) for c in found] == [
        ("list", "dict-comprehension")]


def test_finds_direct_loop_variable_return():
    source = '''
class Registry:
    def get(self, name):
        for item in self.items:
            if item["name"] == name:
                return item
        return None
'''
    found = scan_text("m.py", source)
    assert [(c.function, c.pattern) for c in found] == [
        ("get", "direct-entry-return")]


def test_finds_list_comprehension_returning_entries():
    source = '''
class Registry:
    def entries(self):
        return [item for item in self.items]
'''
    found = scan_text("m.py", source)
    assert [(c.function, c.pattern) for c in found] == [
        ("entries", "list-comprehension")]


def test_finds_shallow_dict_copy_return():
    source = '''
class Archive:
    def get(self, report_id):
        for entry in self.reports:
            if entry["id"] == report_id:
                return dict(entry)
        raise KeyError(report_id)
'''
    found = scan_text("m.py", source)
    assert [(c.function, c.pattern) for c in found] == [
        ("get", "shallow-dict-copy")]


def test_ignores_deep_copy_and_plain_scalars():
    source = '''
class Archive:
    def get(self, report_id):
        for entry in self.reports:
            if entry["id"] == report_id:
                return json.loads(json.dumps(entry))
        return None

    def count(self):
        return len(self.reports)
'''
    assert scan_text("m.py", source) == []


def test_scan_tree_skips_unparseable_files(tmp_path):
    (tmp_path / "broken.py").write_text("def nope(:\n", encoding="utf-8")
    good = tmp_path / "good.py"
    good.write_text('''
class R:
    def get(self):
        for item in self.items:
            return item
''', encoding="utf-8")
    found = scan_tree(tmp_path)
    assert [c.path for c in found] == [str(good)]

def test_finds_assignment_dict_comprehension():
    source = """class C:
    def convert(self, payload):
        values = {key: value for key, value in payload.items()}
        return values
"""
    patterns = [c.pattern for c in scan_text("m.py", source)]
    assert "assignment-dict-comprehension" in patterns


def test_finds_constructor_aliasing():
    source = """class R:
    def __init__(self, items=None):
        self.items = items or []
"""
    patterns = [c.pattern for c in scan_text("m.py", source)]
    assert "constructor-alias" in patterns


def test_finds_nested_reference_in_constructed_entries():
    source = """class R:
    def list(self):
        return [{"steps": recipe["steps"], "name": recipe["name"]}
                for recipe in self.recipes]
"""
    patterns = [c.pattern for c in scan_text("m.py", source)]
    assert "nested-reference" in patterns


def test_finds_list_of_dict_copies():
    source = """class A:
    def preview(self):
        return [dict(item) for item in self.removed]
"""
    patterns = [c.pattern for c in scan_text("m.py", source)]
    assert "list-copy" in patterns


def test_finds_returned_alias_of_loop_entry():
    source = """class R:
    def match(self, text):
        best = None
        for skill in self.skills:
            best = skill
        return best
"""
    patterns = [c.pattern for c in scan_text("m.py", source)]
    assert "direct-entry-return" in patterns


def test_finds_session_view_alias_in_top_level_function():
    source = """def task_view(session_data):
    tasks = open_tasks(session_data)
    return {"tasks": tasks, "count": len(tasks)}
"""
    patterns = [c.pattern for c in scan_text("m.py", source)]
    assert "session-view-alias" in patterns

def test_ignores_lookup_map_dict_comprehension():
    source = """class R:
    def check(self, step):
        by_name = {skill["name"]: skill for skill in self.skills}
        return step["name"] in by_name
"""
    patterns = [c.pattern for c in scan_text("m.py", source)]
    assert "assignment-dict-comprehension" not in patterns

def test_nested_reference_only_for_collection_keys():
    source = """class R:
    def list(self):
        return [{"name": recipe["name"], "steps": recipe["steps"]}
                for recipe in self.recipes]
"""
    patterns = [c.pattern for c in scan_text("m.py", source)]
    assert patterns.count("nested-reference") == 1


def test_nested_reference_ignores_scalar_subscripts():
    source = """class R:
    def rows(self):
        return [{"source": row[0], "title": row[1]}
                for row in self.rows]
"""
    patterns = [c.pattern for c in scan_text("m.py", source)]
    assert "nested-reference" not in patterns
