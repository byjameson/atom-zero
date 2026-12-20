"""Regression tests for real issues found by the v8-v11 maintenance gates.

These fixes were human-reviewed from the gate traces; they are not an agent
capability claim.
"""
import copy
import json
import sys
from datetime import date, datetime, timedelta
from pathlib import Path

import pytest

REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO / "src"))

import atomzero.conversation_memory as cm
from atomzero.adapter_candidates import promote_candidate
from atomzero.briefing import (
    build_briefing, due_soon_view, overdue_view, task_list_view,
    task_search_view)
from atomzero.citation_gate import CitationGate
from atomzero.chat_human import ChatHuman
from atomzero.claims import link_evidence
from atomzero.doc_memory import DocMemory, rerank_hits, grounded_answer
from atomzero.experts import ExpertManifest
from atomzero.feedback import FeedbackStore
from atomzero.jobs import JobReceipt, JobSpec
from atomzero.knowledge_gaps import KnowledgeGapStore
from atomzero.priority import score_task
from atomzero.research_queue import ResearchQueue
from atomzero.skills import ChainRecipeRegistry, SkillRegistry
from atomzero.tool_registry import ToolRegistry
from atomzero.weekly_reports import WeeklyReportArchive
from atomzero.conversation_memory import ConversationMemory
from atomzero.doc_memory import DocMemory
from atomzero.scoreboard import (
    _validate,
    record_run,
    summarize_runs,
    verify_runs,
)


def _valid_runs():
    runs = []
    record_run(runs, commit="aaaaaaa", tests_passed=1,
               now="2026-01-01T00:00:00Z")
    record_run(runs, commit="bbbbbbb", tests_passed=2,
               now="2026-01-02T00:00:00Z")
    return runs


def test_scoreboard_verify_counts_only_valid_entries():
    runs = _valid_runs()
    runs.insert(1, {"bad": 1})
    report = verify_runs(runs)
    assert report["ok"] is False
    assert report["entries"] == 2
    assert report["errors"]


def test_scoreboard_validate_keeps_later_valid_entries():
    runs = _valid_runs()
    runs.insert(0, {"bad": 1})
    errors, valid = _validate(runs)
    assert errors
    assert [entry["commit"] for entry in valid] == ["aaaaaaa", "bbbbbbb"]


def test_scoreboard_all_valid_and_guard():
    assert verify_runs(_valid_runs()) == {
        "ok": True, "entries": 2, "errors": []}
    with pytest.raises(ValueError):
        summarize_runs([{"bad": 1}])


def test_records_same_second_newest_first(monkeypatch):
    monkeypatch.setattr(cm, "_now", lambda: "2026-01-01T00:00:00")
    memory = ConversationMemory(":memory:")
    try:
        memory.add_record("s", "fact", "a", "first")
        memory.add_record("s", "fact", "b", "second")
        assert [row["value"] for row in memory.records("s")] == [
            "second", "first"]
    finally:
        memory.close()


def test_search_fallback_same_second(monkeypatch):
    monkeypatch.setattr(cm, "_now", lambda: "2026-01-01T00:00:00")
    memory = ConversationMemory(":memory:")
    try:
        memory.add_record("s", "fact", "a", "alpha")
        memory.add_record("s", "fact", "b", "beta")
        memory.db.execute("DROP TABLE records_fts")
        memory.db.commit()
        assert [row["value"] for row in memory.search("s", "zzz")] == [
            "beta", "alpha"]
    finally:
        memory.close()


def test_search_normal_still_works():
    memory = ConversationMemory(":memory:")
    try:
        memory.add_record("s", "fact", "a", "alpha gamma")
        assert [row["value"] for row in memory.search("s", "alpha")] == [
            "alpha gamma"]
    finally:
        memory.close()


def test_clusters_same_second_newest_first(monkeypatch):
    monkeypatch.setattr(cm, "_now", lambda: "2026-01-01T00:00:00")
    memory = ConversationMemory(":memory:")
    try:
        first = memory.add_record("s", "fact", "a", "alpha")
        second = memory.add_record("s", "fact", "b", "beta")
        memory.propose_cluster("s", "one", [first], summary="s1")
        memory.propose_cluster("s", "two", [second], summary="s2")
        assert [row["name"] for row in memory.clusters("s")] == [
            "two", "one"]
    finally:
        memory.close()


def test_active_by_key_picks_newest_same_second():
    memory = ConversationMemory(":memory:")
    try:
        for rid, value in [("m_1", "first"), ("m_2", "second")]:
            memory.db.execute(
                "INSERT INTO records(id, session_id, type, key, value,"
                " state, confidence, valid_from, evidence, tags)"
                " VALUES (?,?,?,?,?,?,?,?,?,?)",
                (rid, "s", "fact", "dup", value, "active", 0.5,
                 "2026-01-01T00:00:00", "[]", "[]"))
        memory.db.commit()
        assert memory._active_by_key("s", "fact", "dup")["value"] == "second"
        assert memory.add_record("s", "fact", "dup", "third") == "m_2"
    finally:
        memory.close()


def test_context_respects_max_chars():
    memory = ConversationMemory(":memory:")
    try:
        memory.add_record(
            "s", "task", "t",
            "bu cok uzun bir gorev metni ki baglam sinirini asmali "
            "ve kesilmesi gerekmeli", state="open")
        assert len(memory.context("s", max_chars=10)) <= 10
        assert len(memory.context("s", max_chars=5)) <= 5
        short = memory.context("s", max_chars=4000)
        assert "bu cok uzun" in short
        assert "[truncated]" not in short
        assert memory.context("nobody") == ""
    finally:
        memory.close()


def _legacy_doc():
    docs = DocMemory(":memory:")
    docs.add_text("a.txt", "alpha beta", title="A")
    docs.con.execute("DELETE FROM doc_meta")
    docs.con.commit()
    return docs


def test_legacy_doc_is_kind_document():
    docs = _legacy_doc()
    try:
        hits = docs.search("alpha", kind="document")
        assert [hit["source"] for hit in hits] == ["a.txt"]
        assert docs.search("alpha", kind="teacher") == []
    finally:
        docs.close()


def test_task_list_overdue_includes_missing_status_without_mutation():
    session = {"tasks": [
        {"id": 1, "text": "missing status overdue", "due": "2026-12-01",
         "tags": ["home"]},
        {"id": 2, "text": "done overdue", "status": "done",
         "due": "2026-12-01"},
        {"id": 3, "text": "open future", "status": "open",
         "due": "2026-12-20"},
        {"id": 4, "text": "open overdue", "status": "open",
         "due": "2026-12-10"},
    ]}
    before = copy.deepcopy(session)
    view = task_list_view(
        session, status="all", due="overdue", now="2026-12-15")
    assert view["count"] == 2
    assert [task["id"] for task in view["tasks"]] == [1, 4]
    assert session == before


def test_due_soon_includes_missing_status_without_mutation():
    session = {"tasks": [
        {"id": 1, "text": "missing status soon", "due": "2026-12-17"},
        {"id": 2, "text": "done soon", "status": "done",
         "due": "2026-12-17"},
        {"id": 3, "text": "open soon", "status": "open",
         "due": "2026-12-18"},
        {"id": 4, "text": "open later", "status": "open",
         "due": "2026-12-30"},
    ]}
    before = copy.deepcopy(session)
    view = due_soon_view(session, days=7, now="2026-12-15")
    assert view["due_soon_count"] == 2
    assert [task["id"] for task in view["due_soon_tasks"]] == [1, 3]
    assert view["open_task_count"] == 3
    assert session == before


def test_build_briefing_datetime_now_uses_string_stamp():
    brief = build_briefing(
        {"tasks": [{"id": 1, "text": "open", "status": "open"}]},
        None, None, now=datetime(2026, 11, 22, 9, 0))
    assert brief["generated"] == "2026-11-22 09:00"
    assert brief["text"].splitlines()[0] == "Daily brief - 2026-11-22 09:00"


def test_promote_candidate_datetime_now_is_json_string(tmp_path):
    adapter = tmp_path / "adapter"
    adapter.mkdir()
    (adapter / "adapter.pt").write_bytes(b"weights")
    candidate = {"metadata": {"candidate_id": "cand-reg",
                              "family_separation": True}}
    gate = {"status": "pass", "ok": True, "promotable": True,
            "reasons": ["content_loss_improved", "content_ppl_not_worse",
                        "exact_match_ok", "key_copy_ok"]}
    active = tmp_path / "active.json"
    record = promote_candidate(
        candidate, gate, adapter, active,
        now=datetime(2026, 12, 15, 10, 0))
    assert record["promoted_at"] == "2026-12-15T10:00:00Z"
    saved = json.loads(active.read_text(encoding="utf-8"))
    assert saved["promoted_at"] == "2026-12-15T10:00:00Z"


def test_weekly_report_record_copies_task_counts(tmp_path):
    report = tmp_path / "weekly.md"
    report.write_text("# Weekly\n", encoding="utf-8")
    archive = WeeklyReportArchive(tmp_path / "reports.json")
    review = {"generated": "2026-11-22 09:00",
              "task_counts": {"open": 1}}
    entry = archive.record(
        report, review, exported_at="2026-11-22T10:00:00")
    review["task_counts"]["open"] = 99
    assert entry["task_counts"]["open"] == 1
    assert archive.reports[0]["task_counts"]["open"] == 1
    other = tmp_path / "other.md"
    other.write_text("# Other\n", encoding="utf-8")
    bad = archive.record(
        other, {"task_counts": "not-a-mapping"},
        exported_at="2026-11-22T11:00:00")
    assert bad["task_counts"] == {}


def test_weekly_report_list_copies_nested_task_counts(tmp_path):
    report = tmp_path / "weekly.md"
    report.write_text("# Weekly\n", encoding="utf-8")
    archive = WeeklyReportArchive(tmp_path / "reports.json")
    archive.record(
        report,
        {"generated": "2026-11-22 09:00",
         "task_counts": {"open": 1}},
        exported_at="2026-11-22T10:00:00")
    items = archive.list()
    items[0]["task_counts"]["open"] = 99
    assert archive.reports[0]["task_counts"]["open"] == 1


def test_rerank_hits_early_return_copies_hits():
    hits = [
        {"chunk": "alpha beta", "source": "a", "title": "A", "score": 1.0},
        {"chunk": "gamma delta", "source": "b", "title": "B", "score": 2.0},
    ]
    result = rerank_hits("the of", hits, k=1)
    assert result == hits[:1]
    result[0]["title"] = "MUTATED"
    assert hits[0]["title"] == "A"


def test_link_evidence_copies_nested_claim_lists():
    claim = {"text": "alpha beta", "terms": ["alpha"], "numbers": ["1"]}
    result = link_evidence([claim], [], min_coverage=0.45)
    result[0]["terms"].append("mutated")
    result[0]["numbers"].append("2")
    assert claim["terms"] == ["alpha"]
    assert claim["numbers"] == ["1"]


def test_citation_filter_copies_nested_hit_values():
    gate = CitationGate(
        threshold=0.5,
        calibration={"x_thresholds": [0.0, 1.0],
                     "y_thresholds": [0.0, 1.0]})
    hit = {"source": "a.md", "title": "A", "chunk": "alpha",
           "rerank_score": 0.9, "meta": {"k": 1}, "tags": ["a"]}
    accepted, _metadata = gate.filter([hit])
    accepted[0]["meta"]["k"] = 99
    accepted[0]["tags"].append("mutated")
    assert hit["meta"] == {"k": 1}
    assert hit["tags"] == ["a"]


