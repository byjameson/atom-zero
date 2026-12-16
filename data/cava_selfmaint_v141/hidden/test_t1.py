import sys
from pathlib import Path

import pytest

REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO / "src"))

from atomzero.copy_tool import extract_pairs


def test_bracket_aside_does_not_break_pair_extraction():
    assert extract_pairs("note: see [appendix]") == [
        ("note", "see [appendix]")]
    assert extract_pairs("a=1; b=see [appendix]") == [
        ("a", "1"), ("b", "see [appendix]")]


def test_pure_bracket_text_still_errors():
    with pytest.raises(ValueError):
        extract_pairs("[hello]")


def test_pair_blocks_still_parse():
    assert extract_pairs("Use [a=1; b=2] and [c=3]") == [
        ("a", "1"), ("b", "2"), ("c", "3")]
