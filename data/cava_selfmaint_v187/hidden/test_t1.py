"""Hidden tests for conversation_memory.add_record value update on merge."""
from atomzero.conversation_memory import ConversationMemory


def test_merge_same_key_updates_value_and_fts():
    memory = ConversationMemory(":memory:")
    try:
        first = memory.add_record("s", "fact", "k", "old value alpha")
        second = memory.add_record("s", "fact", "k", "new value beta")
        assert first == second
        rows = memory.records("s", "fact")
        assert len(rows) == 1
        assert rows[0]["value"] == "new value beta"
        fts_values = [
            row[0] for row in memory.db.execute(
                "SELECT value FROM records_fts")]
        assert fts_values == ["new value beta"]
    finally:
        memory.close()


def test_updated_constraint_value_reaches_record_and_context():
    memory = ConversationMemory(":memory:")
    try:
        memory.add_turn(
            "s", "user",
            "Never use paid GPUs for training runs in the evening.")
        memory.add_turn(
            "s", "user",
            "Never use paid GPUs for training runs in the morning.")
        rows = memory.records("s", "constraint", "active")
        assert len(rows) == 1
        assert "morning" in rows[0]["value"]
        assert "evening" not in rows[0]["value"]
        assert "morning" in memory.context("s")
    finally:
        memory.close()


def test_identical_value_still_merges_and_keeps_updated_tags():
    memory = ConversationMemory(":memory:")
    try:
        first = memory.add_record("s", "fact", "k", "same", tags=["alpha"])
        second = memory.add_record("s", "fact", "k", "same", tags=["beta"])
        assert first == second
        rows = memory.records("s", "fact")
        assert len(rows) == 1
        assert rows[0]["value"] == "same"
        assert "beta" in rows[0]["tags"]
    finally:
        memory.close()