def test_weekly_report_compare_copies_nested_task_counts(tmp_path):
    archive = WeeklyReportArchive(tmp_path / "reports.json")
    reports = []
    for name, open_count in (("one.md", 1), ("two.md", 2)):
        path = tmp_path / name
        path.write_text(f"# {name}\n", encoding="utf-8")
        reports.append(archive.record(
            path,
            {"generated": "2026-11-22 09:00",
             "task_counts": {"open": open_count}},
            exported_at="2026-11-22T10:00:00")["id"])
    comparison = archive.compare(*reports)
    comparison["left"]["task_counts"]["open"] = 99
    comparison["right"]["task_counts"]["open"] = 99
    stored = {item["id"]: item["task_counts"]["open"]
              for item in archive.reports}
    assert stored[reports[0]] == 1
    assert stored[reports[1]] == 2


def test_weekly_report_verify_copies_nested_task_counts(tmp_path):
    path = tmp_path / "weekly.md"
    path.write_text("# Weekly\n", encoding="utf-8")
    archive = WeeklyReportArchive(tmp_path / "reports.json")
    report_id = archive.record(
        path,
        {"generated": "2026-11-22 09:00",
         "task_counts": {"open": 1}},
        exported_at="2026-11-22T10:00:00")["id"]
    result = archive.verify()
    entry = next(item for item in result["entries"]
                 if item["id"] == report_id)
    entry["task_counts"]["open"] = 99
    stored = next(item for item in archive.reports
                  if item["id"] == report_id)
    assert stored["task_counts"]["open"] == 1


def test_weekly_report_repair_copies_nested_task_counts(tmp_path):
    path = tmp_path / "weekly.md"
    path.write_text("# Weekly\n", encoding="utf-8")
    archive = WeeklyReportArchive(tmp_path / "reports.json")
    report_id = archive.record(
        path,
        {"generated": "2026-11-22 09:00",
         "task_counts": {"open": 1}},
        exported_at="2026-11-22T10:00:00")["id"]
    result = archive.repair()
    entry = next(item for item in result["entries"]
                 if item["id"] == report_id)
    entry["task_counts"]["open"] = 99
    stored = next(item for item in archive.reports
                  if item["id"] == report_id)
    assert stored["task_counts"]["open"] == 1


def test_jobspec_from_dict_copies_nested_payload_fields():
    payload = {
        "job_id": "job-reg",
        "command": ["python", "train.py"],
        "image": "img",
        "inputs": {"a.txt": "a" * 64},
        "outputs": ["out.txt"],
        "env": {"MODE": "test"},
        "timeout_s": 60,
        "redundancy": 2,
    }
    spec = JobSpec.from_dict(payload)
    payload["command"].append("--extra")
    payload["inputs"]["b.txt"] = "b" * 64
    payload["outputs"].append("other.txt")
    payload["env"]["MODE"] = "changed"
    assert spec.command == ["python", "train.py"]
    assert spec.inputs == {"a.txt": "a" * 64}
    assert spec.outputs == ["out.txt"]
    assert spec.env == {"MODE": "test"}

def test_grounded_answer_empty_hits_is_refused():
    result = grounded_answer("alpha", [])
    assert result["refused"] is True
    assert result["reason"] == "no_hits"
    assert result["sources"] == []
    assert result["evidence"] == []
    assert result["gate"] == {}
    assert result["text"].strip()
    assert result["confidence"]["label"] == "none"


def test_score_task_treats_naive_now_as_utc():
    record = {"id": "t1", "tags": ["due:2026-01-01"],
              "valid_from": "2025-12-01T00:00:00"}
    result = score_task(record, now=datetime(2025, 12, 20, 9, 0, 0))
    assert result["score"] > 2.0
    assert "due" in result["reasons"] or result["reasons"]

def test_expert_manifest_from_dict_copies_nested_fields():
    payload = {
        "name": "expert-reg", "version": "1.0.0", "base": "base-model",
        "base_sha256": "a" * 64, "adapter_sha256": "b" * 64,
        "license": "mit", "data_statement": "public data",
        "evals": {"accuracy": 0.9, "items": [1, 2]},
        "hardware": {"gpu": "t4"},
        "created_at": "2026-01-01T00:00:00Z",
    }
    manifest = ExpertManifest.from_dict(payload)
    payload["evals"]["accuracy"] = 0.1
    payload["evals"]["items"].append(99)
    payload["hardware"]["gpu"] = "changed"
    assert manifest.evals == {"accuracy": 0.9, "items": [1, 2]}
    assert manifest.hardware == {"gpu": "t4"}
    assert manifest.name == "expert-reg"
    assert manifest.base_sha256 == "a" * 64

def test_tool_registry_list_and_get_return_independent_copies(tmp_path):
    folder = tmp_path / "tools"
    folder.mkdir()
    entry = {
        "name": "demo", "code": "def run():\n    return 1\n",
        "triggers": ["alpha"], "tests": {"unit": "ok"},
        "provenance": {"author": "tester"},
    }
    (folder / "demo.json").write_text(json.dumps(entry), encoding="utf-8")
    registry = ToolRegistry.from_dir(folder)
    listed = registry.list()[0]
    listed["triggers"].append("mutated")
    listed["tests"]["unit"] = "changed"
    assert registry.tools[0]["triggers"] == ["alpha"]
    assert registry.tools[0]["tests"] == {"unit": "ok"}
    item = registry.get("demo")
    assert item is not registry.tools[0]
    item["triggers"].append("mutated")
    assert registry.tools[0]["triggers"] == ["alpha"]
    assert "path" not in listed

def test_weekly_report_record_and_get_copy_task_counts(tmp_path):
    report = tmp_path / "weekly.md"
    report.write_text("# Weekly\n", encoding="utf-8")
    archive = WeeklyReportArchive(tmp_path / "reports.json")
    created = archive.record(
        report,
        {"generated": "2026-12-01 09:00",
         "task_counts": {"open": 1, "done": 2}},
        exported_at="2026-12-01T10:00:00")
    created["task_counts"]["open"] = 99
    stored = next(item for item in archive.reports
                  if item["id"] == created["id"])
    assert stored["task_counts"] == {"open": 1, "done": 2}
    entry = archive.get(created["id"])
    entry["task_counts"]["open"] = 123
    stored = next(item for item in archive.reports
                  if item["id"] == created["id"])
    assert stored["task_counts"] == {"open": 1, "done": 2}

def test_chain_recipe_registry_copies_steps_and_recipe(tmp_path):
    chains = tmp_path / "chains"
    chains.mkdir()
    (chains / "flow.json").write_text(json.dumps({
        "name": "flow", "description": "demo chain",
        "steps": ["alpha", {"name": "beta", "query": "q"}],
        "carry_context": True,
    }), encoding="utf-8")
    registry = ChainRecipeRegistry.from_skills_dir(tmp_path)
    entry = registry.list()[0]
    entry["steps"][0]["name"] = "mutated"
    entry["steps"].append({"name": "extra", "query": ""})
    assert registry.recipes[0]["steps"] == [
        {"name": "alpha", "query": ""}, {"name": "beta", "query": "q"}]
    item = registry.get("flow")
    assert item is not registry.recipes[0]
    item["carry_context"] = False
    item["steps"].append({"name": "extra", "query": ""})
    assert registry.recipes[0]["carry_context"] is True
    assert registry.recipes[0]["steps"] == [
        {"name": "alpha", "query": ""}, {"name": "beta", "query": "q"}]

def test_chat_human_task_updates_copy_returned_dict(tmp_path):
    chat = ChatHuman(memory_path=tmp_path / "mem.json")
    tid = chat.add_task("demo")
    priority = chat.set_task_priority(tid, "high")
    priority["priority"] = "LOW"
    tags = chat.set_task_tags(tid, ["a"])
    tags["tags"].append("leak")
    due = chat.reschedule_task(tid, "2026-06-01")
    due["due"] = "1999-01-01"
    stored = chat.data["tasks"][0]
    assert stored["priority"] == "high"
    assert stored["tags"] == ["a"]
    assert stored["due"] == "2026-06-01"

def test_skill_registry_list_copies_nested_triggers(tmp_path):
    folder = tmp_path / "skills"
    folder.mkdir()
    (folder / "demo.json").write_text(json.dumps({
        "name": "demo", "description": "demo skill",
        "triggers": ["alpha", "re:be.*"], "prompt": "answer",
    }), encoding="utf-8")
    registry = SkillRegistry.from_dir(folder)
    entry = registry.list()[0]
    entry["triggers"].append("leak")
    assert registry.skills[0]["triggers"] == ["alpha", "re:be.*"]
    assert registry.list()[0]["triggers"] == ["alpha", "re:be.*"]
    assert "_compiled" not in entry

def test_weekly_report_keep_preview_copies_task_counts(tmp_path):
    archive = WeeklyReportArchive(tmp_path / "reports.json")
    ids = []
    for index in range(2):
        report = tmp_path / f"weekly{index}.md"
        report.write_text("# Weekly\n", encoding="utf-8")
        created = archive.record(
            report,
            {"generated": f"2026-12-0{index + 1} 09:00",
             "task_counts": {"open": index + 1}},
            exported_at=f"2026-12-0{index + 1}T10:00:00")
        ids.append(created["id"])
    preview = archive.keep_preview(1)
    assert len(preview) == 1
    preview[0]["task_counts"]["open"] = 99
    stored = next(item for item in archive.reports
                  if item["id"] == preview[0]["id"])
    assert stored["task_counts"]["open"] == 1
    assert len(archive.reports) == 2

def test_task_list_view_copies_session_tasks():
    session = {"tasks": [
        {"id": 1, "status": "open", "value": "alpha",
         "priority": "normal", "due": "", "tags": ["work"]},
    ]}
    view = task_list_view(session, status="open")
    view["tasks"][0]["priority"] = "HIGH"
    view["tasks"][0]["tags"].append("leak")
    assert session["tasks"][0]["priority"] == "normal"
    assert session["tasks"][0]["tags"] == ["work"]

def test_briefing_views_copy_session_tasks():
    soon = (date.today() + timedelta(days=2)).isoformat()
    session = {"tasks": [
        {"id": 1, "status": "open", "value": "alpha", "text": "alpha",
         "priority": "high", "due": "2020-01-01", "tags": ["work"]},
        {"id": 2, "status": "open", "value": "beta", "text": "beta",
         "priority": "normal", "due": soon, "tags": []},
    ]}
    overdue = overdue_view(session)
    soon_view = due_soon_view(session)
    search = task_search_view(session, "alpha")
    overdue["open_tasks"][0]["tags"].append("leak")
    overdue["overdue_tasks"][0]["priority"] = "MUT"
    soon_view["due_soon_tasks"][0]["priority"] = "MUT"
    search["tasks"][0]["priority"] = "MUT"
    assert session["tasks"][0]["tags"] == ["work"]
    assert all(task["priority"] != "MUT" for task in session["tasks"])
    assert search["count"] == 1

