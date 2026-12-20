from __future__ import annotations

import pytest

from atomzero.conversation_memory import ConversationMemory


def make() -> ConversationMemory:
    return ConversationMemory(":memory:")


def test_constraint_is_compiled_into_context() -> None:
    memory = make()
    memory.add_turn("s", "user", "Asla ücretli GPU açma")
    context = memory.context("s")
    assert "ACTIVE CONSTRAINTS" in context
    assert "ücretli GPU" in context


def test_cancelled_task_leaves_open_tasks() -> None:
    memory = make()
    memory.add_turn("s", "user", "seed 23'ü çalıştır")
    assert len(memory.records("s", "task", "open")) == 1
    memory.add_turn("s", "user", "seed 23'ü iptal et")
    assert len(memory.records("s", "task", "open")) == 0
    assert len(memory.records("s", "task", "cancelled")) == 1
    assert "OPEN TASKS" not in memory.context("s")


def test_permission_supersedes_constraint() -> None:
    memory = make()
    memory.add_turn("s", "user", "3. seed bitmeden yayınlama")
    assert len(memory.records("s", "constraint", "active")) == 1
    memory.add_turn("s", "user", "artık yayınlayabilirsin")
    assert len(memory.records("s", "constraint", "active")) == 0
    assert len(memory.records("s", "decision", "active")) == 1


def test_user_and_agent_sources_are_separate() -> None:
    memory = make()
    memory.add_turn("s", "user", "Asla ücretli GPU açma")
    memory.add_turn("s", "assistant", "seed 23 çalışıyor", source="agent")
    facts = memory.records("s", "fact")
    assert facts and facts[0]["value"] == "seed 23 çalışıyor"
    assert facts[0]["source_event"]
    assert len(memory.records("s", "constraint", "active")) == 1


def test_duplicate_constraint_is_merged() -> None:
    memory = make()
    memory.add_turn("s", "user", "Asla ücretli GPU açma")
    memory.add_turn("s", "user", "Asla ücretli GPU açma")
    rows = memory.records("s", "constraint", "active")
    assert len(rows) == 1
    assert len(memory.export("s")["records"]) == 1


def test_search_finds_constraint() -> None:
    memory = make()
    memory.add_turn("s", "user", "Asla ücretli GPU açma")
    hits = memory.search("s", "GPU")
    assert hits and "GPU" in hits[0]["value"]


def test_invalid_transition_is_rejected() -> None:
    memory = make()
    memory.add_turn("s", "user", "seed 23'ü çalıştır")
    task = memory.records("s", "task", "open")[0]
    memory.transition(task["id"], "cancelled")
    with pytest.raises(ValueError):
        memory.transition(task["id"], "in_progress")


def test_context_respects_char_budget() -> None:
    memory = make()
    memory.add_turn("s", "user", "Asla " + ("çok uzun kural " * 40))
    context = memory.context("s", max_chars=200)
    assert len(context) <= 240
    assert context.endswith("[truncated]")


def test_search_excludes_unrelated_fact() -> None:
    memory = make()
    memory.add_turn("s", "user", "Asla ücretli GPU açma")
    memory.add_turn("s", "assistant", "seed 23 çalışıyor", source="agent")
    hits = memory.search("s", "GPU")
    assert hits
    assert all("GPU" in row["value"] for row in hits)


def test_hybrid_reranker_surfaces_a_typo_match() -> None:
    rows = [
        {"id": "deploy", "key": "deployment",
         "value": "run the deployment check", "tags": "[]",
         "valid_from": "2026-01-01T00:00:00"},
        {"id": "lunch", "key": "lunch",
         "value": "send the lunch report", "tags": "[]",
         "valid_from": "2026-01-02T00:00:00"},
    ]
    ranked = ConversationMemory._hybrid_rerank("deploymnt", rows, 2)
    assert ranked[0]["id"] == "deploy"


def test_hybrid_search_keeps_an_exact_match_first() -> None:
    memory = make()
    memory.add_turn("s", "user", "Never open a paid GPU")
    memory.add_turn("s", "user", "send the lunch report")
    hits = memory.search("s", "GPU", mode="hybrid")
    assert hits and "GPU" in hits[0]["value"]


def test_hybrid_context_surfaces_a_typo_fact() -> None:
    memory = make()
    memory.add_turn("s", "assistant",
                    "the deployment check is running", source="agent")
    for index in range(10):
        memory.add_turn("s", "assistant",
                        f"the report {index} is done", source="agent")
    memory.db.execute(
        "UPDATE records SET valid_from=? WHERE value LIKE ?",
        ("2020-01-01T00:00:00", "the deployment%"))
    memory.db.commit()
    lexical = memory.context("s", "deploymnt")
    assert "deployment" not in lexical
    hybrid = memory.context("s", "deploymnt", search_mode="hybrid")
    assert "deployment" in hybrid


def test_search_rejects_unknown_mode() -> None:
    memory = make()
    with pytest.raises(ValueError):
        memory.search("s", "GPU", mode="bogus")


