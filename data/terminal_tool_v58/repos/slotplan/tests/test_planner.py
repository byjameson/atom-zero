from slotplan.planner import max_non_overlapping


def test_max_non_overlapping_prefers_finish_order():
    intervals = [(1, 4), (2, 5), (5, 7)]
    assert max_non_overlapping(intervals) == 2


def test_max_non_overlapping_rejects_dense_overlap():
    intervals = [(1, 3), (2, 4), (3, 5)]
    assert max_non_overlapping(intervals) == 2


def test_max_non_overlapping_allows_touching_intervals():
    intervals = [(1, 2), (2, 3), (3, 4)]
    assert max_non_overlapping(intervals) == 3
