import sys
from pathlib import Path

import pytest

REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO / "src"))

from atomzero.conversation_memory import ConversationMemory


def test_terminal_initial_state_is_rejected(tmp_path):
    mem = ConversationMemory(tmp_path / "memory.db")
    try:
        with pytest.raises(ValueError):
            mem.add_record("s", "constraint", "k", "v", state="revoked")
        with pytest.raises(ValueError):
            mem.add_record("s", "task", "k", "v", state="done")
    finally:
        mem.close()


def test_initial_states_still_work(tmp_path):
    mem = ConversationMemory(tmp_path / "memory.db")
    try:
        mem.add_record("s", "fact", "color", "blue")
        assert mem.records("s", "fact")[0]["state"] == "active"
        mem.add_record("s", "task", "ship", "ship it", state="open")
        assert mem.records("s", "task")[0]["state"] == "open"
    finally:
        mem.close()
