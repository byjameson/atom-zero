from research.task_graph import (
    build_graph,
    code_regions,
    extract_assertions,
    extract_requirements,
)

ISSUE = """- The returned string must never exceed max_chars.
- Keep the [truncated] marker when the text is cut.
- For limits smaller than the marker, return a prefix of the marker.
"""

TEST = """def test_context_respects_limit():
    out = memory.context("s", max_chars=10)
    assert len(out) <= 10
    assert out
"""

SOURCE = '''def context(self, session_id, max_chars=4000):
    if len(text) <= max_chars:
        return text
    return text[:max_chars] + "\\n[truncated]"
'''


def test_extract_requirements_and_assertions():
    requirements = extract_requirements(ISSUE)
    assertions = extract_assertions(TEST)
    assert len(requirements) == 3
    assert any("max_chars" in item for item in requirements)
    assert len(assertions) == 2
    assert "len(out)" in assertions[0]


def test_code_regions_are_top_level_statements():
    regions = code_regions(SOURCE)
    assert [region["kind"] for region in regions] == ["If", "Return"]
    assert regions[0]["line"] == 2
    assert "max_chars" in regions[0]["text"]


def test_graph_links_and_context():
    graph = build_graph(ISSUE, TEST, SOURCE)
    assert graph["requirements"] and graph["assertions"]
    assert graph["regions"]
    assert any(edge["kind"] == "requirement_assertion"
               for edge in graph["edges"])
    context = graph["context"]
    assert "TASK GRAPH" in context
    assert "R1" in context
    assert "A1" in context
    assert "max_chars" in context


def test_graph_empty_inputs_are_safe():
    graph = build_graph("", "", "")
    assert graph["requirements"] == []
    assert graph["assertions"] == []
    assert graph["regions"] == []
    assert graph["context"].startswith("TASK GRAPH")


def test_graph_requires_are_rendered():
    graph = build_graph(ISSUE, TEST, SOURCE,
                        requires=("json.loads",), require_new=("rowid DESC",))
    assert "Required calls: json.loads" in graph["context"]
    assert "Required new text: rowid DESC" in graph["context"]
