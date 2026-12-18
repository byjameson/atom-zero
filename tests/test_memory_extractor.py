"""Closed-schema proposals: the model can suggest, not mutate."""
from __future__ import annotations

from atomzero.cava_agent import CavaAgent
from atomzero.memory_extractor import MemoryExtractor, parse_proposals


def test_parse_valid_proposals() -> None:
    raw = ('[{"type": "task", "value": "upload the dataset", '
           '"confidence": 0.9}, {"type": "constraint", '
           '"value": "Never use paid GPUs", "confidence": 1.4}]')
    rows = parse_proposals(raw)
    assert rows == [
        {"type": "task", "value": "upload the dataset", "confidence": 0.9},
        {"type": "constraint", "value": "Never use paid GPUs",
         "confidence": 1.0},
    ]


def test_parse_fenced_json_with_leading_text() -> None:
    raw = 'Here are the records:\n```json\n[{"type": "decision", ' \
          '"value": "We will launch on Monday", "confidence": 0.7}]\n```'
    rows = parse_proposals(raw)
    assert len(rows) == 1
    assert rows[0]["type"] == "decision"


def test_unknown_types_and_bad_values_are_dropped() -> None:
    raw = ('[{"type": "emotion", "value": "happy"}, '
           '{"type": "task", "value": ""}, '
           '{"type": "task", "value": "' + "x" * 501 + '"}, '
           '{"type": "fact", "value": "seed 23 finished", "confidence": true}]')
    rows = parse_proposals(raw)
    assert rows == [{"type": "fact", "value": "seed 23 finished",
                     "confidence": 0.5}]


def test_model_cannot_set_state_or_ids() -> None:
    raw = ('[{"type": "task", "value": "upload the dataset", '
           '"state": "done", "id": "m_evil", "confidence": 0.8}]')
    rows = parse_proposals(raw)
    assert rows == [{"type": "task", "value": "upload the dataset",
                     "confidence": 0.8}]
    assert "state" not in rows[0] and "id" not in rows[0]


def test_duplicates_are_merged_case_insensitively() -> None:
    raw = ('[{"type": "task", "value": "Send the invoice"}, '
           '{"type": "task", "value": "send the invoice"}]')
    assert len(parse_proposals(raw)) == 1


def test_malformed_output_fails_closed() -> None:
    assert parse_proposals("not json") == []
    assert parse_proposals('{"type": "task", "value": "x"}') == []
    assert parse_proposals("[") == []
    assert parse_proposals("") == []


def test_max_items_is_enforced() -> None:
    raw = "[" + ",".join(
        f'{{"type": "task", "value": "task {i}"}}' for i in range(20)) + "]"
    assert len(parse_proposals(raw, max_items=3)) == 3


def test_generator_failure_returns_no_proposals() -> None:
    def broken(prompt: str) -> str:
        raise RuntimeError("model down")

    extractor = MemoryExtractor(generator=broken)
    assert extractor.propose("upload the dataset") == []


def test_prompt_contains_closed_schema() -> None:
    extractor = MemoryExtractor(generator=lambda prompt: "[]")
    prompt = extractor.prompt("upload the dataset")
    assert "Allowed types: task, constraint, decision, preference, fact" in prompt
    assert "Do not set ids, states" in prompt
    assert "upload the dataset" in prompt


def test_agent_proposals_do_not_write_memory() -> None:
    class FakeExtractor:
        def propose(self, text: str) -> list[dict]:
            return [{"type": "task", "value": text, "confidence": 0.9}]

    agent = CavaAgent(extractor=FakeExtractor())
    proposals = agent.propose_records("upload the dataset")
    assert proposals[0]["value"] == "upload the dataset"
    assert agent.records("default") == []
    agent.close()


def test_agent_without_extractor_returns_empty() -> None:
    agent = CavaAgent()
    assert agent.propose_records("upload the dataset") == []
    agent.close()


def test_hostile_outputs_fail_closed():
    from atomzero.memory_extractor import parse_proposals

    assert parse_proposals(
        '[{"type": "fact", "value": "x", "confidence": 1' + "0" * 400
        + "}]") == [{"type": "fact", "value": "x", "confidence": 0.5}]
    assert parse_proposals("[" * 2000 + "]" * 2000) == []
    assert parse_proposals("[1" + "0" * 5000 + "]") == []


def test_fence_stripping_is_linear_and_correct():
    import time

    from atomzero.memory_extractor import _first_json_array

    assert _first_json_array("```json\n[{\"a\": 1}]\n```") == '[{"a": 1}]'
    assert _first_json_array("```\n[1, 2]\n```") == "[1, 2]"
    started = time.perf_counter()
    _first_json_array("x" + " " * 200000)
    assert time.perf_counter() - started < 2.0
