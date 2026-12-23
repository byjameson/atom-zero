"""Hidden audit69 tests: skills.render_skill negative max_chars slice.

Target: atomzero/skills.py::render_skill(). It ends with prompt[:max_chars],
so negative max_chars uses Python negative-slice semantics and returns the
prompt minus trailing characters instead of an empty string for a non-positive
length cap. Negative integer caps must return empty; zero/positive/None and
placeholder rendering stay unchanged.

CPU-only, deterministic, self-contained.
"""
from __future__ import annotations

from atomzero.skills import render_skill

SKILL = {"prompt": "Query={query}"}
HITS = []


def _render(max_chars, query="abc", skill=None, hits=None, previous=""):
    return render_skill(
        SKILL if skill is None else skill, query,
        HITS if hits is None else hits,
        max_chars=max_chars, previous=previous)


# ---------------------------------------------------------------- defects

def test_defect_minus_one_returns_empty():
    assert _render(-1) == ""


def test_defect_minus_five_returns_empty():
    assert _render(-5) == ""


def test_defect_minus_hundred_returns_empty():
    assert _render(-100) == ""


def test_defect_negative_cap_with_unicode_and_context_returns_empty():
    skill = {"prompt": "Türkçe {query} | {context}"}
    hits = [{"chunk": "içerik", "source": "belge.txt", "title": "Belge"}]
    assert _render(-2, query="şğ", skill=skill, hits=hits) == ""


# ---------------------------------------------------------------- controls

def test_control_zero_cap_returns_empty():
    assert _render(0) == ""


def test_control_positive_cap_truncates():
    assert _render(3) == "Que"
    assert _render(7) == "Query=a"


def test_control_cap_at_or_above_length_returns_full():
    full = "Query=abc"
    assert _render(len(full)) == full
    assert _render(6000) == full


def test_control_default_cap_truncates_long_prompt_to_6000():
    skill = {"prompt": "A" * 7000}
    out = render_skill(skill, "q", [])
    assert len(out) == 6000
    assert out == "A" * 6000


def test_control_none_cap_returns_full_prompt():
    skill = {"prompt": "B" * 7000}
    out = render_skill(skill, "q", [], max_chars=None)
    assert out == "B" * 7000


def test_control_context_previous_and_snippet_format_unchanged():
    hits = [{"chunk": "keep {previous} literal", "source": "s", "title": "t"}]
    out = render_skill(
        {"prompt": "{context} | {query}"}, "q", hits,
        max_chars=6000, previous="STEP1")
    assert out == "- keep {previous} literal (source: s) | q"


def test_control_placeholders_not_resubstituted():
    hits = [{"chunk": "SECRET DOC TEXT", "source": "s.txt", "title": "t"}]
    out = render_skill(
        {"prompt": "Q={query}"}, "{context}", hits, max_chars=6000)
    assert out == "Q={context}"
