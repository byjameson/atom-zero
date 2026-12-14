from buggy import simplify_path


def test_parent_climbs_out():
    assert simplify_path("/a/./b/../../c") == "/c"


def test_repeated_slashes():
    assert simplify_path("/a//b/") == "/a/b"


def test_root_parent_keeps_root():
    assert simplify_path("/../") == "/"


def test_partial_parent_move():
    assert simplify_path("/x/y/../z") == "/x/z"
