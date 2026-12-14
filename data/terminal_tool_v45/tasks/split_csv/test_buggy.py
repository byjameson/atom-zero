from buggy import split_csv


def test_plain_fields():
    assert split_csv("a,b,c") == ["a", "b", "c"]


def test_comma_inside_quotes():
    assert split_csv('"a,b",c') == ["a,b", "c"]


def test_escaped_quotes():
    assert split_csv('"he said ""hi""",ok') == ['he said "hi"', "ok"]


def test_empty_line():
    assert split_csv("") == [""]


def test_quoted_field_in_middle():
    assert split_csv('a,"b,c",d') == ["a", "b,c", "d"]
