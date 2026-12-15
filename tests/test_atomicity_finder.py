"""Tests for the deterministic error-path atomicity candidate finder."""
import json
import sys
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO))

from research.atomicity_finder import Candidate, main, scan_text, scan_tree


def test_flags_unguarded_save():
    source = '''
class Store:
    def add(self, item):
        self.items.append(item)
        self._save()
'''
    found = scan_text("m.py", source)
    assert len(found) == 1
    hit = found[0]
    assert isinstance(hit, Candidate)
    assert hit.path == "m.py"
    assert hit.line == 5
    assert hit.class_name == "Store"
    assert hit.function == "add"
    assert hit.pattern == "save-without-rollback"
    assert hit.reason == (
        "mutates state then calls self._save() without reload-on-error")


def test_try_except_with_reload_is_guarded():
    source = '''
class Store:
    def mark(self, item):
        item["done"] = True
        try:
            self._save()
        except Exception:
            self._reload()
            raise
'''
    assert scan_text("m.py", source) == []


def test_try_except_without_reload_still_flagged():
    source = '''
class Store:
    def mark(self, item):
        item["done"] = True
        try:
            self._save()
        except Exception:
            pass
    def other(self, item):
        item["x"] = 1
        try:
            self._save()
        except Exception:
            self._repair()
            raise
'''
    found = scan_text("m.py", source)
    assert [(c.function, c.line) for c in found] == [
        ("mark", 6), ("other", 12)]


def test_try_with_mixed_handlers_is_still_flagged():
    source = '''
class Store:
    def mark(self, item):
        item["done"] = True
        try:
            self._save()
        except OSError:
            self._reload()
            raise
        except ValueError:
            raise
'''
    found = scan_text("m.py", source)
    assert [(c.function, c.line) for c in found] == [("mark", 6)]


def test_save_method_itself_is_not_flagged():
    source = '''
class Store:
    def _save(self):
        self._save()
'''
    assert scan_text("m.py", source) == []


def test_multiple_save_sites_reported():
    source = '''
class Store:
    def update(self, item):
        item["a"] = 1
        self._save()
        item["b"] = 2
        try:
            self._save()
        except OSError:
            self._reload()
            raise
        item["c"] = 3
        self._save()
'''
    found = scan_text("m.py", source)
    assert [(c.line, c.function) for c in found] == [
        (5, "update"), (13, "update")]


def test_scan_tree_skips_broken_file(tmp_path):
    (tmp_path / "broken.py").write_text("def nope(:\n", encoding="utf-8")
    good = tmp_path / "good.py"
    good.write_text('''
class Store:
    def add(self):
        self._save()
''', encoding="utf-8")
    found = scan_tree(tmp_path)
    assert [(c.path, c.line, c.function) for c in found] == [
        (str(good), 4, "add")]


def test_cli_json_smoke(tmp_path, capsys):
    target = tmp_path / "m.py"
    target.write_text('''
class Store:
    def add(self):
        self._save()
''', encoding="utf-8")
    assert main([str(tmp_path), "--json"]) == 0
    rows = json.loads(capsys.readouterr().out)
    assert rows == [{
        "path": str(target),
        "line": 4,
        "class_name": "Store",
        "function": "add",
        "pattern": "save-without-rollback",
        "reason": (
            "mutates state then calls self._save() without reload-on-error"),
    }]