class _FakeEncoder:
    """Two semantic axes: GPU/compute vs report, plus a laptop/computer axis."""

    def __call__(self, texts):
        rows = []
        for text in texts:
            lowered = text.lower()
            rows.append([
                1.0 if "gpu" in lowered or "compute" in lowered else 0.0,
                1.0 if "report" in lowered else 0.0,
                1.0 if ("laptop" in lowered or "computer" in lowered
                        or "notebook" in lowered) else 0.0,
                0.05,
            ])
        return rows


def test_neural_search_ranks_the_semantic_match_first() -> None:
    from atomzero.neural_embedder import NeuralReranker

    memory = ConversationMemory(
        ":memory:", neural_embedder=NeuralReranker(encoder=_FakeEncoder()))
    memory.add_record("s", "constraint", "paid gpu", "never open a paid GPU")
    memory.add_record("s", "fact", "lunch report", "send the lunch report")
    memory.add_record("s", "fact", "new laptop", "the laptop is ready")
    hits = memory.search("s", "notebook", mode="neural")
    assert hits and "laptop" in hits[0]["value"]


def test_neural_search_surfaces_gpu_record() -> None:
    from atomzero.neural_embedder import NeuralReranker

    memory = ConversationMemory(
        ":memory:", neural_embedder=NeuralReranker(encoder=_FakeEncoder()))
    memory.add_record("s", "constraint", "paid gpu", "never open a paid GPU")
    for index in range(8):
        memory.add_record("s", "fact", f"report {index}", f"report {index} is done")
    hits = memory.search("s", "compute budget", mode="neural")
    assert hits and "GPU" in hits[0]["value"]


def test_neural_mode_without_model_raises_clear_error(tmp_path) -> None:
    from atomzero.neural_embedder import NeuralEmbedderError, NeuralReranker

    memory = ConversationMemory(
        ":memory:",
        neural_embedder=NeuralReranker(model_path=tmp_path / "missing"))
    memory.add_turn("s", "user", "send the lunch report")
    with pytest.raises(NeuralEmbedderError):
        memory.search("s", "report", mode="neural")


def test_context_accepts_neural_mode() -> None:
    from atomzero.neural_embedder import NeuralReranker

    memory = ConversationMemory(
        ":memory:", neural_embedder=NeuralReranker(encoder=_FakeEncoder()))
    memory.add_record("s", "fact", "new laptop", "the laptop is ready")
    context = memory.context("s", "notebook", search_mode="neural")
    assert "RELEVANT" in context and "laptop" in context


def test_views_split_todo_done_cancelled() -> None:
    memory = make()
    memory.add_turn("s", "user", "seed 23'ü çalıştır")
    memory.add_turn("s", "user", "raporu gönder")
    memory.add_turn("s", "user", "eski deneyi kontrol et")
    memory.add_turn("s", "user", "Asla ücretli GPU açma")
    tasks = {row["key"]: row for row in memory.records("s", "task")}
    memory.transition(tasks["seed 23 ü çalıştır"]["id"], "done")
    memory.transition(tasks["eski deneyi kontrol et"]["id"], "cancelled")
    views = memory.views("s")
    assert len(views["todo"]) == 1
    assert len(views["done"]) == 1
    assert len(views["cancelled"]) == 1
    assert len(views["constraints"]) == 1


def test_cluster_summary_is_used_in_context() -> None:
    memory = make()
    record_id = memory.add_record(
        "s", "constraint", "yayın kuralı", "3. seed bitmeden yayınlama")
    memory.add_tag(record_id, "release", source="classifier")
    cluster_id = memory.propose_cluster(
        "s", "release-policy", [record_id],
        summary="Release only after all seeds finish.", source="classifier")
    assert cluster_id
    context = memory.context("s", "release")
    assert "TOPIC SUMMARIES" in context
    assert "Release only after all seeds finish." in context
    assert len(memory.views("s")["clusters"]) == 1


def test_consolidate_groups_tagged_records_without_deleting() -> None:
    memory = make()
    ids = [
        memory.add_record("s", "fact", f"nebius {i}", f"nebius fact {i}",
                          tags=["nebius"])
        for i in range(3)
    ]
    created = memory.consolidate("s", min_size=3)
    assert len(created) == 1
    assert len(memory.clusters("s")) == 1
    assert len(memory.records("s")) == len(ids)
    edges = memory.db.execute(
        "SELECT COUNT(*) FROM edges WHERE kind='part_of'").fetchone()[0]
    assert edges == 3


def test_classifier_proposes_tags_then_consolidates() -> None:
    memory = ConversationMemory(
        ":memory:", classifier=lambda text: (
            ["nebius"] if "nebius" in text.lower() else []))
    for i in range(3):
        memory.add_turn("s", "user", f"nebius kontrol et {i}")
    created = memory.consolidate("s", min_size=3)
    assert len(created) == 1
    clusters = memory.clusters("s")
    assert clusters and clusters[0]["name"] == "nebius"
    assert "nebius" in clusters[0]["summary"]


