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