def test_skill_registry_match_copies_matched_skill(tmp_path):
    folder = tmp_path / "skills"
    folder.mkdir()
    (folder / "demo.json").write_text(json.dumps({
        "name": "demo", "description": "d", "triggers": ["alpha"],
        "prompt": "p",
    }), encoding="utf-8")
    registry = SkillRegistry.from_dir(folder)
    match = registry.match("alpha")
    match["prompt"] = "MUT"
    match["triggers"].append("leak")
    assert registry.skills[0]["prompt"] == "p"
    assert registry.skills[0]["triggers"] == ["alpha"]

def test_registry_constructors_copy_input_lists(tmp_path):
    skill_folder = tmp_path / "skills"
    skill_folder.mkdir()
    (skill_folder / "demo.json").write_text(json.dumps({
        "name": "demo", "triggers": ["alpha"], "prompt": "p",
    }), encoding="utf-8")
    source = list(SkillRegistry.from_dir(skill_folder).skills)
    clone = SkillRegistry(source)
    source.append(dict(source[0]))
    source[0]["prompt"] = "MUT"
    assert len(clone.skills) == 1
    assert clone.skills[0]["prompt"] == "p"

    recipe = {"name": "flow", "description": "d",
              "steps": [{"name": "alpha", "query": ""}],
              "carry_context": True, "path": "x"}
    source = [recipe]
    clone = ChainRecipeRegistry(source)
    source.append({"name": "extra"})
    source[0]["carry_context"] = False
    assert len(clone.recipes) == 1
    assert clone.recipes[0]["carry_context"] is True

    tool_folder = tmp_path / "tools"
    tool_folder.mkdir()
    (tool_folder / "demo.json").write_text(json.dumps({
        "name": "demo", "code": "def run():\n    return 1\n",
        "triggers": [], "tests": {},
    }), encoding="utf-8")
    source = list(ToolRegistry.from_dir(tool_folder).tools)
    clone = ToolRegistry(source)
    source[0]["triggers"].append("leak")
    assert clone.tools[0]["triggers"] == []

def test_job_receipt_from_dict_copies_nested_outputs():
    payload = {
        "job_id": "job-reg", "spec_digest": "a" * 64, "provider": "local",
        "status": "ok", "returncode": 0,
        "outputs": {"out.txt": "b" * 64},
        "started_at": "2026-12-15T10:00:00",
        "finished_at": "2026-12-15T10:01:00", "signature": "",
    }
    receipt = JobReceipt.from_dict(payload)
    payload["outputs"]["out.txt"] = "c" * 64
    payload["outputs"]["extra.txt"] = "d" * 64
    assert receipt.outputs == {"out.txt": "b" * 64}

def test_weekly_report_record_rolls_back_on_save_failure(tmp_path, monkeypatch):
    report = tmp_path / "weekly.md"
    report.write_text("# Weekly\n", encoding="utf-8")
    archive = WeeklyReportArchive(tmp_path / "reports.json")
    before = copy.deepcopy(archive.reports)

    def boom():
        raise OSError("disk full")

    monkeypatch.setattr(archive, "_save", boom)
    try:
        archive.record(report, {"generated": "2026-12-01 09:00",
                                "task_counts": {"open": 1}})
    except OSError:
        pass
    else:
        raise AssertionError("save failure must propagate")
    assert archive.reports == before

def test_feedback_add_rolls_back_on_save_failure(tmp_path, monkeypatch):
    store = FeedbackStore(tmp_path / "feedback.json")
    before = copy.deepcopy(store.items)

    def boom():
        raise OSError("disk full")

    monkeypatch.setattr(store, "_save", boom)
    try:
        store.add("user text", "assistant text")
    except OSError:
        pass
    else:
        raise AssertionError("save failure must propagate")
    assert store.items == before

def test_research_queue_add_rolls_back_on_save_failure(tmp_path, monkeypatch):
    queue = ResearchQueue(tmp_path / "queue.json")
    before = copy.deepcopy(queue.items)

    def boom():
        raise OSError("disk full")

    monkeypatch.setattr(queue, "_save", boom)
    try:
        queue.add("topic one")
    except OSError:
        pass
    else:
        raise AssertionError("save failure must propagate")
    assert queue.items == before

def test_weekly_report_delete_rolls_back_on_save_failure(tmp_path, monkeypatch):
    report = tmp_path / "weekly.md"
    report.write_text("# Weekly\n", encoding="utf-8")
    archive = WeeklyReportArchive(tmp_path / "reports.json")
    entry = archive.record(report, {"generated": "2026-12-01 09:00"})
    before = copy.deepcopy(archive.reports)

    def boom():
        raise OSError("disk full")

    monkeypatch.setattr(archive, "_save", boom)
    try:
        archive.delete(entry["id"])
    except OSError:
        pass
    else:
        raise AssertionError("save failure must propagate")
    assert archive.reports == before

def test_weekly_report_keep_rolls_back_on_save_failure(tmp_path, monkeypatch):
    archive = WeeklyReportArchive(tmp_path / "reports.json")
    for index in range(2):
        report = tmp_path / f"weekly{index}.md"
        report.write_text("# Weekly\n", encoding="utf-8")
        archive.record(
            report, {"generated": f"2026-12-0{index + 1} 09:00"},
            exported_at=f"2026-12-0{index + 1}T10:00:00")
    before = copy.deepcopy(archive.reports)

    def boom():
        raise OSError("disk full")

    monkeypatch.setattr(archive, "_save", boom)
    try:
        archive.keep(1)
    except OSError:
        pass
    else:
        raise AssertionError("save failure must propagate")
    assert archive.reports == before

def _raise_disk_full():
    raise OSError("disk full")


def test_feedback_reject_rolls_back_on_save_failure(tmp_path, monkeypatch):
    store = FeedbackStore(tmp_path / "feedback.json")
    item = store.add("user text", "assistant text")
    before = copy.deepcopy(store.items)
    monkeypatch.setattr(store, "_save", _raise_disk_full)
    try:
        store.reject(item["id"])
    except OSError:
        pass
    else:
        raise AssertionError("save failure must propagate")
    assert store.items == before



def test_research_queue_approve_rolls_back_on_save_failure(tmp_path, monkeypatch):
    queue = ResearchQueue(tmp_path / "queue.json")
    item = queue.add("topic one")
    before = copy.deepcopy(queue.items)
    monkeypatch.setattr(queue, "_save", _raise_disk_full)
    try:
        queue.approve(item["id"])
    except OSError:
        pass
    else:
        raise AssertionError("save failure must propagate")
    assert queue.items == before


def test_feedback_approve_rolls_back_on_save_failure(tmp_path, monkeypatch):
    store = FeedbackStore(tmp_path / "feedback.json")
    item = store.add("user text", "assistant text")
    before = copy.deepcopy(store.items)
    monkeypatch.setattr(store, "_save", _raise_disk_full)
    try:
        store.approve(item["id"])
    except OSError:
        pass
    else:
        raise AssertionError("save failure must propagate")
    assert store.items == before

def test_research_queue_reject_rolls_back_on_save_failure(tmp_path, monkeypatch):
    queue = ResearchQueue(tmp_path / "queue.json")
    item = queue.add("topic one")
    before = copy.deepcopy(queue.items)
    monkeypatch.setattr(queue, "_save", _raise_disk_full)
    try:
        queue.reject(item["id"])
    except OSError:
        pass
    else:
        raise AssertionError("save failure must propagate")
    assert queue.items == before


def test_knowledge_gap_mark_proposed_rolls_back_on_save_failure(
        tmp_path, monkeypatch):
    gaps = KnowledgeGapStore(tmp_path / "gaps.json")
    gap = gaps.add("what is x")
    before = copy.deepcopy(gaps.items)
    monkeypatch.setattr(gaps, "_save", _raise_disk_full)
    try:
        gaps.mark_proposed(gap["id"], "r1")
    except OSError:
        pass
    else:
        raise AssertionError("save failure must propagate")
    assert gaps.items == before


def test_knowledge_gap_add_rolls_back_both_save_paths(tmp_path, monkeypatch):
    gaps = KnowledgeGapStore(tmp_path / "gaps.json")
    before = copy.deepcopy(gaps.items)
    monkeypatch.setattr(gaps, "_save", _raise_disk_full)
    try:
        gaps.add("what is x")
    except OSError:
        pass
    else:
        raise AssertionError("save failure must propagate")
    assert gaps.items == before
    monkeypatch.undo()
    gaps.add("what is x")
    before = copy.deepcopy(gaps.items)
    monkeypatch.setattr(gaps, "_save", _raise_disk_full)
    try:
        gaps.add("  what is x  ")
    except OSError:
        pass
    else:
        raise AssertionError("duplicate save failure must propagate")
    assert gaps.items == before


def test_knowledge_gap_resolve_rolls_back_on_save_failure(
        tmp_path, monkeypatch):
    gaps = KnowledgeGapStore(tmp_path / "gaps.json")
    gap = gaps.add("what is x")
    before = copy.deepcopy(gaps.items)
    monkeypatch.setattr(gaps, "_save", _raise_disk_full)
    try:
        gaps.mark_known(gap["id"], "doc")
    except OSError:
        pass
    else:
        raise AssertionError("save failure must propagate")
    assert gaps.items == before


def test_knowledge_gap_dismiss_rolls_back_on_save_failure(
        tmp_path, monkeypatch):
    gaps = KnowledgeGapStore(tmp_path / "gaps.json")
    gap = gaps.add("what is x")
    before = copy.deepcopy(gaps.items)
    monkeypatch.setattr(gaps, "_save", _raise_disk_full)
    try:
        gaps.dismiss(gap["id"])
    except OSError:
        pass
    else:
        raise AssertionError("save failure must propagate")
    assert gaps.items == before


def test_research_queue_recover_stale_rolls_back_on_save_failure(
        tmp_path, monkeypatch):
    path = tmp_path / "queue.json"
    queue = ResearchQueue(path)
    item = queue.add("Ankara")
    queue.approve(item["id"])
    data = json.loads(path.read_text(encoding="utf-8"))
    data[0]["status"] = "running"
    data[0]["started_at"] = "2000-01-01T00:00:00"
    path.write_text(json.dumps(data), encoding="utf-8")
    queue._reload()
    before = copy.deepcopy(queue.items)
    monkeypatch.setattr(queue, "_save", _raise_disk_full)
    try:
        queue.recover_stale_running(60)
    except OSError:
        pass
    else:
        raise AssertionError("save failure must propagate")
    assert queue.items == before


def test_weekly_prune_rolls_back_on_save_failure(tmp_path, monkeypatch):
    archive = WeeklyReportArchive(tmp_path / "reports.json")
    report = tmp_path / "weekly.md"
    report.write_text("# Weekly\n", encoding="utf-8")
    archive.record(report, {"generated": "2026-12-01 09:00"})
    report.unlink()
    before = copy.deepcopy(archive.reports)
    monkeypatch.setattr(archive, "_save", _raise_disk_full)
    try:
        archive.prune()
    except OSError:
        pass
    else:
        raise AssertionError("save failure must propagate")
    assert archive.reports == before


