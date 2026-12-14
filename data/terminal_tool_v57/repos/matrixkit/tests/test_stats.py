from matrixkit.stats import trace


def test_trace_sums_main_diagonal():
    assert trace([[1, 2], [3, 4]]) == 5