def test_constraint_is_not_duplicated_as_task_or_decision() -> None:
    memory = make()
    memory.add_turn("s", "user", "Never use paid GPUs.")
    assert len(memory.records("s", "constraint", "active")) == 1
    assert memory.records("s", "task") == []
    assert memory.records("s", "decision") == []
    memory.add_turn("s", "user", "Always run the tests before publishing.")
    assert len(memory.records("s", "constraint", "active")) == 2
    assert memory.records("s", "task") == []


def test_pronoun_rule_cancels_latest_constraint() -> None:
    memory = make()
    memory.add_turn("s", "user", "Always run the tests before publishing.")
    memory.add_turn("s", "user", "Never use paid GPUs.")
    memory.add_turn("s", "user", "Cancel that rule.")
    active = memory.records("s", "constraint", "active")
    assert len(active) == 1
    assert "tests" in active[0]["value"]
    assert "GPU" not in active[0]["value"]


def test_a_never_rule_does_not_cancel_a_task() -> None:
    memory = make()
    memory.add_turn("s", "user", "run the tests")
    memory.add_turn("s", "user", "Never stop the tests")
    assert len(memory.records("s", "task", "open")) == 1
    active = memory.records("s", "constraint", "active")
    assert [row["value"] for row in active] == ["Never stop the tests"]


def test_a_cancel_with_nothing_to_cancel_is_not_a_constraint() -> None:
    memory = make()
    memory.add_turn("s", "user", "art\u0131k gerek yok")
    assert memory.records("s") == []
    memory.add_turn("s", "user", "gerekli raporu g\u00f6nder")
    memory.add_turn("s", "user", "art\u0131k gerek yok")
    assert len(memory.records("s", "task", "cancelled")) == 1
    assert memory.records("s", "constraint") == []


def test_a_dont_rule_does_not_cancel_a_task() -> None:
    memory = make()
    memory.add_turn("s", "user", "run the tests")
    memory.add_turn("s", "user", "Don't stop the tests")
    assert len(memory.records("s", "task", "open")) == 1
    active = memory.records("s", "constraint", "active")
    assert [row["value"] for row in active] == ["Don't stop the tests"]


def test_an_unmatched_cancel_still_classifies_the_rest_of_the_turn() -> None:
    memory = make()
    memory.add_turn("s", "user", "Stop the old server and run the tests")
    tasks = memory.records("s", "task")
    assert [row["state"] for row in tasks] == ["open"]
    assert memory.records("s", "constraint") == []


def test_merge_adds_new_tags_to_the_record_and_the_index() -> None:
    memory = make()
    record_id = memory.add_record(
        "s", "fact", "k", "v", tags=["alpha"])
    memory.add_record("s", "fact", "k", "v", tags=["beta"])
    memory.add_record("s", "fact", "other", "beta other")
    row = memory.db.execute(
        "SELECT tags FROM records WHERE id=?", (record_id,)).fetchone()
    assert "beta" in row["tags"]
    hits = memory.search("s", "beta")
    assert record_id in [hit["id"] for hit in hits]


def test_consolidate_does_not_repeat_a_truncated_cluster_name() -> None:
    memory = make()
    tag = "x" * 130
    for index in range(3):
        memory.add_record("s", "fact", f"k{index}", f"v{index}",
                          tags=[tag])
    assert len(memory.consolidate("s", min_size=3)) == 1
    assert memory.consolidate("s", min_size=3) == []
    assert len(memory.clusters("s")) == 1
    assert len(memory.clusters("s")[0]["name"]) == 120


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


def _memory():
    memory = ConversationMemory(":memory:")
    memory.add_record("s", "fact", "warranty",
                      "The warranty period is 24 months.")
    memory.add_record("s", "fact", "shipping",
                      "Delivery takes five local days.")
    return memory


def test_lexical_search_with_no_matching_term_returns_empty():
    memory = _memory()
    try:
        assert memory.search("s", "banana") == []
        assert memory.search("s", "nonexistenttoken") == []
    finally:
        memory.close()


def test_context_does_not_surface_unrelated_record_for_no_match_query():
    memory = _memory()
    try:
        context = memory.context("s", "banana")
        assert "warranty" not in context.lower()
        assert "delivery" not in context.lower()
        assert "RELEVANT" not in context
    finally:
        memory.close()


def test_control_matching_lexical_search_still_returns_only_match():
    memory = _memory()
    try:
        hits = memory.search("s", "warranty")
        assert [hit["value"] for hit in hits] == [
            "The warranty period is 24 months."]
        assert memory.search("s", "") == []
    finally:
        memory.close()


def test_control_fts_operational_error_still_uses_recent_fallback():
    memory = _memory()
    try:
        memory.db.execute("DROP TABLE records_fts")
        memory.db.commit()
        hits = memory.search("s", "warranty")
        assert len(hits) == 2
        assert {hit["key"] for hit in hits} == {"warranty", "shipping"}
    finally:
        memory.close()


def test_control_hybrid_search_and_explicit_filters_still_work():
    memory = _memory()
    try:
        hits = memory.search("s", "warranty", mode="hybrid")
        assert hits and "warranty" in hits[0]["value"]
        assert memory.records("s", "fact", "active")
    finally:
        memory.close()