def test_weekly_repair_rolls_back_on_save_failure(tmp_path, monkeypatch):
    archive = WeeklyReportArchive(tmp_path / "reports.json")
    report = tmp_path / "weekly.md"
    report.write_text("# Weekly\n", encoding="utf-8")
    archive.record(report, {"generated": "2026-12-01 09:00"})
    report.write_text("# Weekly changed\n", encoding="utf-8")
    before = copy.deepcopy(archive.reports)
    monkeypatch.setattr(archive, "_save", _raise_disk_full)
    try:
        archive.repair()
    except OSError:
        pass
    else:
        raise AssertionError("save failure must propagate")
    assert archive.reports == before


def test_research_queue_run_approved_rolls_back_on_save_failure(
        tmp_path, monkeypatch):
    queue = ResearchQueue(tmp_path / "queue.json")
    item = queue.add("Ankara")
    queue.approve(item["id"])
    before = copy.deepcopy(queue.items)
    called = []
    monkeypatch.setattr(queue, "_save", _raise_disk_full)
    try:
        queue.run_approved(
            object(), fetcher=lambda *args, **kwargs: called.append(1) or [])
    except OSError:
        pass
    else:
        raise AssertionError("save failure must propagate")
    assert queue.items == before
    assert called == []


def _flaky_queue_save(queue):
    original = queue._save
    calls = {"n": 0}

    def save():
        calls["n"] += 1
        if calls["n"] == 1:
            return original()
        raise OSError("disk full")

    return save


def test_research_queue_run_approved_error_save_rolls_back(
        tmp_path, monkeypatch):
    queue = ResearchQueue(tmp_path / "queue.json")
    item = queue.add("Ankara")
    queue.approve(item["id"])
    monkeypatch.setattr(queue, "_save", _flaky_queue_save(queue))

    def failing_fetcher(*args, **kwargs):
        raise RuntimeError("fetch failed")

    try:
        queue.run_approved(object(), fetcher=failing_fetcher)
    except OSError:
        pass
    else:
        raise AssertionError("save failure must propagate")
    in_memory = copy.deepcopy(queue.items)
    queue._reload()
    assert in_memory == queue.items
    assert queue.items[0]["status"] == "running"
    assert queue.items[0]["error"] == ""


def test_research_queue_run_approved_done_save_rolls_back(
        tmp_path, monkeypatch):
    queue = ResearchQueue(tmp_path / "queue.json")
    item = queue.add("Ankara")
    queue.approve(item["id"])
    monkeypatch.setattr(queue, "_save", _flaky_queue_save(queue))
    try:
        queue.run_approved(
            object(), fetcher=lambda docs, topic, lang, pages: [])
    except OSError:
        pass
    else:
        raise AssertionError("save failure must propagate")
    in_memory = copy.deepcopy(queue.items)
    queue._reload()
    assert in_memory == queue.items
    assert queue.items[0]["status"] == "running"
    assert queue.items[0]["error"] == ""

def test_briefing_task_recent_converts_aware_timestamps():
    from atomzero.briefing import _task_recent
    cutoff = datetime(2026, 12, 9, 12, 0)
    value = "2026-12-09T00:00:00-12:00"
    expected = datetime.fromisoformat(value).astimezone().replace(
        tzinfo=None) >= cutoff
    assert _task_recent(value, cutoff) is expected
    assert _task_recent("2026-12-09T13:00:00", cutoff) is True
    assert _task_recent("2026-12-09T11:00:00", cutoff) is False
    assert _task_recent("not-a-date", cutoff) is False

def test_briefing_source_recent_normalizes_aware_timestamps():
    from atomzero.briefing import _source_recent
    cutoff_ts = datetime(2026, 12, 9, 10, 0).timestamp()
    assert _source_recent(
        {"created": "2020-01-01T00:00:00Z"}, cutoff_ts) is False
    assert _source_recent(
        {"created": "2020-01-01T00:00:00+02:00"}, cutoff_ts) is False
    fresh = datetime.fromtimestamp(cutoff_ts + 3600).astimezone().isoformat()
    assert _source_recent({"created": fresh}, cutoff_ts) is True
    assert _source_recent(
        {"created": "2026-12-09T11:00:00"}, cutoff_ts) is True
    assert _source_recent({}, cutoff_ts) is True
    assert _source_recent({"created": "not-a-date"}, cutoff_ts) is True

def test_build_weekly_review_aware_now_matches_equivalent_offset():
    from atomzero.briefing import build_weekly_review
    from datetime import timezone
    session = {"tasks": [{
        "id": 1, "text": "t", "status": "done",
        "completed": "2026-12-09T12:00:00",
    }]}
    a = datetime(2026, 12, 16, 10, 0, tzinfo=timezone.utc)
    b = datetime(2026, 12, 16, 13, 0,
                 tzinfo=timezone(timedelta(hours=3)))
    ra = build_weekly_review(session, None, None, days=7, now=a)
    rb = build_weekly_review(session, None, None, days=7, now=b)
    assert ra["task_counts"] == rb["task_counts"]
    naive = datetime(2026, 12, 16, 10, 0)
    assert "task_counts" in build_weekly_review(
        session, None, None, days=7, now=naive)


def test_score_task_valid_from_accepts_iso_z_offset_fractional():
    from datetime import timezone
    now = datetime(2026, 12, 9, tzinfo=timezone.utc)
    naive = score_task(
        {"id": "t", "tags": [], "valid_from": "2026-11-01T00:00:00"},
        now=now)
    for value in ("2026-11-01T00:00:00Z",
                  "2026-11-01T00:00:00+00:00",
                  "2026-11-01T00:00:00.000000Z"):
        result = score_task(
            {"id": "t", "tags": [], "valid_from": value}, now=now)
        assert result["score"] == naive["score"]
        assert "age" in result["reasons"]
    invalid = score_task(
        {"id": "t", "tags": [], "valid_from": "not-a-date"}, now=now)
    assert invalid["score"] == 2.0
    assert invalid["reasons"] == []


def test_promote_candidate_converts_aware_now_to_utc(tmp_path):
    from datetime import timezone
    adapter = tmp_path / "adapter-aware"
    adapter.mkdir()
    (adapter / "adapter.pt").write_bytes(b"weights")
    candidate = {"metadata": {"candidate_id": "cand-aware",
                              "family_separation": True}}
    gate = {"status": "pass", "ok": True, "promotable": True,
            "reasons": ["content_loss_improved", "content_ppl_not_worse",
                        "exact_match_ok", "key_copy_ok"]}
    active = tmp_path / "active-aware.json"
    record = promote_candidate(
        candidate, gate, adapter, active,
        now=datetime(2026, 12, 16, 10, 0,
                     tzinfo=timezone(timedelta(hours=3))))
    assert record["promoted_at"] == "2026-12-16T07:00:00Z"
    saved = json.loads(active.read_text(encoding="utf-8"))
    assert saved["promoted_at"] == "2026-12-16T07:00:00Z"


def test_summarize_growth_orders_event_timestamps_by_instant():
    from datetime import timezone
    from atomzero.escalation import (
        decide, record_escalation, summarize_growth)

    def ledger(*at_values):
        rows = []
        for at in at_values:
            row = dict(record_escalation(
                [], decide({"kind": "answer", "confidence": 0.9,
                            "privacy": "public"}, policy={}),
                outcome="success",
                now=datetime(2026, 1, 1, tzinfo=timezone.utc)))
            row["at"] = at
            rows.append(row)
        return rows

    assert summarize_growth(ledger(
        "2026-01-01T10:00:00+02:00",
        "2026-01-01T09:00:00Z"))["last_at"] == "2026-01-01T09:00:00Z"
    assert summarize_growth(ledger(
        "2026-01-01T09:00:00Z",
        "2026-01-01T12:00:00+02:00"))["last_at"] == "2026-01-01T10:00:00Z"
    assert summarize_growth(ledger(
        "2026-01-01T12:00:00Z",
        "2026-01-01T13:00:00+02:00"))["last_at"] == "2026-01-01T12:00:00Z"


def test_summarize_ledger_orders_record_timestamps_by_instant():
    from datetime import timezone
    from atomzero.improvement import record_decision, summarize_ledger
    action = {"action_id": "imp-01-unsupported_claims",
              "kind": "unsupported_claims"}

    def ledger(*at_values):
        rows = []
        for at in at_values:
            row = dict(record_decision(
                [], action, "approve",
                now=datetime(2026, 1, 1, tzinfo=timezone.utc)))
            row["at"] = at
            rows.append(row)
        return rows

    assert summarize_ledger(ledger(
        "2026-01-01T10:00:00+02:00",
        "2026-01-01T09:00:00Z"))["last_at"] == "2026-01-01T09:00:00Z"
    assert summarize_ledger(ledger(
        "2026-01-01T09:00:00Z",
        "2026-01-01T12:00:00+02:00"))["last_at"] == "2026-01-01T10:00:00Z"
    assert summarize_ledger(ledger(
        "2026-01-01T12:00:00Z",
        "2026-01-01T13:00:00+02:00"))["last_at"] == "2026-01-01T12:00:00Z"


def test_rank_tasks_valid_from_sort_key_uses_utc_instant():
    from datetime import timezone
    from atomzero.priority import rank_tasks
    now = datetime(2026, 12, 4, tzinfo=timezone.utc)
    ranked = rank_tasks([
        {"id": "newer", "tags": [],
         "valid_from": "2026-12-03T00:00:00-05:00"},
        {"id": "older", "tags": [],
         "valid_from": "2026-12-03T00:00:00Z"},
    ], now=now)
    assert [row["id"] for row in ranked] == ["older", "newer"]
    tied = rank_tasks([
        {"id": "b", "tags": [],
         "valid_from": "2026-12-03T02:00:00+02:00"},
        {"id": "a", "tags": [],
         "valid_from": "2026-12-03T00:00:00Z"},
    ], now=now)
    assert [row["id"] for row in tied] == ["a", "b"]
    mixed = rank_tasks([
        {"id": "missing", "tags": []},
        {"id": "bad", "tags": [], "valid_from": "not-a-date"},
        {"id": "ok", "tags": [], "valid_from": "2026-12-03T00:00:00"},
    ], now=now)
    assert {row["id"] for row in mixed} == {"missing", "bad", "ok"}


def test_weekly_report_list_orders_exported_at_by_instant(tmp_path):
    from atomzero.weekly_reports import WeeklyReportArchive
    review = {
        "generated": "2026-11-22 09:00",
        "period_days": 7,
        "task_counts": {"open": 1, "completed_recent": 1,
                        "completed_total": 2},
        "pending_gap_count": 0,
        "recent_source_count": 1,
        "graph": {"entities": [], "connections": []},
    }
    archive = WeeklyReportArchive(tmp_path / "weekly_reports.json")
    for name, exported_at in (
        ("offset", "2026-11-22T10:00:00+02:00"),
        ("utc", "2026-11-22T09:00:00Z"),
        ("fractional", "2026-11-22T08:30:00.500+00:00"),
    ):
        report = tmp_path / f"{name}.md"
        report.write_text(f"# {name}\n" + "x" * len(name), encoding="utf-8")
        archive.record(report, review, exported_at=exported_at)
    assert [item["name"] for item in archive.list(order="newest")] == [
        "utc.md", "fractional.md", "offset.md"]
    assert [item["name"] for item in archive.list(order="oldest")] == [
        "offset.md", "fractional.md", "utc.md"]


