def test_a_group_one_read_on_a_zero_group_pattern_is_reported():
    from atomzero.defect_scan import regex_group_overreads

    source = r'''
import re


def f(text):
    for pattern in (r"todo", r"(\d+)"):
        match = re.search(pattern, text)
        if match:
            return match.group(1)
'''
    findings = regex_group_overreads(source)
    assert len(findings) == 1
    assert findings[0]["kind"] == "regex_group_overread"
    assert findings[0]["pattern"] == "todo"
    assert findings[0]["groups"] == 0
    assert findings[0]["reads"] == 1


def test_a_group_zero_read_on_a_zero_group_pattern_is_clean():
    from atomzero.defect_scan import regex_group_overreads

    source = r'''
import re


def f(text):
    for pattern in (r"todo",):
        match = re.search(pattern, text)
        if match:
            return match.group(0)
'''
    assert regex_group_overreads(source) == []
