"""Hidden tests for chat_human._parse_list_task_filters priority word order.

Defect: the parser handled "priority high" as a priority filter and bare
"priority" as a sort shorthand, but for natural "high priority" the trailing
word "priority" fell through to the bare sort-word branch. It set
sort="priority" and then parsed the preceding "high" as the priority filter,
so "list tasks high priority" showed "priority first" sorting (and the
public ChatHuman reply header gained ", priority first") even though the user
only requested a priority filter.
"""
from __future__ import annotations

from atomzero.chat_human import ChatHuman, _parse_list_task_filters


def test_high_priority_word_order_is_filter_not_sort():
    assert _parse_list_task_filters("list tasks high priority") == (
        "open", "all", "high", "default", "all")


def test_low_priority_word_order_is_filter_not_sort():
    assert _parse_list_task_filters("list tasks low priority") == (
        "open", "all", "low", "default", "all")


def test_normal_priority_word_order_is_filter_not_sort():
    assert _parse_list_task_filters("list tasks normal priority") == (
        "open", "all", "normal", "default", "all")


def test_high_priority_with_done_status():
    assert _parse_list_task_filters("list tasks done high priority") == (
        "done", "all", "high", "default", "all")


def test_high_priority_with_tag_filter():
    assert _parse_list_task_filters("list tasks tag work high priority") == (
        "open", "all", "high", "default", "work")


def test_high_priority_with_due_filter():
    assert _parse_list_task_filters("list tasks due today high priority") == (
        "open", "today", "high", "default", "all")


def test_chat_human_high_priority_header_has_no_priority_sort(tmp_path):
    human = ChatHuman(tmp_path / "memory.json")
    human.respond("add task pay invoice priority high")
    human.respond("add task read book priority normal")
    reply = human.respond("list tasks high priority")
    assert reply.startswith("Open tasks (priority high): ")
    assert "priority first" not in reply
    assert "pay invoice" in reply
    assert "read book" not in reply


def test_chat_human_low_priority_header_has_no_priority_sort(tmp_path):
    human = ChatHuman(tmp_path / "memory.json")
    human.respond("add task pay invoice priority low")
    human.respond("add task read book priority normal")
    reply = human.respond("list tasks low priority")
    assert reply.startswith("Open tasks (priority low): ")
    assert "priority first" not in reply
    assert "pay invoice" in reply
    assert "read book" not in reply


def test_chat_human_word_orders_agree(tmp_path):
    human = ChatHuman(tmp_path / "memory.json")
    human.respond("add task pay invoice priority high")
    human.respond("add task read book priority normal")
    assert human.respond("list tasks high priority") == human.respond(
        "list tasks priority high")


def test_control_priority_high_word_order_preserved():
    assert _parse_list_task_filters("list tasks priority high") == (
        "open", "all", "high", "default", "all")


def test_control_bare_priority_still_sort_shorthand():
    assert _parse_list_task_filters("list tasks priority") == (
        "open", "all", "all", "priority", "all")


def test_control_due_overdue_priority_still_sort_shorthand():
    assert _parse_list_task_filters(
        "list tasks due overdue priority") == (
        "open", "overdue", "all", "priority", "all")


def test_control_sorted_by_priority_unchanged():
    assert _parse_list_task_filters(
        "list tasks sorted by priority") == (
        "open", "all", "all", "priority", "all")


def test_control_explicit_sort_with_priority_filter():
    assert _parse_list_task_filters(
        "list tasks priority high sort priority") == (
        "open", "all", "high", "priority", "all")
    assert _parse_list_task_filters(
        "list tasks high priority sort priority") == (
        "open", "all", "high", "priority", "all")


def test_control_status_due_and_tag_filters_unchanged():
    assert _parse_list_task_filters(
        "list tasks done due today tag #home") == (
        "done", "today", "all", "default", "home")
