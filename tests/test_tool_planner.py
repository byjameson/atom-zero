import pytest

from atomzero.agent_runtime import AgentSession
from atomzero.doc_memory import DocMemory
from atomzero.tool_planner import (
    MAX_STEPS,
    ToolPlanError,
    execute_plan,
    planner_prompt,
    propose_plan,
    validate_plan,
)


@pytest.fixture
def session(tmp_path):
    docs = DocMemory(tmp_path / "docs.db")
    docs.add_blocks("manual.pdf", [{
        "text": "The warranty code is W-7781.",
        "page": 3,
        "section": "Warranty",
    }])
    agent = AgentSession("s1", tmp_path / "memory.json", docs=docs)
    try:
        yield agent
    finally:
        docs.close()


def test_validate_plan_accepts_allowlisted_tools():
    plan = validate_plan([
        {"tool": "time"},
        {"tool": "calculator", "args": {"expression": "2 + 2"}},
        {"tool": "search_docs", "args": {"query": "warranty", "k": 2}},
    ])
    assert [step["tool"] for step in plan] == [
        "time", "calculator", "search_docs"]
    assert plan[2]["args"]["k"] == 2


def test_validate_plan_rejects_unknown_tool_and_fields():
    with pytest.raises(ToolPlanError):
        validate_plan([{"tool": "shell", "args": {"cmd": "dir"}}])
    with pytest.raises(ToolPlanError):
        validate_plan([{"tool": "time", "extra": True}])
    with pytest.raises(ToolPlanError):
        validate_plan([{"tool": "calculator",
                        "args": {"expression": "2+2", "code": "x"}}])


def test_validate_plan_rejects_too_many_steps_and_bad_args():
    with pytest.raises(ToolPlanError):
        validate_plan([{"tool": "time"}] * (MAX_STEPS + 1))
    with pytest.raises(ToolPlanError):
        validate_plan([{"tool": "task_complete",
                        "args": {"id": "one"}}])
    with pytest.raises(ToolPlanError):
        validate_plan([{"tool": "search_docs", "args": {"query": ""}}])


def test_side_effect_requires_confirmation(session):
    result = execute_plan(session, [{
        "tool": "task_add", "args": {"text": "buy milk"}}])
    assert result["status"] == "confirmation_required"
    assert result["results"] == []
    assert session.human.data["tasks"] == []


def test_confirmed_side_effect_executes(session):
    result = execute_plan(session, [{
        "tool": "task_add", "args": {"text": "buy milk"}}], confirm=True)
    assert result["status"] == "ok"
    assert result["results"][0]["result"]["id"] == 1
    assert session.human.data["tasks"][0]["text"] == "buy milk"


@pytest.mark.parametrize("confirm", ["false", "true", 1])
def test_side_effect_rejects_non_boolean_confirmation(session, confirm):
    result = execute_plan(session, [{
        "tool": "task_add", "args": {"text": "buy milk"}}], confirm=confirm)
    assert result["status"] == "confirmation_required"
    assert result["confirm"] is False
    assert result["results"] == []
    assert result["side_effects"][0]["tool"] == "task_add"
    assert session.human.data["tasks"] == []


def test_read_only_plan_executes_with_non_boolean_confirmation(session):
    result = execute_plan(
        session, [{"tool": "calculator", "args": {"expression": "2 + 3"}}],
        confirm="false")
    assert result["status"] == "ok"
    assert result["results"][0]["result"]["value"] == "5"
    assert result["confirm"] is False


def test_read_only_plan_executes_without_confirmation(session):
    result = execute_plan(session, [
        {"tool": "calculator", "args": {"expression": "2 + 3"}},
        {"tool": "evidence", "args": {"source": "manual.pdf", "page": 3}},
    ])
    assert result["status"] == "ok"
    assert result["results"][0]["result"]["value"] == "5"
    evidence = result["results"][1]["result"]
    assert evidence["returned"] == 1
    assert evidence["data"][0]["section"] == "Warranty"


def test_research_requires_confirmation(session):
    result = execute_plan(session, [{
        "tool": "research", "args": {"query": "Wellington"}}])
    assert result["status"] == "confirmation_required"
    assert result["side_effects"][0]["tool"] == "research"
    assert result["results"] == []


def test_task_complete_updates_state(session):
    added = execute_plan(session, [{
        "tool": "task_add", "args": {"text": "ship"}}], confirm=True)
    task_id = added["results"][0]["result"]["id"]
    result = execute_plan(session, [{
        "tool": "task_complete", "args": {"id": task_id}}], confirm=True)
    assert result["status"] == "ok"
    assert result["results"][0]["result"]["completed"] is True
    assert session.human.data["tasks"][0]["status"] == "done"


