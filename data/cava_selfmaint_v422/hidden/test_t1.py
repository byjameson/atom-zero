"""Hidden audit65 tests: defect_scan ignores multi-argument match.group reads.

Target: atomzero/defect_scan.py::_group_reads(). It only accepts
len(node.args)==1, so match.group(1, 2) (which reads group 2) is ignored and
regex_group_overreads misses real overreads on 1-group patterns. Multi-arg
constant integer group indices must all contribute to the highest read index;
existing single-arg/clean/compile-error behavior stays unchanged.

CPU-only, deterministic, self-contained.
"""
from __future__ import annotations

from atomzero.defect_scan import regex_group_overreads


def _source(pattern_list, body_call):
    return (
        "import re\n"
        "def f(text):\n"
        f"    for pattern in ({pattern_list},):\n"
        "        match = re.search(pattern, text)\n"
        "        if match:\n"
        f"            return {body_call}\n"
    )


# ---------------------------------------------------------------- defects

def test_defect_multiarg_group_reads_second_group():
    src = _source('r"(\\d+)"', "match.group(1, 2)")
    findings = regex_group_overreads(src)
    assert len(findings) == 1
    assert findings[0]["kind"] == "regex_group_overread"
    assert findings[0]["groups"] == 1
    assert findings[0]["reads"] == 2


def test_defect_multiarg_zero_and_one_on_zero_group_pattern():
    src = _source('r"todo"', "match.group(0, 1)")
    findings = regex_group_overreads(src)
    assert len(findings) == 1
    assert findings[0]["groups"] == 0
    assert findings[0]["reads"] == 1


def test_defect_multiarg_group_reads_highest_index():
    src = _source('r"(\\d+)"', "match.group(0, 1, 2, 3)")
    findings = regex_group_overreads(src)
    assert len(findings) == 1
    assert findings[0]["reads"] == 3


def test_defect_multiarg_overread_on_second_pattern():
    src = _source('r"(\\d+)-(\\d+)-x", r"(\\d+)"', "match.group(1, 2)")
    findings = regex_group_overreads(src)
    assert len(findings) == 1
    assert findings[0]["pattern"] == "(\\d+)"
    assert findings[0]["groups"] == 1
    assert findings[0]["reads"] == 2


def test_defect_multiarg_in_assignment_expression():
    src = (
        "import re\n"
        "def f(text):\n"
        "    for pattern in (r'(\\d+)',):\n"
        "        match = re.search(pattern, text)\n"
        "        if match:\n"
        "            value = match.group(1, 2)\n"
        "            return value\n"
    )
    findings = regex_group_overreads(src)
    assert len(findings) == 1
    assert findings[0]["reads"] == 2


# ---------------------------------------------------------------- controls

def test_control_single_arg_overread_still_reported():
    src = _source('r"(\\d+)"', "match.group(2)")
    findings = regex_group_overreads(src)
    assert len(findings) == 1
    assert findings[0]["groups"] == 1
    assert findings[0]["reads"] == 2


def test_control_multiarg_clean_on_enough_groups():
    src = _source('r"(\\d+)-(\\d+)"', "match.group(1, 2)")
    assert regex_group_overreads(src) == []


def test_control_group_zero_on_zero_group_clean():
    src = _source('r"todo"', "match.group(0)")
    assert regex_group_overreads(src) == []


def test_control_nonconstant_argument_ignored():
    src = (
        "import re\n"
        "def f(text, i):\n"
        "    for pattern in (r'(\\d+)',):\n"
        "        match = re.search(pattern, text)\n"
        "        if match:\n"
        "            return match.group(1, i)\n"
    )
    assert regex_group_overreads(src) == []


def test_control_unrelated_call_ignored():
    src = _source('r"todo"', "helper(1, 2)")
    assert regex_group_overreads(src) == []


def test_control_compile_error_unchanged():
    src = _source('r"(\\d+"', "match.group(1, 2)")
    findings = regex_group_overreads(src)
    assert [item["kind"] for item in findings] == ["regex_compile_error"]
