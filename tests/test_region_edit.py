import pytest

from research.cava_function_agent import (
    apply_edit,
    parse_region_targets,
    region_source,
    shape_problems,
)

OLD = '''class C:
    def context(self, max_chars):
        text = "abcdef"
        if len(text) <= max_chars:
            return text
        return text[:max_chars] + "\\n[truncated]"
'''

NEW_BLOCK = '''marker = "\\n[truncated]"
if max_chars <= len(marker):
    return marker[:max_chars]
prefix = text[:max_chars - len(marker)]
return prefix.rsplit("\\n", 1)[0] + marker
'''


def test_parse_region_targets():
    assert parse_region_targets(["m.py:C.context:last_return"]) == [
        ("m.py", "C", "context", "last_return")]
    assert parse_region_targets(["m.py:f:stmt:2"]) == [
        ("m.py", "", "f", "stmt:2")]


def test_region_source_find_targets_nested_statement():
    source = '''class C:
    def verify(self):
        for entry in rows:
            item = dict(entry)
            item["status"] = "ok"
        return rows
'''
    assert region_source(source, "C", "verify", "find:item = dict(entry)") == (
        "item = dict(entry)")


def test_region_source_find_falls_back_after_edit_changes_line():
    source = '''class C:
    def convert(self):
        values = {key: json.loads(json.dumps(value))
                  for key, value in payload.items()}
        return values
'''
    selected = region_source(
        source, "C", "convert", "find:values = {key: value")
    assert selected.startswith("values = {key: json.loads")


def test_region_source_selects_last_return():
    source = region_source(OLD, "C", "context", "last_return")
    assert source.startswith("return text[:max_chars]")


def test_region_source_find_last_and_find_nth_select_matching_statement():
    source = '''class C:
    def run(self):
        x = 1
        x = 2
        x = 3
'''
    assert region_source(source, "C", "run", "find:x =").strip() == "x = 1"
    assert region_source(source, "C", "run", "find_last:x =").strip() == "x = 3"
    assert region_source(source, "C", "run", "find_nth:2:x =").strip() == "x = 2"


def test_region_source_find_nth_rejects_bad_indexes():
    source = '''class C:
    def run(self):
        x = 1
        x = 2
'''
    with pytest.raises(ValueError):
        region_source(source, "C", "run", "find_nth:3:x =")
    with pytest.raises(ValueError):
        region_source(source, "C", "run", "find_nth:0:x =")
    with pytest.raises(ValueError):
        region_source(source, "C", "run", "find_nth:x =")


def test_parse_region_targets_keeps_colons_in_nth_selector():
    assert parse_region_targets(
        ["m.py:C.run:find_nth:2:self._save()"]) == [
        ("m.py", "C", "run", "find_nth:2:self._save()")]


def test_replace_region_preserves_class_and_compiles(tmp_path):
    (tmp_path / "m.py").write_text(OLD, encoding="utf-8")
    new_text = apply_edit(
        tmp_path, "replace_region", "m.py", "context", "C",
        "```python\n" + NEW_BLOCK + "```", selector="last_return")
    assert "class C:" in new_text
    assert "marker = " in new_text
    compile(new_text, "m.py", "exec")


def test_region_full_function_is_rejected_without_touching_file(tmp_path):
    target = tmp_path / "m.py"
    target.write_text(OLD, encoding="utf-8")
    block = '''```python
def context(self, max_chars):
    if max_chars <= 0:
        return ""
    return "x"
```'''
    with pytest.raises(ValueError) as info:
        apply_edit(tmp_path, "replace_region", "m.py", "context", "C",
                   block, selector="last_return")
    assert "region" in str(info.value).lower() or \
        "statement" in str(info.value).lower()
    assert target.read_text(encoding="utf-8") == OLD


def test_region_prompt_forbids_full_def():
    from research.cava_function_agent import build_prompt

    prompt = build_prompt(
        "replace_region", "m.py", "context", "C", "issue", "plan",
        "tests", "if kind:\n    pass", "error", selector="stmt:24")
    assert "ONLY the replacement statements" in prompt
    assert "region stmt:24" in prompt


def test_shape_ignores_nested_helper_returns():
    old = '''def f(x):
    def helper(y):
        if not y:
            return
        return y
    if not x:
        return 0
    return 1
'''
    new = '''def f(x):
    if not x:
        return 0
    return 1
'''
    assert shape_problems(old, new, "f") == []


def test_region_stmt_skips_leading_docstring():
    source = '''def f(x):
    """Docs."""
    first = x
    return first
'''
    assert region_source(source, "", "f", "stmt:1").strip() == "first = x"
    assert region_source(source, "", "f", "stmt:2").strip() == "return first"

