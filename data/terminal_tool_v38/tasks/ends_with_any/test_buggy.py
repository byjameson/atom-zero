from buggy import ends_with_any


def test_first_suffix():
    assert ends_with_any("report.txt", [".txt", ".md"]) is True


def test_second_suffix():
    assert ends_with_any("report.md", [".txt", ".md"]) is True


def test_no_suffix():
    assert ends_with_any("report.csv", [".txt", ".md"]) is False
