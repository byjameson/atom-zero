from buggy import hanoi_moves


def test_one_disk():
    assert hanoi_moves(1) == [(1, "A", "C")]


def test_two_disks():
    moves = [(1, "A", "B"), (2, "A", "C"), (1, "B", "C")]
    assert hanoi_moves(2) == moves


def test_three_disks():
    moves = [
        (1, "A", "C"),
        (2, "A", "B"),
        (1, "C", "B"),
        (3, "A", "C"),
        (1, "B", "A"),
        (2, "B", "C"),
        (1, "A", "C"),
    ]
    assert hanoi_moves(3) == moves


def test_zero_disks():
    assert hanoi_moves(0) == []


def test_move_count():
    assert len(hanoi_moves(5)) == 31
