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


def test_flags_get_based_and_named_lexical_timestamp_sort_keys():
    bad_rank = '''
def rank(rows):
    rows.sort(key=lambda row: (
        -row["score"], str(row.get("valid_from") or ""), str(row.get("id") or "")))
    return rows
'''
    bad_named = '''
def archive(entries):
    def sort_key(entry):
        return str(entry.get("exported_at", ""))
    return sorted(entries, key=sort_key)
'''
    bad_lambda = '''
def split(entries):
    return sorted(
        entries, key=lambda item: str(item.get("exported_at", "")),
        reverse=True)
'''
    good = '''
from datetime import datetime
def archive(entries):
    def sort_key(entry):
        return datetime.fromisoformat(
            str(entry.get("valid_from") or "")).timestamp()
    return sorted(entries, key=sort_key)
'''
    for source in (bad_rank, bad_named, bad_lambda):
        assert [c.pattern for c in scan_text("m.py", source)] == [
            "lexical-timestamp-sort"]
    assert scan_text("m.py", good) == []


def test_flags_lexical_timestamp_compare_but_not_parsed_or_date_only():
    bad = '''
def latest(events):
    last_at = ""
    for event in events:
        if event["at"] > last_at:
            last_at = event["at"]
    return last_at
'''
    bad_get = '''
def latest(records):
    best = ""
    for record in records:
        if record.get("at", "") > best:
            best = record.get("at", "")
    return best
'''
    parsed = '''
from datetime import datetime
def latest(events, cutoff):
    return any(
        datetime.fromisoformat(event["at"]) > cutoff for event in events)
'''
    date_only = '''
def overdue(tasks, today):
    return [task for task in tasks if str(task["due"]) < today]
'''
    for source in (bad, bad_get):
        assert [c.pattern for c in scan_text("m.py", source)] == [
            "lexical-timestamp-compare"]
    assert scan_text("m.py", parsed) == []
    assert scan_text("m.py", date_only) == []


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


def test_flags_time_strptime_strict_iso_but_not_date_only():
    bad = '''
import time
def recover(item):
    return time.mktime(time.strptime(
        str(item.get("started_at", "")), "%Y-%m-%dT%H:%M:%S"))
'''
    good = '''
import time
def recover(item):
    return time.strptime(
        str(item.get("started_at", "")), "%Y-%m-%d")
'''
    assert [c.pattern for c in scan_text("m.py", bad)] == [
        "strict-iso-strptime"]
    assert scan_text("m.py", good) == []


def test_flags_aware_date_extraction_but_not_converted():
    bad_now = '''
from datetime import datetime
def today(now=None):
    if isinstance(now, datetime):
        return now.date().isoformat()
    return ""
'''
    bad_iso = '''
from datetime import datetime
def day(value):
    return datetime.fromisoformat(value).date()
'''
    bad_slice = '''
from datetime import date
def day(text):
    return date.fromisoformat(text[:10])
'''
    good = '''
from datetime import datetime
def today(now=None):
    if isinstance(now, datetime):
        return now.astimezone().date().isoformat()
    return ""
'''
    good_local = '''
from datetime import datetime
def day(value):
    moment = datetime.fromisoformat(value)
    if moment.tzinfo is not None:
        moment = moment.astimezone()
    return moment.date()
'''
    for source in (bad_now, bad_iso, bad_slice):
        assert [c.pattern for c in scan_text("m.py", source)] == [
            "aware-date-without-conversion"]
    assert scan_text("m.py", good) == []
    assert scan_text("m.py", good_local) == []


def test_flags_literal_z_strftime_without_utc_conversion():
    bad = '''
import time
def promote(now=None):
    stamp = (now.strftime("%Y-%m-%dT%H:%M:%SZ")
             if hasattr(now, "strftime")
             else str(now or time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())))
    return stamp
'''
    good_astimezone = '''
from datetime import timezone
def promote(now):
    return now.astimezone(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
'''
    good_utcnow = '''
from datetime import datetime, timezone
def now_stamp():
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
'''
    good_gmtime = '''
import time
def now_stamp():
    return time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())
'''
    assert [(c.function, c.pattern) for c in scan_text("m.py", bad)] == [
        ("promote", "literal-z-without-utc")]
    assert scan_text("m.py", good_astimezone) == []
    assert scan_text("m.py", good_utcnow) == []
    assert scan_text("m.py", good_gmtime) == []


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
