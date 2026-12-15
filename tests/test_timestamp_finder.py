"""Tests for the timestamp/timezone candidate finder."""
import json
import sys
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO))

from research.timestamp_finder import Candidate, main, scan_text, scan_tree


def test_flags_naive_now_without_tz():
    source = '''
from datetime import datetime, timezone
def score(record, *, now=None):
    now = now or datetime.now(timezone.utc)
    return now
'''
    found = scan_text("m.py", source)
    assert [(c.function, c.pattern) for c in found] == [
        ("score", "naive-now-without-tz")]


def test_ignores_normalized_now_parameter():
    source = '''
from datetime import datetime, timezone
def score(record, *, now=None):
    now = now or datetime.now(timezone.utc)
    if now.tzinfo is None:
        now = now.replace(tzinfo=timezone.utc)
    return now
'''
    assert scan_text("m.py", source) == []


def test_flags_lexical_timestamp_sort_but_not_parsed_key():
    bad = '''
def order(runs):
    return sorted(runs, key=lambda item: (item["at"], item["commit"]))
'''
    good = '''
def order(runs):
    return sorted(runs, key=lambda item: (_time_key(item["at"]), item["commit"]))
'''
    assert [c.pattern for c in scan_text("m.py", bad)] == [
        "lexical-timestamp-sort"]
    assert scan_text("m.py", good) == []


def test_flags_raw_datetime_stamp_but_not_guarded_ternary():
    bad = '''
import time
def build(now=None):
    stamp = (now or time.strftime("%Y-%m-%d %H:%M"))
    return stamp
'''
    good = '''
import time
from datetime import datetime
def build(now=None):
    stamp = (now.strftime("%Y-%m-%d %H:%M")
             if isinstance(now, datetime)
             else str(now or time.strftime("%Y-%m-%d %H:%M")))
    return stamp
'''
    assert [c.pattern for c in scan_text("m.py", bad)] == [
        "raw-datetime-stamp"]
    assert scan_text("m.py", good) == []


def test_flags_ignored_now_anchor_in_binop_only():
    bad = '''
from datetime import datetime, timedelta
def review(now=None):
    cutoff = datetime.now() - timedelta(days=7)
    return cutoff
'''
    good = '''
from datetime import datetime, timezone, timedelta
def review(now=None):
    moment = now or datetime.now(timezone.utc)
    return moment - timedelta(days=7)
'''
    fallback = '''
from datetime import datetime, timedelta
def review(now=None):
    if now is None:
        now = datetime.now()
    return now - timedelta(days=7)
'''
    assert [c.pattern for c in scan_text("m.py", bad)] == [
        "ignored-now-anchor"]
    assert scan_text("m.py", good) == []
    assert scan_text("m.py", fallback) == []


def test_flags_tzinfo_strip_without_astimezone():
    bad = '''
from datetime import datetime
def recent(value, cutoff):
    parsed = datetime.fromisoformat(value)
    if parsed.tzinfo is not None:
        parsed = parsed.replace(tzinfo=None)
    return parsed >= cutoff
'''
    good = '''
from datetime import datetime
def recent(value, cutoff):
    parsed = datetime.fromisoformat(value)
    if parsed.tzinfo is not None:
        parsed = parsed.astimezone().replace(tzinfo=None)
    return parsed >= cutoff
'''
    assert "strip-tzinfo-without-conversion" in [
        c.pattern for c in scan_text("m.py", bad)]
    assert "strip-tzinfo-without-conversion" not in [
        c.pattern for c in scan_text("m.py", good)]


def test_flags_naive_aware_compare_only_for_compared_values():
    bad = '''
from datetime import datetime
def recent(item, cutoff_ts):
    parsed = datetime.fromisoformat(item["created"])
    return parsed >= datetime.fromtimestamp(cutoff_ts)
'''
    good = '''
from datetime import datetime
def parse(value):
    return _as_local(datetime.fromisoformat(value))
def epoch(value):
    return datetime.fromtimestamp(value)
'''
    assert [c.pattern for c in scan_text("m.py", bad)] == [
        "naive-aware-compare"]
    assert scan_text("m.py", good) == []


def test_flags_strict_iso_strptime_but_not_date_only():
    bad = '''
from datetime import datetime, timezone
def age(raw):
    return datetime.strptime(raw, "%Y-%m-%dT%H:%M:%S").replace(tzinfo=timezone.utc)
'''
    good = '''
from datetime import datetime, timezone
def due(raw):
    return datetime.strptime(raw, "%Y-%m-%d").replace(tzinfo=timezone.utc)
'''
    assert [c.pattern for c in scan_text("m.py", bad)] == [
        "strict-iso-strptime"]
    assert scan_text("m.py", good) == []


def test_scan_tree_skips_broken_file(tmp_path):
    (tmp_path / "broken.py").write_text("def nope(:\n", encoding="utf-8")
    good = tmp_path / "good.py"
    good.write_text(
        "from datetime import datetime\ndef f(v):\n"
        "    return datetime.strptime(v, \"%Y-%m-%dT%H:%M:%S\")\n",
        encoding="utf-8")
    found = scan_tree(tmp_path)
    assert [(c.path, c.function) for c in found] == [(str(good), "f")]


def test_cli_json_smoke(tmp_path, capsys):
    target = tmp_path / "m.py"
    target.write_text(
        "from datetime import datetime\n"
        "def f(v):\n"
        "    return datetime.strptime(v, \"%Y-%m-%dT%H:%M:%S\")\n",
        encoding="utf-8")
    assert main([str(tmp_path), "--json"]) == 0
    rows = json.loads(capsys.readouterr().out)
    assert rows == [{
        "path": str(target),
        "line": 3,
        "class_name": "",
        "function": "f",
        "pattern": "strict-iso-strptime",
        "reason": "strptime format rejects valid trailing Z, offset "
                  "and fractional ISO timestamps",
    }]
