from atomzero.conversation_memory import ConversationMemory


def test_cancel_the_task_targets_the_task_not_an_overlapping_rule():
    memory = ConversationMemory(":memory:")
    memory.add_turn("s", "user", "check the task list")
    memory.add_turn("s", "user", "Do not cancel tasks")
    result = memory.add_turn("s", "user", "cancel the task")
    assert len(result["transitions"]) == 1
    assert [row["state"] for row in memory.records("s", "task")] == [
        "cancelled"]
    assert [row["value"] for row in memory.records(
        "s", "constraint", "active")] == ["Do not cancel tasks"]
    assert memory.records("s", "constraint", "revoked") == []


def test_cancel_that_rule_still_revokes_the_constraint():
    memory = ConversationMemory(":memory:")
    memory.add_turn("s", "user", "Do not cancel tasks")
    result = memory.add_turn("s", "user", "Cancel that rule.")
    assert len(result["transitions"]) == 1
    revoked = memory.records("s", "constraint", "revoked")
    assert len(revoked) == 1
    assert revoked[0]["value"] == "Do not cancel tasks"
