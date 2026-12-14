from ringlog.buffer import RingBuffer
from ringlog.replay import tail
from ringlog.stats import occupancy


def test_tail_returns_newest_items():
    buffer = RingBuffer(3)
    for item in ["a", "b", "c"]:
        buffer.push(item)
    assert tail(buffer, 2) == ["b", "c"]


def test_occupancy_matches_item_count():
    buffer = RingBuffer(2)
    buffer.push("a")
    buffer.push("b")
    assert occupancy(buffer) == 2
