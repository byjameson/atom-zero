import pytest

from ringlog.buffer import RingBuffer


def test_push_and_to_list_keep_order():
    buffer = RingBuffer(3)
    buffer.push("a")
    buffer.push("b")
    assert buffer.to_list() == ["a", "b"]


def test_capacity_must_be_positive():
    with pytest.raises(ValueError):
        RingBuffer(0)


def test_overflow_keeps_newest_items():
    buffer = RingBuffer(3)
    for item in ["a", "b", "c", "d"]:
        buffer.push(item)
    assert buffer.to_list() == ["b", "c", "d"]


def test_occupancy_after_overflow():
    buffer = RingBuffer(2)
    for item in ["a", "b", "c"]:
        buffer.push(item)
    assert len(buffer) == 2
