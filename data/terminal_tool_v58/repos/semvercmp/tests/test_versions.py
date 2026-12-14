from semvercmp.ranges import satisfies
from semvercmp.sorting import sort_versions


def test_sort_versions_ascending():
    versions = ["1.2.0", "1.10.0", "1.2.1"]
    assert sort_versions(versions) == ["1.2.0", "1.2.1", "1.10.0"]


def test_satisfies_minimum():
    assert satisfies("1.4.2", "1.4.0") is True