def test_region_source_reanchors_annotated_assignment_target():
    source = """class C:
    def view(self):
        find:matches = json.loads("{}")
        return {}
"""
    region = region_source(source, "C", "view",
                           "find:matches = sort_tasks(")
    assert region.startswith("find:matches")

def test_replace_region_preserve_rejects_block_missing_region_token(tmp_path):
    target = tmp_path / "m.py"
    source = '''def age(record):
    raw = str(record.get("valid_from") or "")
    try:
        then = parse_stamp(raw)
    except ValueError:
        return 0.0
    return then
'''
    target.write_text(source, encoding="utf-8")
    with pytest.raises(ValueError) as info:
        apply_edit(
            tmp_path, "replace_region", "m.py", "age", "",
            "```python\nthen = parse_stamp(task['valid_from'])\n```",
            selector="find:then = parse_stamp(raw)",
            preserve=("then", "raw"))
    assert "preserved region token" in str(info.value)
    assert target.read_text(encoding="utf-8") == source
    new_text = apply_edit(
        tmp_path, "replace_region", "m.py", "age", "",
        "```python\nthen = parse_stamp(raw.strip())\n```",
        selector="find:then = parse_stamp(raw)",
        preserve=("then", "raw"))
    assert "parse_stamp(raw.strip())" in new_text


def test_region_prompt_context_includes_imports_region_and_function():
    from research.cava_function_agent import region_prompt_context
    source = '''import json

def f(record):
    raw = str(record.get("x") or "")
    return raw.strip()
'''
    context = region_prompt_context(
        source, "", "f", 'find:return raw.strip()')
    assert "import json" in context
    assert "Selected region to replace:" in context
    assert "return raw.strip()" in context
    assert "Target function context:" in context
    assert 'raw = str(record.get("x") or "")' in context


def test_region_prompt_allows_local_imports_and_lists_preserved_names():
    from research.cava_function_agent import build_prompt
    prompt = build_prompt(
        "replace_region", "m.py", "f", "", "issue", "plan",
        "tests", "Selected region to replace:\nreturn raw",
        "error", selector="find:return raw",
        preserve=("raw", "cutoff"))
    assert "local import statement" in prompt
    assert "Preserve and reuse these existing identifiers" in prompt
    assert "raw, cutoff" in prompt


def test_referenced_module_helpers_includes_helper_named_in_contract():
    from research.cava_function_agent import referenced_module_helpers
    source = '''import datetime

def _format_timestamp(now) -> str:
    return str(now)

def summarize_growth(ledger):
    return max(ledger, key=lambda row: row["at"])
'''
    helpers = referenced_module_helpers(
        source, "summarize_growth",
        "report last_at using _format_timestamp semantics")
    assert "def _format_timestamp" in helpers
    assert "def summarize_growth" not in helpers
    assert "format" not in helpers.replace("_format_timestamp", "")
    assert referenced_module_helpers(
        source, "summarize_growth", "unrelated text") == ""
    assert referenced_module_helpers(
        source, "summarize_growth", "use _format_timestamp",
        existing=helpers) == ""


def test_region_prompt_adds_repair_hint_for_full_function_error():
    from research.cava_function_agent import build_prompt
    prompt = build_prompt(
        "replace_region", "m.py", "summarize_growth", "", "issue", "plan",
        "tests", "Selected region to replace:\nif x > y:\n    last = x",
        "ValueError: region block must contain statements, not a full "
        "function/class", selector="find:if x > y:", preserve=("x", "y"))
    assert "Repair hint" in prompt
    assert "no `def`, no `class`, and no helper definitions" in prompt
    assert "define helper functions" in prompt


def test_prompts_require_inline_parse_fallback_without_helper_def():
    from research.cava_function_agent import build_prompt
    prompt = build_prompt(
        "replace_region", "m.py", "f", "", "issue", "plan", "tests",
        "Selected region to replace:\nreturn raw", "error",
        selector="find:return raw", preserve=("raw",),
        previous="try:\n    return parse(raw)\nexcept ValueError:\n    return None",
        previous_rejected=False)
    flat = " ".join(prompt.split())
    assert "catch ValueError and TypeError inside the replacement statements" in flat
    assert "never emit a helper def for parsing" in flat
    assert "When parsing values, catch ValueError and TypeError" in prompt
    assert "If parsing can fail on invalid input, catch ValueError and TypeError" in prompt
    assert "Initialize each variable inside the block" in flat


def test_region_prompt_adds_unbound_local_hint():
    from research.cava_function_agent import build_prompt
    prompt = build_prompt(
        "replace_region", "m.py", "f", "", "issue", "plan", "tests",
        "Selected region to replace:\nwhile i < n:\n    i += 1",
        "UnboundLocalError: cannot access local variable 'quote'",
        selector="find:while i < n:", preserve=("i", "n"),
        previous="while i < n:\n    if quote:\n        i += 1",
        previous_rejected=False)
    flat = " ".join(prompt.split())
    assert "read a local variable before assigning it" in flat
    assert "Initialize every new variable before the loop" in flat


