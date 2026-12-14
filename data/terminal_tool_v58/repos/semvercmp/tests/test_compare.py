from semvercmp.compare import compare_versions


def test_compare_versions_major_wins():
    assert compare_versions("2.0.0", "1.9.9") == 1


def test_compare_versions_minor_beats_patch():
    assert compare_versions("1.5.0", "1.4.9") == 1


def test_compare_versions_equal():
    assert compare_versions("1.2.3", "1.2.3") == 0