def test_recover_stale_running_parses_iso_started_at(tmp_path):
    import time as _time
    from datetime import timezone
    from atomzero.research_queue import ResearchQueue

    now = datetime.now(timezone.utc)

    def queue(name, started_at):
        path = tmp_path / f"{name}.json"
        item = {
            "id": "r0001", "topic": "Ankara", "status": "running",
            "lang": "en", "max_pages": 2, "kind": "research",
            "origin_id": "", "created": "2026-12-16T00:00:00",
            "approved_at": "2026-12-16T00:00:00",
            "started_at": started_at, "finished_at": "",
            "sources": [], "error": "",
        }
        path.write_text(json.dumps([item]), encoding="utf-8")
        return ResearchQueue(path)

    recent = (now - timedelta(seconds=30)).strftime("%Y-%m-%dT%H:%M:%SZ")
    assert queue("recent-z", recent).recover_stale_running(3600) == []
    old_z = (now - timedelta(days=2)).strftime("%Y-%m-%dT%H:%M:%SZ")
    assert queue("old-z", old_z).recover_stale_running(3600) == ["r0001"]
    old_local = _time.strftime(
        "%Y-%m-%dT%H:%M:%S", _time.localtime(_time.time() - 7200))
    assert queue("old-local", old_local).recover_stale_running(60) == ["r0001"]


def test_resolve_now_offset_uses_local_calendar_date():
    from atomzero.freshness import _resolve_now

    for value in (
        "2026-01-01T00:30:00+14:00",
        "2025-12-31T23:30:00-12:00",
        "2025-12-31T23:30:00.123456Z",
    ):
        candidate = value[:-1] + "+00:00" if value.endswith(("Z", "z")) else value
        expected = datetime.fromisoformat(candidate).astimezone().date()
        assert _resolve_now(value) == expected
    assert _resolve_now("2026-03-15") == date(2026, 3, 15)


def test_briefing_today_from_now_converts_aware_iso_to_local_date():
    from atomzero.briefing import _today_from_now

    for value in (
        "2026-01-01T00:30:00+14:00",
        "2025-12-31T23:30:00-12:00",
        "2025-12-31T23:30:00.123456Z",
    ):
        candidate = value[:-1] + "+00:00" if value.endswith(("Z", "z")) else value
        expected = datetime.fromisoformat(candidate).astimezone().date().isoformat()
        assert _today_from_now(value) == expected
    assert _today_from_now("2026-03-15T12:34:56") == "2026-03-15"
    assert _today_from_now("2026-03-15") == "2026-03-15"
    assert _today_from_now("not-a-date") == date.today().isoformat()


def test_temporal_parse_date_converts_aware_iso_to_local_date():
    from atomzero.temporal import parse_date

    for value in (
        "2026-01-01T00:30:00+14:00",
        "2025-12-31T23:30:00-12:00",
        "2025-12-31T23:30:00.123456Z",
    ):
        candidate = value[:-1] + "+00:00" if value.endswith(("Z", "z")) else value
        expected = datetime.fromisoformat(candidate).astimezone().date()
        assert parse_date(value) == expected
    assert parse_date("2026-03-15") == date(2026, 3, 15)
    with pytest.raises(ValueError):
        parse_date("not-a-date")


def test_keep_split_orders_by_utc_instant_and_handles_invalid(tmp_path):
    from atomzero.weekly_reports import WeeklyReportArchive
    review = {
        "generated": "2026-11-22 09:00",
        "period_days": 7,
        "task_counts": {"open": 1, "completed_recent": 1,
                        "completed_total": 2},
        "pending_gap_count": 0,
        "recent_source_count": 1,
        "graph": {"entities": [], "connections": []},
    }
    archive = WeeklyReportArchive(tmp_path / "weekly_reports.json")
    for name, exported_at in (
        ("offset", "2026-11-22T10:00:00+02:00"),
        ("utc", "2026-11-22T09:00:00Z"),
        ("fractional", "2026-11-22T08:30:00.500+00:00"),
    ):
        report = tmp_path / f"{name}.md"
        report.write_text(f"# {name}\n", encoding="utf-8")
        archive.record(report, review, exported_at=exported_at)
    assert archive.keep(2) == 1
    assert [item["name"] for item in archive.keep_preview(1)] == [
        "fractional.md"]

    path = tmp_path / "invalid.json"
    entries = [
        {"id": "w0001", "name": "old.md", "path": "",
         "exported_at": "2026-11-21T09:00:00", "size_bytes": 1},
        {"id": "w0002", "name": "new.md", "path": "",
         "exported_at": "2026-11-22T09:00:00", "size_bytes": 1},
        {"id": "w0003", "name": "invalid.md", "path": "",
         "exported_at": "not-a-date", "size_bytes": 1},
        {"id": "w0004", "name": "missing.md", "path": "",
         "exported_at": "", "size_bytes": 1},
    ]
    path.write_text(json.dumps({"version": 1, "reports": entries}),
                    encoding="utf-8")
    archive = WeeklyReportArchive(path)
    assert {item["name"] for item in archive.keep_preview(2)} == {
        "invalid.md", "missing.md"}
    assert archive.keep(2) == 2
    assert archive.count() == 2
    assert [item["name"] for item in archive.keep_preview(1)] == ["old.md"]


def test_neural_rerank_tie_breaks_by_valid_from_instant():
    from atomzero.conversation_memory import ConversationMemory

    class _Vector:
        def __init__(self, values):
            self.vals = list(values)

        def tolist(self):
            return list(self.vals)

    class _Matrix:
        def __init__(self, rows):
            self.rows = [_Vector(row) for row in rows]

        def __getitem__(self, index):
            return self.rows[index]

        def __matmul__(self, other):
            return _Vector([
                sum(a * b for a, b in zip(row.vals, other.vals))
                for row in self.rows])

    class _Embedder:
        def embed(self, texts):
            return _Matrix([[1.0, 0.0] for _ in texts])

    def row(row_id, valid_from=None):
        item = {"id": row_id, "key": "same", "value": "same value",
                "tags": "[]"}
        if valid_from is not None:
            item["valid_from"] = valid_from
        return item

    rows = [
        row("utc_middle", "2026-12-03T00:30:00Z"),
        row("offset_earlier", "2026-12-03T01:00:00+02:00"),
        row("missing"),
        row("bad", "not-a-date"),
        row("fractional_later", "2026-12-03T00:45:00.500+00:00"),
    ]
    ranked = ConversationMemory._neural_rerank(
        "anything", rows, 5, _Embedder())
    assert {item["id"] for item in ranked[:2]} == {"missing", "bad"}
    assert [item["id"] for item in ranked[2:]] == [
        "offset_earlier", "utc_middle", "fractional_later"]


def test_hybrid_rerank_tie_breaks_by_valid_from_instant():
    from atomzero.conversation_memory import ConversationMemory

    def row(row_id, valid_from=None):
        item = {"id": row_id, "key": "same", "value": "same value",
                "tags": "[]"}
        if valid_from is not None:
            item["valid_from"] = valid_from
        return item

    rows = [
        row("utc_middle", "2026-12-03T00:30:00Z"),
        row("offset_earlier", "2026-12-03T01:00:00+02:00"),
        row("fractional_later", "2026-12-03T00:45:00.500+00:00"),
    ]
    ranked = ConversationMemory._hybrid_rerank("anything", rows, 3)
    assert [item["id"] for item in ranked] == [
        "offset_earlier", "utc_middle", "fractional_later"]

    mixed = [
        row("utc_later", "2026-12-03T00:30:00Z"),
        row("missing"), row("bad", "not-a-date"),
        row("offset_earlier", "2026-12-03T01:00:00+02:00"),
    ]
    ranked = ConversationMemory._hybrid_rerank("anything", mixed, 4)
    assert {item["id"] for item in ranked[:2]} == {"missing", "bad"}
    assert [item["id"] for item in ranked[2:]] == [
        "offset_earlier", "utc_later"]


def test_aisc_default_generated_on_converts_aware_created_to_utc_date():
    from atomzero import aisc_spec

    values = {"calibration_date": "2026-11-23"}
    for created in (
        "2026-01-01T00:30:00+14:00",
        "2025-12-31T23:30:00-12:00",
        "2025-12-31T23:30:00.123456Z",
        "2025-12-31T23:30:00.123456z",
    ):
        candidate = (
            created[:-1] + "+00:00"
            if created.endswith(("Z", "z"))
            else created
        )
        from datetime import timezone

        expected = datetime.fromisoformat(
            candidate).astimezone(timezone.utc).date().isoformat()
        assert aisc_spec._default_generated_on(
            {"created": created}, values) == expected
    assert aisc_spec._default_generated_on(
        {"created": "2026-11-23"}, values) == "2026-11-23"
    assert aisc_spec._default_generated_on(
        {"created": "2026-11-23T18:54:31"}, values) == "2026-11-23"
    assert aisc_spec._default_generated_on(
        {"created": "not-a-date"}, values) == "2026-11-23"
    assert aisc_spec._default_generated_on({}, values) == "2026-11-23"


def test_weekly_largest_order_tie_breaks_by_exported_at_instant(tmp_path):
    from atomzero.weekly_reports import WeeklyReportArchive

    entries = [
        {"id": "w0001", "name": "offset.md", "path": "",
         "exported_at": "2026-11-22T10:30:00+02:00", "size_bytes": 10},
        {"id": "w0002", "name": "utc.md", "path": "",
         "exported_at": "2026-11-22T09:00:00Z", "size_bytes": 10},
        {"id": "w0003", "name": "fractional.md", "path": "",
         "exported_at": "2026-11-22T09:30:00.500+00:00", "size_bytes": 10},
        {"id": "w0004", "name": "invalid.md", "path": "",
         "exported_at": "not-a-date", "size_bytes": 10},
        {"id": "w0005", "name": "missing.md", "path": "",
         "exported_at": "", "size_bytes": 10},
    ]
    path = tmp_path / "weekly_reports.json"
    path.write_text(json.dumps({"version": 1, "reports": entries}),
                    encoding="utf-8")
    archive = WeeklyReportArchive(path)
    names = [item["name"] for item in archive.list(limit=5, order="largest")]
    assert names[:3] == ["fractional.md", "utc.md", "offset.md"]
    assert set(names[3:]) == {"invalid.md", "missing.md"}


def test_resolve_now_datetime_aware_uses_local_calendar_date():
    from datetime import timezone
    from atomzero.freshness import _resolve_now

    for value in (
        datetime(2025, 12, 31, 23, 30,
                 tzinfo=timezone(timedelta(hours=-12))),
        datetime(2026, 1, 1, 11, 30, tzinfo=timezone.utc),
        datetime(2026, 1, 1, 14, 30,
                 tzinfo=timezone(timedelta(hours=3))),
    ):
        assert value.astimezone().date() == _resolve_now(value)
    assert _resolve_now(datetime(2026, 3, 15, 23, 59)) == date(2026, 3, 15)


def test_tag_classifier_deep_copies_examples():
    from atomzero.tag_classifier import TagClassifier

    examples = {"release": ["release", "ship"], "gpu": ["gpu"]}
    original = copy.deepcopy(examples)
    clf = TagClassifier(examples).fit()
    examples["release"].append("nebius gpu")
    examples["new"] = ["memory"]
    assert clf.examples == original
    assert "new" not in clf.examples
    assert clf.examples["release"] == ["release", "ship"]


