import sys
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO / "src"))

from atomzero.instruction_check import check_reply


def test_valid_json_after_unrelated_braces_is_accepted():
    row = {"type": "json_keys", "check": {"keys": ["name", "price"]}}
    reply = 'Draft {not json} then result: {"name": "Core A", "price": 12}'
    assert check_reply(row, reply) == (True, "missing=-")


def test_scan_skips_json_object_without_required_keys():
    row = {"type": "json_keys", "check": {"keys": ["name", "price"]}}
    reply = '{"name": "Core A"} then {"name": "Core A", "price": 12}'
    assert check_reply(row, reply) == (True, "missing=-")


def test_plain_json_and_missing_key_note_are_unchanged():
    row = {"type": "json_keys", "check": {"keys": ["name", "price"]}}
    assert check_reply(row, '{"name": "Core A", "price": 12}') == (
        True, "missing=-")
    assert check_reply(row, '{"name": "Core A"}') == (False, "missing=price")


def test_invalid_or_absent_json_notes_are_unchanged():
    row = {"type": "json_keys", "check": {"keys": ["name"]}}
    assert check_reply(row, "no json here") == (False, "no_json")
    assert check_reply(row, "{oops}") == (False, "bad_json")
