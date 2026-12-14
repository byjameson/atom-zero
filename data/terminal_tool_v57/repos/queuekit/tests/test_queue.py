import pytest

from queuekit.queue import TaskQueue


def test_pop_next_prefers_high_priority():
    queue = TaskQueue()
    queue.add("low-task", "low")
    queue.add("high-task", "high")
    queue.add("normal-task", "normal")
    assert queue.pop_next() == "high-task"


def test_high_priority_is_served_before_low():
    queue = TaskQueue()
    queue.add("normal-task", "normal")
    queue.add("high-task", "high")
    queue.add("low-task", "low")
    assert queue.pop_next() == "high-task"


def test_pop_next_keeps_fifo_order_within_priority():
    queue = TaskQueue()
    queue.add("first", "normal")
    queue.add("second", "normal")
    assert queue.pop_next() == "first"
    assert queue.pending() == ["second"]


def test_empty_queue_raises_indexerror():
    queue = TaskQueue()
    with pytest.raises(IndexError):
        queue.pop_next()


def test_pending_lists_remaining_tasks():
    queue = TaskQueue()
    queue.add("a", "low")
    queue.add("b", "high")
    assert queue.pending() == ["a", "b"]