def test_proactive_parse_due_date_normalizes_offset_and_z_strings():
    from atomzero import proactive

    for value in (
        "2026-01-01T00:30:00+14:00",
        "2025-12-31T23:30:00-12:00",
        "2025-12-31T23:30:00.123456Z",
        "2025-12-31T23:30:00.123456z",
    ):
        candidate = (
            value[:-1] + "+00:00"
            if value.endswith(("Z", "z"))
            else value
        )
        expected = datetime.fromisoformat(candidate).astimezone().date()
        assert proactive._parse_due_date(value) == expected
    assert proactive._parse_due_date("2026-03-15") == date(2026, 3, 15)
    assert proactive._parse_due_date(
        "2026-03-15T18:54:31") == date(2026, 3, 15)
    assert proactive._parse_due_date("not-a-date") is None


def test_briefing_today_from_now_aware_datetime_local_date():
    from datetime import timezone
    from atomzero.briefing import _today_from_now

    for value in (
        datetime(2025, 12, 31, 23, 30,
                 tzinfo=timezone(timedelta(hours=-12))),
        datetime(2026, 1, 1, 11, 30, tzinfo=timezone.utc),
        datetime(2026, 1, 1, 14, 30,
                 tzinfo=timezone(timedelta(hours=3))),
    ):
        assert _today_from_now(value) == value.astimezone().date().isoformat()
    assert _today_from_now(datetime(2026, 3, 15, 23, 59)) == "2026-03-15"


def test_briefing_tag_audit_view_aware_generated_local_time():
    from datetime import timezone
    from atomzero.briefing import task_tag_audit_view

    values = (
        datetime(2025, 12, 31, 23, 30,
                 tzinfo=timezone(timedelta(hours=-12))),
        datetime(2026, 1, 1, 11, 30, tzinfo=timezone.utc),
        datetime(2026, 1, 1, 14, 30,
                 tzinfo=timezone(timedelta(hours=3))),
    )
    expected = values[0].astimezone().strftime("%Y-%m-%d %H:%M")
    for value in values:
        view = task_tag_audit_view({"tag_audit": []}, now=value)
        assert view["generated"] == expected
    naive = datetime(2026, 1, 1, 11, 30)
    assert task_tag_audit_view(
        {"tag_audit": []}, now=naive)["generated"] == "2026-01-01 11:30"


def test_temporal_parse_date_aware_datetime_uses_local_date():
    from datetime import timezone
    from atomzero.temporal import parse_date

    values = (
        datetime(2025, 12, 31, 23, 30,
                 tzinfo=timezone(timedelta(hours=-12))),
        datetime(2026, 1, 1, 11, 30, tzinfo=timezone.utc),
        datetime(2026, 1, 1, 14, 30,
                 tzinfo=timezone(timedelta(hours=3))),
    )
    expected = values[0].astimezone().date()
    for value in values:
        assert value.astimezone().date() == expected
        assert parse_date(value) == expected
    assert parse_date(datetime(2026, 3, 15, 23, 59)) == date(2026, 3, 15)
    assert parse_date(date(2026, 3, 15)) == date(2026, 3, 15)


def test_briefing_task_tag_view_aware_generated_local_time():
    from datetime import timezone
    from atomzero.briefing import task_tag_view

    values = (
        datetime(2025, 12, 31, 23, 30,
                 tzinfo=timezone(timedelta(hours=-12))),
        datetime(2026, 1, 1, 11, 30, tzinfo=timezone.utc),
        datetime(2026, 1, 1, 14, 30,
                 tzinfo=timezone(timedelta(hours=3))),
    )
    expected = values[0].astimezone().strftime("%Y-%m-%d %H:%M")
    session = {"tasks": [{"id": 1, "text": "t", "status": "open",
                          "tags": ["work"]}]}
    for value in values:
        view = task_tag_view(session, now=value)
        assert view["generated"] == expected
    naive = task_tag_view(session, now=datetime(2026, 3, 15, 9, 5))
    assert naive["generated"] == "2026-03-15 09:05"
    explicit = task_tag_view(session, now="2026-03-15 09:05")
    assert explicit["generated"] == "2026-03-15 09:05"


def test_briefing_task_list_view_aware_generated_local_time():
    from datetime import timezone
    from atomzero.briefing import task_list_view

    values = (
        datetime(2025, 12, 31, 23, 30,
                 tzinfo=timezone(timedelta(hours=-12))),
        datetime(2026, 1, 1, 11, 30, tzinfo=timezone.utc),
        datetime(2026, 1, 1, 14, 30,
                 tzinfo=timezone(timedelta(hours=3))),
    )
    expected = values[0].astimezone().strftime("%Y-%m-%d %H:%M")
    session = {"tasks": [{"id": 1, "text": "open task", "status": "open"}]}
    for value in values:
        view = task_list_view(session, now=value)
        assert view["generated"] == expected
    naive = task_list_view(session, now=datetime(2026, 3, 15, 9, 5))
    assert naive["generated"] == "2026-03-15 09:05"
    explicit = task_list_view(session, now="2026-03-15 09:05")
    assert explicit["generated"] == "2026-03-15 09:05"


def test_copy_tool_bracket_blocks_ignore_quoted_brackets():
    from atomzero.copy_tool import extract_pairs

    text = 'a="x[y]"; b="[1, 2]"; c=3'
    assert extract_pairs(text) == [
        ("a", "x[y]"), ("b", "[1, 2]"), ("c", "3")]
    escaped = r'note="he said \"see [x]\""; n=1'
    assert extract_pairs(escaped) == [
        ("note", 'he said "see [x]"'), ("n", "1")]
    assert extract_pairs('[a="x[y]"; b=2]') == [
        ("a", "x[y]"), ("b", "2")]


def test_recall_city_capture_stops_at_sentence_boundary():
    from atomzero.recall_router import route_recall

    result = route_recall([
        "I live in Berlin. I like tea.",
        "What is my city?",
    ])
    assert result["handled"] is True
    assert result["value"] == "Berlin"
    assert result["answer"] == "Berlin."
    same_turn = route_recall("I live in Paris. What is my city?")
    assert same_turn["value"] == "Paris"
    spaced = route_recall([
        "I'm based in Lisbon.  I work remotely.",
        "Where am I based?",
    ])
    assert spaced["value"] == "Lisbon"


def test_timeline_dedup_keeps_page_and_section_provenance():
    from atomzero.timeline import extract_timeline

    class _Chunks:
        def __init__(self, rows):
            self.rows = rows

        def chunks(self, limit):
            return list(self.rows)

    sentence = "The launch was on 5 January 2020."
    docs = _Chunks([
        {"source": "report.txt", "title": "Report", "page": 1,
         "section": "Intro", "chunk": sentence},
        {"source": "report.txt", "title": "Report", "page": 3,
         "section": "Appendix", "chunk": sentence},
        {"source": "report.txt", "title": "Report", "page": 1,
         "section": "Details", "chunk": sentence},
    ])
    result = extract_timeline(docs)
    assert result["count"] == 3
    assert sorted(
        (event["page"], event["section"]) for event in result["events"]
    ) == [(1, "Details"), (1, "Intro"), (3, "Appendix")]


def test_briefing_build_briefing_aware_generated_local_time():
    from datetime import timezone
    from atomzero.briefing import build_briefing

    values = (
        datetime(2025, 12, 31, 23, 30,
                 tzinfo=timezone(timedelta(hours=-12))),
        datetime(2026, 1, 1, 11, 30, tzinfo=timezone.utc),
        datetime(2026, 1, 1, 14, 30,
                 tzinfo=timezone(timedelta(hours=3))),
    )
    expected = values[0].astimezone().strftime("%Y-%m-%d %H:%M")
    for value in values:
        view = build_briefing(None, None, None, now=value)
        assert view["generated"] == expected
    naive = build_briefing(None, None, None, now=datetime(2026, 3, 15, 9, 5))
    assert naive["generated"] == "2026-03-15 09:05"
    assert build_briefing(
        None, None, None, now="2026-03-15 09:05")["generated"] == (
        "2026-03-15 09:05")


def test_briefing_weekly_review_aware_generated_local_time():
    from datetime import timezone
    from atomzero.briefing import build_weekly_review

    values = (
        datetime(2025, 12, 31, 23, 30,
                 tzinfo=timezone(timedelta(hours=-12))),
        datetime(2026, 1, 1, 11, 30, tzinfo=timezone.utc),
        datetime(2026, 1, 1, 14, 30,
                 tzinfo=timezone(timedelta(hours=3))),
    )
    expected = values[0].astimezone().strftime("%Y-%m-%d %H:%M")
    for value in values:
        view = build_weekly_review(None, None, None, now=value)
        assert view["generated"] == expected
        assert view["text"].splitlines()[0] == (
            f"Weekly review - {expected} (last 7 days)")
    naive = build_weekly_review(
        None, None, None, now=datetime(2026, 3, 15, 9, 5))
    assert naive["generated"] == "2026-03-15 09:05"


def test_self_code_diff_missing_line_defaults_to_zero():
    from atomzero.self_code_diff import compare_reports

    before = {"findings": [{
        "finding_id": "sc-1",
        "kind": "broad_exception",
        "severity": "medium",
        "path": "src/atomzero/mod.py",
        "message": "broad",
    }]}
    result = compare_reports(before, {"findings": []})
    assert [item["finding_id"] for item in result["resolved"]] == ["sc-1"]
    assert result["resolved"][0]["line"] == 0
    assert result["summary"]["resolved"] == 1
    assert result["ok"] is True


def test_version_diff_render_reports_changed_block_count():
    from atomzero.version_diff import _render, audit_document_diff

    report = audit_document_diff("old text", "new text")
    text = _render(report)
    assert "~1 = 0" in text
    assert "~True" not in text
    assert "~False" not in text
    multiple = audit_document_diff("A\n\nB", "C\n\nD")
    assert "~2 = 0" in _render(multiple)
    identical = audit_document_diff("A\n\nB", "A\n\nB")
    assert "~0 = 2" in _render(identical)


def test_self_improve_metric_number_rejects_nonfinite():
    from atomzero.self_improve import _metric_number

    assert _metric_number(float("inf")) is None
    assert _metric_number(float("-inf")) is None
    assert _metric_number(float("nan")) is None
    assert _metric_number(0.25) == 0.25
    assert _metric_number(3) == 3
    assert _metric_number(True) is None
    assert _metric_number("0.25") is None


def test_doc_memory_citation_refreshes_provenance():
    from atomzero.doc_memory import add_citation_source

    sources = {}
    add_citation_source(
        sources, {"source": "note.txt", "title": "Note", "page": 1})
    add_citation_source(
        sources,
        {"source": "note.txt", "page": 2, "verified": True,
         "reviewer": "alice", "verified_at": "2026-01-01T00:00:00",
         "source_url": "https://example.test/note", "kind": "teacher"})
    row = sources["note.txt"]
    assert row["pages"] == [1, 2]
    assert row["verified"] is True
    assert row["reviewer"] == "alice"
    assert row["source_url"] == "https://example.test/note"
    assert row["kind"] == "teacher"
    assert row["title"] == "Note"