def test_propose_plan_parses_fenced_json_and_validates():
    def provider(prompt: str) -> str:
        assert "task_add" in prompt
        return '```json\n{"steps": [{"tool": "time"}]}\n```'

    plan = propose_plan(provider, "what time is it?")
    assert plan == [{"tool": "time", "args": {}}]


def test_propose_plan_rejects_untrusted_plans():
    def unknown(prompt: str) -> str:
        return '{"steps": [{"tool": "shell", "args": {"cmd": "dir"}}]}'

    def extra(prompt: str) -> str:
        return '{"steps": [{"tool": "time"}], "confirm": true}'

    with pytest.raises(ToolPlanError):
        propose_plan(unknown, "run a command")
    with pytest.raises(ToolPlanError):
        propose_plan(extra, "what time is it?")


def test_propose_plan_does_not_execute_side_effects(session):
    def provider(prompt: str) -> str:
        return '{"steps": [{"tool": "task_add", "args": {"text": "buy milk"}}]}'

    plan = propose_plan(provider, "add a task")
    assert plan[0]["tool"] == "task_add"
    assert session.human.data["tasks"] == []


def test_planner_prompt_is_bounded_and_lists_tools():
    prompt = planner_prompt("add a task")
    assert "task_add" in prompt
    assert "Return only one JSON object" in prompt


def test_execute_plan_records_bounded_audit_trail(session):
    execute_plan(session, [{"tool": "time"}])
    runs = session.human.data["plan_runs"]
    assert runs[-1]["status"] == "ok"
    assert runs[-1]["tools"] == ["time"]
    assert runs[-1]["side_effects"] == []
    assert runs[-1]["confirm"] is False
    for _ in range(25):
        execute_plan(session, [{"tool": "time"}])
    assert len(session.human.data["plan_runs"]) == 20


def test_execute_plan_audit_records_confirmation_and_side_effects(session):
    result = execute_plan(
        session, [{"tool": "task_add", "args": {"text": "audit me"}}])
    assert result["status"] == "confirmation_required"
    run = session.human.data["plan_runs"][-1]
    assert run["status"] == "confirmation_required"
    assert run["side_effects"] == ["task_add"]
    assert session.human.data["tasks"] == []
    result = execute_plan(
        session, [{"tool": "task_add", "args": {"text": "audit me"}}],
        confirm=True)
    assert result["status"] == "ok"
    run = session.human.data["plan_runs"][-1]
    assert run["status"] == "ok"
    assert run["confirm"] is True
    assert session.human.data["tasks"]


def test_plan_audit_trail_persists(tmp_path):
    path = tmp_path / "memory.json"
    first = AgentSession("audit", path)
    execute_plan(first, [{"tool": "time"}])
    assert first.human.data["plan_runs"][-1]["status"] == "ok"
    second = AgentSession("audit", path)
    assert second.human.data["plan_runs"][-1]["tools"] == ["time"]



def test_completing_a_missing_task_is_an_error():
    from atomzero.tool_planner import execute_plan

    class Human:
        def __init__(self):
            self.data = {"tasks": []}

        def complete_task(self, tid):
            return False

    class Session:
        def __init__(self):
            self.human = Human()
            self.safety = None

    result = execute_plan(Session(), [
        {"tool": "task_complete", "args": {"id": 7}}], confirm=True)
    assert result["status"] == "error"


def test_search_docs_forwards_k_when_supported():
    from atomzero.tool_planner import execute_plan

    class Session:
        def __init__(self):
            self.calls = []

        def _search_docs(self, query, k=6):
            self.calls.append((query, k))
            return {"reply": "hits"}

    session = Session()
    execute_plan(session, [{"tool": "search_docs",
                            "args": {"query": "warranty", "k": 1}}])
    assert session.calls == [("warranty", 1)]


def test_non_string_keys_are_plan_errors():
    import pytest

    from atomzero.tool_planner import ToolPlanError, validate_plan

    with pytest.raises(ToolPlanError):
        validate_plan([{"tool": "time", "args": {1: 2}}])
    with pytest.raises(ToolPlanError):
        validate_plan([{1: 2, "tool": "time"}])


def test_the_plan_object_is_preferred_over_earlier_fragments():
    from atomzero.tool_planner import propose_plan

    payload = 'Call time() with {} then: {"steps": [{"tool": "time"}]}'
    assert propose_plan(lambda prompt: payload, "what time is it?") == [
        {"tool": "time", "args": {}}]