def test_region_prompt_adds_preserved_token_hint():
    from research.cava_function_agent import build_prompt
    prompt = build_prompt(
        "replace_region", "m.py", "f", "", "issue", "plan", "tests",
        "Selected region to replace:\nstamp = now.strftime(fmt)",
        "ValueError: collateral change: preserved region token missing: time",
        selector="find:stamp = now.strftime(fmt)",
        preserve=("stamp", "now", "time"),
        previous="stamp = now.strftime(fmt)")
    flat = " ".join(prompt.split())
    assert "removed an identifier" in flat
    assert "original fallback branch" in flat
    assert "drop existing identifiers or branches" in flat


def test_region_prompt_adds_isfinite_hint():
    from research.cava_function_agent import build_prompt
    prompt = build_prompt(
        "replace_region", "m.py", "f", "", "issue", "plan", "tests",
        "Selected region to replace:\nif value < 0:\n    return None",
        "AttributeError: 'float' object has no attribute 'isfinite'",
        selector="find:if value < 0:", preserve=("value",),
        previous="if not value.isfinite():\n    return None",
        previous_rejected=False)
    flat = " ".join(prompt.split())
    assert "Python floats have no isfinite method" in flat
    assert "math.isfinite(value)" in flat


def test_region_prompt_adds_empty_block_hint():
    from research.cava_function_agent import build_prompt
    prompt = build_prompt(
        "replace_region", "m.py", "f", "", "issue", "plan", "tests",
        "Selected region to replace:\nif value < 0:\n    return None",
        "ValueError: empty region block",
        selector="find:if value < 0:", preserve=("value",),
        previous="```python\n```", previous_rejected=False)
    flat = " ".join(prompt.split())
    assert "no code statements" in flat
    assert "one ```python fenced block" in flat
    assert "do not repeat the prompt text" in flat


def test_region_lines_selector_supports_repair_reanchoring(tmp_path):
    from research.cava_function_agent import region_line_span, region_source
    source = (
        "def f(x):\n"
        "    if x > 0:\n"
        "        return 1\n"
        "    return 0\n")
    target = tmp_path / "m.py"
    target.write_text(source, encoding="utf-8")
    assert region_line_span(source, "", "f", "find:if x > 0:") == (2, 3)
    new_text = apply_edit(
        tmp_path, "replace_region", "m.py", "f", "",
        "```python\nif x > 1:\n    return 1\n```",
        selector="find:if x > 0:")
    assert region_line_span(new_text, "", "f", "lines:2:3") == (2, 3)
    second = apply_edit(
        tmp_path, "replace_region", "m.py", "f", "",
        "```python\nif x > 2:\n    return 2\n```",
        selector="lines:2:3")
    assert "if x > 2" in region_source(second, "", "f", "lines:2:3")
    assert "x > 2" in target.read_text(encoding="utf-8")


def test_target_graph_source_and_previous_status_label():
    from research.cava_function_agent import (
        build_prompt, target_graph_source)
    source = (
        "def helper(x):\n"
        "    return x\n\n"
        "def target(x):\n"
        "    if x:\n"
        "        return 1\n"
        "    return 0\n")
    graph = target_graph_source(source, "target")
    assert "def target" in graph
    assert "def helper" not in graph
    prompt = build_prompt(
        "replace_region", "m.py", "target", "", "issue", "plan",
        "tests", "Selected region to replace:\nif x:\n    return 1",
        "error", previous="prev block", selector="lines:5:6",
        previous_rejected=False)
    assert "Previous applied body" in prompt
    assert "Previous rejected body" not in prompt
    assert "previous edit was applied but tests still fail" in prompt
    assert "do not add" in prompt
    assert "no helper definitions" in prompt


def test_prompt_keeps_full_hidden_tests_up_to_3000_chars():
    from research.cava_function_agent import build_prompt
    tail = "assert archive.keep_preview(1) == ['old.md']"
    test_text = ("x" * 2662) + "\n" + tail
    prompt = build_prompt(
        "replace_region", "m.py", "f", "", "issue", "plan",
        test_text, "Selected region to replace:\nif x:\n    return 1",
        "error", selector="lines:2:3")
    assert tail in prompt


def test_prompt_block_caps_keep_repair_prompt_compact():
    from research.cava_function_agent import build_prompt
    prompt = build_prompt(
        "replace_region", "m.py", "f", "", "i" * 10000, "p" * 10000,
        "t" * 10000, "f" * 10000,
        "assert " + "e" * 10000, previous="r" * 10000,
        helper_source="h" * 10000, graph_context="g" * 10000,
        selector="lines:2:3", extra_contract="c" * 10000)
    assert len(prompt) < 21000