def test_instruction_verifier_main_resolves_repo_root(tmp_path):
    import json
    from atomzero import instruction_verifier as iv

    out = tmp_path / "holdout37.json"
    code = iv.main(["--holdout", "37", "--out", str(out)])
    assert code == 0
    report = json.loads(out.read_text(encoding="utf-8"))
    assert report["h37"]["total"] > 0
    assert report["h37"]["kind_ok"] > 0


def test_verifier_pipeline_sampled_candidate_keeps_source_label(monkeypatch):
    import atomzero.verifier_pipeline as vp

    prompt = "Write this notice in lowercase: KEEP THE HATCH SHUT"
    bad = "KEEP THE HATCH SHUT"
    good = "keep the hatch shut"
    monkeypatch.setattr(vp, "generate_candidates", lambda *args, **kwargs: {
        "base": [bad, bad, bad],
        "format": [bad, good, bad],
        "hard": [bad, bad, bad],
    })
    result = vp.verify_prompt(None, None, prompt, samples=2,
                              repair=False, retries=False)
    assert result["source"] == "format"
    assert result["answer"] == good
    assert result["index"] == 4


def test_skills_chain_previous_placeholder_with_previous_prompt():
    from atomzero.skills import SkillRegistry, execute_chain

    registry = SkillRegistry([
        {"name": "first", "prompt": "A: {query}", "use_context": False,
         "provider": False},
        {"name": "second", "prompt": "B {query} | prev: {previous}",
         "use_context": False, "provider": False},
    ])
    result = execute_chain(
        registry,
        [{"name": "first", "query": "hello"},
         {"name": "second", "query": "Reuse: {previous}"}],
        "start")
    assert result["steps"][1]["query"] == "Reuse: A: hello"
    no_carry = execute_chain(
        registry,
        [{"name": "first", "query": "hello"},
         {"name": "second", "query": "Reuse: {previous}"}],
        "start", carry_context=False)
    assert no_carry["steps"][1]["query"].strip() == "Reuse:"
    assert "{previous}" not in no_carry["steps"][1]["query"]


def test_format_router_opener_requires_word_boundary():
    from atomzero.format_router import route_format

    out = route_format(
        "Start your reply with 'Sure' and name a boat.",
        "Surely the answer is a heron.")
    assert out == "Sure \u2014 surely the answer is a heron."
    no_out = route_format(
        "Begin with 'No' and answer the question.",
        "Nobody knows the answer.")
    assert no_out == "No \u2014 nobody knows the answer."
    assert route_format("Start with 'Sure'. Name a boat.",
                        "Sure, how about Heron?") == "Sure, how about Heron?"


def test_contradictions_date_matches_rejects_impossible_dates():
    from atomzero.contradictions import date_matches

    assert date_matches("The deadline is 2024-02-31.") == []
    assert date_matches("The deadline is 31 April 2024.") == []
    assert date_matches("The deadline is February 31, 2024.") == []
    assert [item["date"] for item in
            date_matches("The leap day is 2024-02-29.")] == ["2024-02-29"]
    assert [item["date"] for item in
            date_matches("The meeting is 31 December 2023.")] == ["2023-12-31"]


def test_instruction_check_scans_json_objects():
    from atomzero.instruction_check import check_reply

    row = {"type": "json_keys", "check": {"keys": ["name", "price"]}}
    reply = 'Draft {not json} then result: {"name": "Core A", "price": 12}'
    assert check_reply(row, reply) == (True, "missing=-")
    second = '{"name": "Core A"} then {"name": "Core A", "price": 12}'
    assert check_reply(row, second) == (True, "missing=-")
    assert check_reply(row, '{"name": "Core A"}') == (False, "missing=price")
    assert check_reply(row, "no json here") == (False, "no_json")
    assert check_reply(row, "{oops}") == (False, "bad_json")


def test_plan_audit_main_handles_bad_input(tmp_path, capsys):
    from atomzero.plan_audit import main as plan_main

    assert plan_main(["--steps", "{not-json"]) == 2
    captured = capsys.readouterr()
    assert "atomzero-plan:" in captured.err
    assert "Traceback" not in captured.err

    missing = tmp_path / "missing-plan.json"
    assert plan_main(["--file", str(missing)]) == 2
    captured = capsys.readouterr()
    assert "atomzero-plan:" in captured.err
    assert "Traceback" not in captured.err


def test_morphology_strip_query_stopwords_folds_turkish_case():
    from atomzero.morphology import strip_query_stopwords

    words = ["\u0130\u00c7\u0130N", "G\u0130B\u0130", "DE\u011e\u0130L",
             "\u00c7OK", "\u00d6NCE", "\u015eEY", "VE",
             "K\u0130TAP", "Ankara"]
    assert strip_query_stopwords(words) == ["K\u0130TAP", "Ankara"]
    assert strip_query_stopwords(["\u0130le", "\u0130SE", "B\u0130R",
                                  "Kitap"]) == ["Kitap"]


def test_numeric_router_budget_amount_order():
    from atomzero.numeric_router import route_numeric

    result = route_numeric(["Can I spend $300 if my budget is $500?"])
    assert result["limit"] == 500.0
    assert result["value"] == 300.0
    assert result["answer"] == "Yes, $300 is within your $500 budget."

    over = route_numeric(["Can I spend $650 if my budget is $500?"])
    assert over["limit"] == 500.0
    assert over["answer"] == "No, $650 is over your $500 budget by $150."

    first = route_numeric(["My budget is $500, can I spend $300?"])
    assert first["answer"] == "Yes, $300 is within your $500 budget."


def test_hungry_clean_question_truncation_keeps_question_mark():
    from atomzero.hungry import clean_question

    question = clean_question("What " + ("x" * 320))
    assert len(question) <= 300
    assert question.endswith("?")
    assert clean_question("-  What   is   X?") == "What is X?"
    assert clean_question("What is the capital of France?") == (
        "What is the capital of France?")


def test_relations_extract_relations_limit_allows_5000(tmp_path):
    from atomzero.doc_memory import DocMemory
    from atomzero.relations import extract_relations

    docs = DocMemory(tmp_path / "docs.db")
    sentences = [f"Node{i} was born in Place{i}." for i in range(500)]
    sentences.append("Zeta is the capital of Yotta.")
    docs.add_text("many.txt", "\n\n".join(sentences), title="Many relations")
    try:
        result = extract_relations(docs, limit=5000)
        assert result["limit"] == 5000
        assert result["count"] == 501
        assert len(result["relations"]) == 501
        assert result["weights_changed"] is False
        default = extract_relations(docs)
        assert default["limit"] == 100
        assert len(default["relations"]) == 100
    finally:
        docs.close()


def test_knowledge_graph_entity_sources_reports_total_matches(tmp_path):
    from atomzero.doc_memory import DocMemory
    from atomzero.knowledge_graph import entity_sources

    docs = DocMemory(tmp_path / "docs.db")
    try:
        for index in range(5):
            docs.add_text(f"doc{index}.txt", f"Ankara note {index}.",
                          title=f"Doc {index}")
        data = entity_sources(docs, "Ankara", limit=2)
        assert len(data["sources"]) == 2
        assert data["matched_chunks"] == 5
        small = entity_sources(docs, "Ankara", limit=10)
        assert small["matched_chunks"] == 5
        assert len(small["sources"]) == 5
        missing = entity_sources(docs, "Istanbul")
        assert missing["matched_chunks"] == 0
        assert missing["sources"] == []
    finally:
        docs.close()

def test_consensus_cluster_claims_checks_all_numbers():
    from atomzero.consensus import cluster_claims

    rows = [
        {"claim_id": "c1", "text": "The battery lasts many hours.",
         "start": 0, "source": "a.txt"},
        {"claim_id": "c2", "text": "The battery lasts 8 hours.",
         "start": 0, "source": "b.txt"},
        {"claim_id": "c3", "text": "The battery lasts 10 hours.",
         "start": 0, "source": "c.txt"},
    ]
    clusters = cluster_claims(rows)
    assert len(clusters) == 2
    groups = [[claim["text"] for claim in cluster["claims"]]
              for cluster in clusters]
    assert not any(
        any("8 hours" in text for text in group)
        and any("10 hours" in text for text in group)
        for group in groups)


def test_evaluation_verify_archive_rejects_nested_forbidden_keys():
    from atomzero.evaluation import archive_report, verify_archive

    entry = archive_report({
        "ok": True,
        "summary": {"total": 1, "passed": 1, "failed": 0,
                    "manual_required": 0},
        "method": "allowlisted_evaluation_gate_v1",
        "checks": [{
            "name": "claims", "kind": "pytest",
            "target": "tests/test_claims.py", "ok": True,
            "status": "pass", "duration_ms": 10,
        }],
    })
    assert verify_archive([entry])["ok"] is True
    entry["checks"][0]["output"] = "private output"
    entry["checks"][0]["meta"] = {"content": "secret content"}
    result = verify_archive([entry])
    assert result["ok"] is False
    errors = "\n".join(result["errors"])
    assert "output" in errors
    assert "content" in errors


def test_skill_tools_date_offset_huge_offsets():
    import pytest
    from atomzero.skill_tools import SkillToolError, date_offset

    for kwargs in ({"days": 10 ** 18}, {"weeks": 10 ** 18},
                   {"days": -(10 ** 18)}, {"weeks": -(10 ** 18)}):
        with pytest.raises(SkillToolError):
            date_offset("2024-01-01", **kwargs)
    assert date_offset("2032-01-04", days=30) == "2032-02-03"
    assert date_offset("2032-01-04", weeks=2) == "2032-01-18"
    with pytest.raises(SkillToolError):
        date_offset("2032-01-01", days=100000)
def test_web_research_fetch_url_rechecks_redirect_target(monkeypatch):
    import socket as socket_mod

    from atomzero import web_research

    class Response:
        headers = {"Content-Type": "text/html; charset=utf-8"}

        def __init__(self, final):
            self._final = final

        def read(self, limit=-1):
            return b"<html><title>Demo</title><body>Hello</body></html>"

        def geturl(self):
            return self._final

        def __enter__(self):
            return self

        def __exit__(self, *args):
            return False

    real_getaddrinfo = socket_mod.getaddrinfo

    def fake_getaddrinfo(host, *args, **kwargs):
        if host == "public.example":
            return [(socket_mod.AF_INET, socket_mod.SOCK_STREAM, 6, "",
                     ("93.184.216.34", 0))]
        return real_getaddrinfo(host, *args, **kwargs)

    monkeypatch.setattr(web_research.socket, "getaddrinfo", fake_getaddrinfo)
    monkeypatch.setattr(
        web_research.urllib.request, "urlopen",
        lambda request, timeout=15: Response("http://127.0.0.1/private"))

    with pytest.raises(ValueError, match="private/loopback"):
        web_research.fetch_url("http://public.example/page")

    final, body, ctype = web_research.fetch_url(
        "http://public.example/page", allow_private=True)
    assert final == "http://127.0.0.1/private"
    assert "Hello" in body
    assert ctype.startswith("text/html")


def test_aisc_coverage_evidence_files_preserve_dot_prefixes():
    from atomzero.aisc_coverage import evidence_files

    assert evidence_files(
        ".hidden/config.py and .tools/check.py and ../shared/tool.py"
    ) == [".hidden/config.py", ".tools/check.py", "../shared/tool.py"]
    assert evidence_files(
        "tests/test_a.py numeric case; tests\\test_b.py; "
        "./src/atomzero/claims.py"
    ) == ["tests/test_a.py", "tests/test_b.py", "src/atomzero/claims.py"]