def test_a_plan_is_rejected_before_a_side_effect_when_a_later_step_cannot_run():
    from atomzero.tool_planner import execute_plan

    class Human:
        def __init__(self):
            self.data = {"tasks": []}

        def add_task(self, text):
            self.data["tasks"].append({"id": 1, "text": text})
            return 1

    class Session:
        def __init__(self):
            self.human = Human()
            self.docs = None
            self.safety = None

    session = Session()
    result = execute_plan(session, [
        {"tool": "task_add", "args": {"text": "buy milk"}},
        {"tool": "evidence", "args": {"source": "manual.pdf"}},
    ], confirm=True)
    assert result["status"] == "error"
    assert session.human.data["tasks"] == []


"""Hidden tests for tool_planner.execute_plan task_complete preflight."""

from atomzero.tool_planner import execute_plan


class _V226Human:
    def __init__(self, tasks=None, next_task=1):
        self.data = {"tasks": list(tasks or []), "next_task": next_task}

    def add_task(self, text):
        tid = int(self.data.get("next_task", 1))
        self.data["next_task"] = tid + 1
        self.data["tasks"].append(
            {"id": tid, "text": text, "status": "open"})
        return tid

    def complete_task(self, tid):
        for task in self.data["tasks"]:
            if int(task["id"]) == int(tid):
                task["status"] = "done"
                return True
        return False


class _V226Session:
    def __init__(self, tasks=None, next_task=1):
        self.human = _V226Human(tasks, next_task)
        self.docs = None
        self.safety = None


def test_add_then_missing_complete_leaves_no_task():
    session = _V226Session()
    result = execute_plan(session, [
        {"tool": "task_add", "args": {"text": "buy milk"}},
        {"tool": "task_complete", "args": {"id": 99}},
    ], confirm=True)
    assert result["status"] == "error"
    assert result["results"] == []
    assert session.human.data["tasks"] == []


def test_two_adds_then_missing_complete_leaves_no_tasks():
    session = _V226Session()
    result = execute_plan(session, [
        {"tool": "task_add", "args": {"text": "a"}},
        {"tool": "task_add", "args": {"text": "b"}},
        {"tool": "task_complete", "args": {"id": 99}},
    ], confirm=True)
    assert result["status"] == "error"
    assert result["results"] == []
    assert session.human.data["tasks"] == []


def test_existing_tasks_are_preserved_when_plan_is_rejected():
    existing = [{"id": 1, "text": "old", "status": "open"}]
    session = _V226Session(tasks=existing, next_task=2)
    result = execute_plan(session, [
        {"tool": "task_add", "args": {"text": "new"}},
        {"tool": "task_complete", "args": {"id": 99}},
    ], confirm=True)
    assert result["status"] == "error"
    assert result["results"] == []
    assert session.human.data["tasks"] == existing


def test_control_add_then_valid_complete_in_same_plan_still_works():
    session = _V226Session()
    result = execute_plan(session, [
        {"tool": "task_add", "args": {"text": "buy milk"}},
        {"tool": "task_complete", "args": {"id": 1}},
    ], confirm=True)
    assert result["status"] == "ok"
    assert session.human.data["tasks"] == [
        {"id": 1, "text": "buy milk", "status": "done"}]


def test_control_completing_existing_task_still_works():
    existing = [{"id": 3, "text": "old", "status": "open"}]
    session = _V226Session(tasks=existing, next_task=4)
    result = execute_plan(session, [
        {"tool": "task_complete", "args": {"id": 3}},
    ], confirm=True)
    assert result["status"] == "ok"
    assert session.human.data["tasks"][0]["status"] == "done"


def test_control_missing_complete_alone_is_error_without_mutation():
    session = _V226Session()
    result = execute_plan(session, [
        {"tool": "task_complete", "args": {"id": 7}},
    ], confirm=True)
    assert result["status"] == "error"
    assert session.human.data["tasks"] == []


def test_control_evidence_preflight_and_confirmation_unchanged():
    session = _V226Session()
    evidence = execute_plan(session, [
        {"tool": "task_add", "args": {"text": "buy milk"}},
        {"tool": "evidence", "args": {"source": "a.pdf"}},
    ], confirm=True)
    assert evidence["status"] == "error"
    assert session.human.data["tasks"] == []
    confirm = execute_plan(session, [
        {"tool": "task_add", "args": {"text": "buy milk"}},
    ])
    assert confirm["status"] == "confirmation_required"
    assert session.human.data["tasks"] == []