def test_ml_safety_build_safety_filter_import_fallback():
    from atomzero.ml_safety import DEFAULT_HEAD, build_safety_filter
    from atomzero.safety import SafetyFilter

    class MissingTorchEncoder:
        def embed(self, texts):
            raise ImportError("optional torch backend is not installed")

    result = build_safety_filter(
        head_path=DEFAULT_HEAD, encoder=MissingTorchEncoder(), preflight=True)
    assert type(result) is SafetyFilter
    assert type(build_safety_filter(prefer_ml=False)) is SafetyFilter
def test_self_code_audit_tree_ignores_bare_clock_calls(tmp_path):
    from atomzero.self_code import _ast_code_findings, audit_tree

    tests_dir = tmp_path / "tests"
    tests_dir.mkdir()
    (tests_dir / "test_clock.py").write_text(
        "def test_now():\n"
        "    now()\n"
        "\n"
        "\n"
        "def test_today():\n"
        "    today()\n",
        encoding="utf-8",
    )
    assert audit_tree(tmp_path) == []
    source = (
        "from datetime import date, datetime\n"
        "\n"
        "\n"
        "def test_clock():\n"
        "    datetime.now()\n"
        "    date.today()\n"
    )
    wall = [finding for finding in
            _ast_code_findings("tests/test_clock.py", source, is_test=True)
            if finding["kind"] == "wall_clock_test"]
    assert [finding["line"] for finding in wall] == [5, 6]


def test_tool_registry_save_without_directory_raises(tmp_path, monkeypatch):
    from atomzero.tool_registry import ToolRegistry, ToolRegistryError

    monkeypatch.chdir(tmp_path)
    registry = ToolRegistry()
    item = {
        "name": "add_tool",
        "version": 1,
        "description": "add two integers",
        "code": "def add(a, b):\n    return a + b\n",
        "triggers": ["add"],
        "tests": {"public": [{"args": [1, 2], "expected": 3}]},
        "provenance": {"model": "test", "attempts": 1},
        "status": "accepted",
    }
    with pytest.raises(ToolRegistryError, match="no registry directory"):
        registry.save(item)
    assert list(tmp_path.glob("*.json")) == []
    assert registry.tools == []
    configured = ToolRegistry(directory=str(tmp_path / "configured"))
    path = configured.save(item)
    assert path.is_file()
    assert path.parent == tmp_path / "configured"


def test_briefing_delete_task_tag_failure_is_atomic():
    from atomzero.briefing import delete_task_tag

    data = {"tasks": [
        {"id": "not-an-int", "text": "keep", "status": "open",
         "tags": ["work", "home"]},
    ]}
    with pytest.raises(ValueError, match="'work' is not used"):
        delete_task_tag(data, "work")
    assert data["tasks"][0]["tags"] == ["work", "home"]
    assert "tag_removed" not in data["tasks"][0]
    assert "tag_delete_undo" not in data
    ok = {"tasks": [
        {"id": 1, "text": "a", "status": "open", "tags": ["work", "home"]},
        {"id": 2, "text": "c", "status": "done", "tags": ["home"]},
    ]}
    result = delete_task_tag(ok, "work")
    assert result["updated"] == 1
    assert result["task_ids"] == [1]
    assert ok["tasks"][0]["tags"] == ["home"]
    assert ok["tag_delete_undo"]["tasks"] == [
        {"id": 1, "tags": ["work", "home"]}]
    assert ok["tag_audit"][-1]["action"] == "delete_tag"

def test_answerability_disabled_enforce_gate_does_not_refuse():
    from atomzero.answerability import AnswerabilityGate

    gate = AnswerabilityGate(mode="enforce", env={})
    assert gate.enabled is False
    result = gate.evaluate("what is the launch code?", [])
    assert result["applied"] is False
    assert result["refused"] is False
    assert result["reason"] == "no_profile"


def test_instruction_verifier_trays_comma_parts_each_multiplies():
    from atomzero.instruction_verifier import parse_check

    prompt = ("A shelf has 6 trays, with 12 parts each. "
              "Reply with the number only.")
    assert parse_check(prompt) == ("number_only", {"value": 72})


def test_version_diff_summary_reports_changed_blocks_count():
    from atomzero.version_diff import audit_document_diff

    report = audit_document_diff("A\n\nB", "C\n\nD")
    summary = report["summary"]
    assert summary["changed"] is True
    assert summary["changed_blocks"] == 2
    assert type(summary["changed_blocks"]) is int
    assert len(report["changes"]["changed"]) == 2


def test_instruction_check_contains_all_matches_whole_words():
    from atomzero.instruction_check import check_reply

    cat = {"type": "contains_all", "check": {"words": ["cat"]}}
    assert check_reply(cat, "The category is empty.") == (
        False, "missing=cat")
    gas = {"type": "contains_all", "check": {"words": ["gas"]}}
    assert check_reply(gas, "Gather the wood.") == (False, "missing=gas")
    plural = {"type": "contains_all",
              "check": {"words": ["crowberry", "whitefish"]}}
    assert check_reply(
        plural, "A stew with crowberries and whitefish.") == (
        True, "missing=-")


def test_lora_merge_keeps_bias_adapter_without_base_bias():
    import torch
    import torch.nn as nn

    from atomzero.lora import LoRAMultiheadAttention, merge_lora

    class Holder(nn.Module):
        def __init__(self, attention):
            super().__init__()
            self.attention = attention

    torch.manual_seed(0)
    base = nn.MultiheadAttention(8, 2, bias=False, batch_first=True)
    attention = LoRAMultiheadAttention(base, r=2, alpha=4, adapt_bias=True)
    with torch.no_grad():
        attention.lora_bias_A.normal_()
        attention.lora_bias_B.normal_()
    model = Holder(attention)
    x = torch.randn(2, 5, 8)
    before, _ = attention(x, x, x)
    merge_lora(model)
    after, _ = attention(x, x, x)
    assert torch.allclose(before, after, atol=1e-6)


def test_verifier_pipeline_source_survives_repair_dedupe(monkeypatch):
    import atomzero.verifier_pipeline as vp

    answers = {"base": "warm bread", "format": "warm bread",
               "hard": "warm bread now"}
    monkeypatch.setattr(
        vp, "_generate",
        lambda model, tokenizer, adapter, prompt, max_new, **kwargs:
        answers[adapter])
    result = vp.verify_prompt(
        None, None, "Return exactly 3 words: 'warm bread now'", samples=0)
    assert result["answer"] == "warm bread now"
    assert result["source"] == "hard"


def test_memory_ledger_verify_reports_non_object_line(tmp_path):
    from atomzero.memory_ledger import MemoryLedger

    path = tmp_path / "ledger.jsonl"
    path.write_text("123\n", encoding="utf-8")
    report = MemoryLedger(path).verify()
    assert report["ok"] is False
    assert any("must be a JSON object" in error for error in report["errors"])


def test_memory_ledger_read_rejects_non_object_line(tmp_path):
    from atomzero.memory_ledger import MemoryLedger, MemoryLedgerError

    path = tmp_path / "ledger.jsonl"
    path.write_text("123\n", encoding="utf-8")
    with pytest.raises(MemoryLedgerError):
        MemoryLedger(path).read()


def test_chat_human_fact_with_question_gets_an_answer(tmp_path):
    from atomzero.chat_human import ChatHuman

    calls = []
    human = ChatHuman(tmp_path / "memory.json")

    def generator(text):
        calls.append(text)
        return "Paris is the capital."

    human.generator = generator
    reply = human.respond("My name is Ali, what is the capital of France?")
    assert calls == ["My name is Ali, what is the capital of France?"]
    assert reply == "Paris is the capital."
    assert human.respond("My name is Ali.") == "I will remember that."


def test_instruction_check_list_items_without_words():
    from atomzero.instruction_check import check_reply

    row = {"type": "min_items", "check": {"min_items": 1}}
    assert check_reply(row, "**") == (False, "items=0")


def test_feedback_store_non_utf8_is_a_feedback_error(tmp_path):
    from atomzero.feedback import FeedbackError, FeedbackStore

    path = tmp_path / "feedback.json"
    path.write_text("[]", encoding="utf-16")
    with pytest.raises(FeedbackError):
        FeedbackStore(path)


def test_claims_cli_non_utf8_is_an_input_error(tmp_path, capsys):
    from atomzero.claims import main

    path = tmp_path / "note.txt"
    path.write_text("hello", encoding="utf-16")
    assert main(["--file", str(path)]) == 2
    assert "cannot read file" in capsys.readouterr().err


def test_consensus_cli_non_utf8_is_an_input_error(tmp_path, capsys):
    from atomzero.consensus import main

    path = tmp_path / "hits.json"
    path.write_text("[]", encoding="utf-16")
    assert main(["--file", str(path)]) == 2
    assert "input error" in capsys.readouterr().err


def test_temporal_cli_non_utf8_is_an_input_error(tmp_path, capsys):
    from atomzero.temporal import main

    path = tmp_path / "hits.json"
    path.write_text("[]", encoding="utf-16")
    assert main(["--file", str(path)]) == 2
    assert "input error" in capsys.readouterr().err


def test_ml_safety_head_without_threshold_falls_back_to_rules(tmp_path):
    import json

    from atomzero.ml_safety import build_safety_filter

    class Encoder:
        def embed(self, texts):
            return [[1.0, 0.0] for _ in texts]

    head = {"dim": 2, "binary": {"w": [1.0, 0.0], "b": 0.0},
            "category": {"classes": ["toxic"], "w": [[1.0], [0.0]],
                         "b": [0.0]}}
    path = tmp_path / "head.json"
    path.write_text(json.dumps(head), encoding="utf-8")
    safety = build_safety_filter(head_path=path, encoder=Encoder())
    assert type(safety).__name__ == "SafetyFilter"


def test_conversation_memory_long_tag_is_stored_once(tmp_path):
    import json

    from atomzero.conversation_memory import ConversationMemory

    mem = ConversationMemory(tmp_path / "memory.db")
    try:
        record_id = mem.add_record("s", "fact", "k", "v")
        tag = "x" * 100
        mem.add_tag(record_id, tag)
        mem.add_tag(record_id, tag)
        row = mem.db.execute(
            "SELECT tags FROM records WHERE id=?", (record_id,)).fetchone()
        assert json.loads(row["tags"]) == ["x" * 80]
    finally:
        mem.close()


def test_conversation_memory_generator_tags_reach_the_index(tmp_path):
    from atomzero.conversation_memory import ConversationMemory

    mem = ConversationMemory(tmp_path / "memory.db")
    try:
        record_id = mem.add_record(
            "s", "fact", "target", "v", tags=(t for t in ["alpha", "zeta"]))
        row = mem.db.execute(
            "SELECT tags FROM records_fts WHERE record_id=?",
            (record_id,)).fetchone()
        assert row["tags"] == "alpha zeta"
    finally:
        mem.close()


def test_conversation_memory_rejects_terminal_initial_state(tmp_path):
    from atomzero.conversation_memory import ConversationMemory

    mem = ConversationMemory(tmp_path / "memory.db")
    try:
        with pytest.raises(ValueError):
            mem.add_record("s", "constraint", "k", "v", state="revoked")
    finally:
        mem.close()
