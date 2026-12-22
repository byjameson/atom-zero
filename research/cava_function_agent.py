"""Cava function agent: constrained plan + per-function rewrite.

The free-form tool loop is replaced by a deterministic plan:

1. run the tests once and localize the failing functions;
2. ask the model for one short plan;
3. for each explicit target (replace / add / add-method), ask for one complete
   function or method and apply it;
4. run the tests; on failure ask for corrected versions and retry (bounded).

Targets are supplied by the task metadata, not guessed by the model. Tests
decide success.

Usage:
  python research/cava_function_agent.py \
    --workspace tmp/scratch --issue tmp/scratch/issue.md \
    --test-cmd "python -m pytest tests/test_x.py -q" \
    --replace src/mod.py:parse --add src/mod.py:extra \
    --add-method src/mod.py:Thing.peek --out tmp/scratch/trace.json
"""
from __future__ import annotations

import argparse
import ast
import importlib.util
import json
import os
import re
import shlex
import sys
import textwrap
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def _safe_print(text: str) -> None:
    """Print without failing on consoles whose encoding lacks a character."""
    try:
        print(text)
    except UnicodeEncodeError:
        print(text.encode("ascii", "backslashreplace").decode("ascii"))
for path in (ROOT, ROOT / "src"):
    if str(path) not in sys.path:
        sys.path.insert(0, str(path))

from atomzero import sandbox  # noqa: E402

from research.task_graph import build_graph  # noqa: E402

SYSTEM = """You are a senior Python engineer. Reply with exactly one
```python fenced block containing the complete requested function or method.
No prose, no shell commands, no tests, no import lines."""

REGION_SYSTEM = """You are a senior Python engineer. Reply with exactly one
```python fenced block containing ONLY the replacement statements for the
selected code region. Do NOT return a function or class definition and do NOT
define helper functions; reuse module-level helpers shown in the prompt. No
prose, no shell commands, no tests. You may include a local import statement
inside the block only when it is needed and not already available. When the
issue requires an invalid or missing-value fallback, catch ValueError and
TypeError inside the replacement statements and return the exact fallback value;
never emit a helper def for parsing. Initialize each variable inside the block
before use; never read a variable before its first assignment."""

PLAN_PROMPT = """You are planning one repository change. Read the issue, the
failing tests and the current code, then answer with 2-4 short sentences: what
must change, which function(s) or method(s) implement it, and the key edge
cases. Do not write code."""

CONTRACT = """Exact contract:
- Follow the issue literally; keep names, return types, comparison rules and
  sort keys exactly as written.
- If the issue names an existing helper or validator, call it instead of
  reimplementing it.
- Do not lowercase, trim or otherwise normalize values unless the issue says
  so.
- When parsing values, catch ValueError and TypeError and return the exact
  invalid/missing fallback from the issue; let invalid inputs raise only when
  the issue requires raising.
- Use only existing module imports or the Python standard library; do not add
  third-party imports unless the issue explicitly requires them."""

REWRITE_PROMPT = """{system}

Action: {action} `{name}` in `{path}`{class_part}.

Plan:
<plan>
{plan}
</plan>

Issue:
<issue>
{issue}
</issue>

{graph_block}
{helper_block}
Failing tests:
<tests>
{test_text}
</tests>

Current file:
<file>
{file_text}
</file>

Last test output:
<error>
{error}
</error>

{previous_block}
{repair_hint}
{contract}

{signature_rule}

Your new body must differ from the current one and must satisfy every failing
assertion above. Re-read each assertion before answering.

Return exactly one ```python fenced block with the complete {kind} and no
other text."""

MAX_NEW = 2048
TIMEOUT = 120
MODEL_ATTEMPTS = 1
MODEL_TIMEOUT = float(os.environ.get("ATOMZERO_MODEL_TIMEOUT", "240"))


def model(prompt: str, url: str, max_new: int = MAX_NEW,
          temperature: float = 0.0) -> str:
    import httpx

    last: Exception | None = None
    for attempt in range(MODEL_ATTEMPTS):
        try:
            response = httpx.post(
                url, json={"prompt": prompt, "max_new": max_new,
                           "temperature": temperature},
                timeout=MODEL_TIMEOUT)
            response.raise_for_status()
            return response.json()["text"]
        except (httpx.HTTPError, KeyError) as exc:
            last = exc
            if attempt < MODEL_ATTEMPTS - 1:
                time.sleep(min(30, 5 * (attempt + 1)))
    raise RuntimeError(f"model request failed: {last}")


def functions_in(text: str) -> list[dict]:
    tree = ast.parse(text)
    return [{"name": node.name, "node": node,
             "lineno": node.lineno, "end": node.end_lineno}
            for node in tree.body if isinstance(node, ast.FunctionDef)]


def classes_in(text: str) -> list[dict]:
    tree = ast.parse(text)
    return [{"name": node.name, "node": node,
             "lineno": node.lineno, "end": node.end_lineno}
            for node in tree.body if isinstance(node, ast.ClassDef)]


def methods_in(text: str) -> list[dict]:
    out = []
    for cls in classes_in(text):
        for node in cls["node"].body:
            if isinstance(node, ast.FunctionDef):
                out.append({"class": cls["name"], "name": node.name,
                            "node": node, "lineno": node.lineno,
                            "end": node.end_lineno})
    return out


def test_body(test_text: str, test_name: str) -> str:
    try:
        tree = ast.parse(test_text)
    except SyntaxError:
        return ""
    for node in ast.walk(tree):
        if isinstance(node, ast.FunctionDef) and node.name == test_name:
            return ast.get_source_segment(test_text, node) or ""
    return ""


def localize(files: list[str], contents: dict[str, str],
             failing: list[str], trace: list[tuple[str, int]]
             ) -> list[tuple[str, dict, str]]:
    """Return candidate (path, function, file_text) from the failure trace."""
    sources = [path for path in files
               if path.endswith(".py") and "tests/" not in path
               and not path.endswith("conftest.py") and path in contents]
    funcs: dict[tuple[str, str], dict] = {}
    for path in sources:
        try:
            for func in functions_in(contents[path]):
                funcs[(path, func["name"])] = func
        except SyntaxError:
            continue
    primary = None
    for node in failing:
        test_file, _, raw_name = node.partition("::")
        test_name = raw_name.split("[")[0]
        test_text = contents.get(test_file, "")
        stem = test_name[5:] if test_name.startswith("test_") else test_name
        exact = [(p, n) for p, n in funcs if n == stem]
        pool = exact or [(p, n) for p, n in funcs
                         if len(n) >= 4 and n in stem]
        if pool:
            primary = max(pool, key=lambda item: len(item[1]))
            break
        body = test_body(test_text, test_name)
        calls = set(re.findall(r"\b([a-z_][a-z0-9_]*)\s*\(", body))
        called = [(p, n) for p, n in funcs if n in calls]
        if called:
            primary = called[0]
            break
    if primary is None:
        for path, line in trace:
            if path not in contents:
                continue
            try:
                matches = [f for f in functions_in(contents[path])
                           if f["lineno"] <= line <= f["end"]]
            except SyntaxError:
                continue
            if matches:
                primary = (path, matches[-1]["name"])
                break
    if primary is None:
        return []
    ordered = [primary]
    path0, _ = primary
    source0 = ast.get_source_segment(
        contents[path0], funcs[primary]["node"]) or ""
    for call in re.findall(r"\b([a-z_][a-z0-9_]*)\s*\(", source0):
        for key in funcs:
            if key[1] == call and key not in ordered:
                ordered.append(key)
    return [(p, funcs[(p, n)], contents[p])
            for p, n in ordered if (p, n) in funcs]


def helper_context(text: str, requires: tuple[str, ...]) -> str:
    """Return the source of required helpers defined in the same file."""
    try:
        tree = ast.parse(text)
    except SyntaxError:
        return ""
    names = {item.split("(", 1)[0].strip() for item in requires}
    chunks = []
    for node in tree.body:
        if isinstance(node, ast.FunctionDef) and node.name in names:
            source = ast.get_source_segment(text, node)
            if source:
                chunks.append(source[:4000])
    return "\n\n".join(chunks)


def module_imports(text: str) -> str:
    """Return top-level import lines so region prompts know available names."""
    try:
        tree = ast.parse(text)
    except SyntaxError:
        return ""
    lines = []
    for node in tree.body:
        if isinstance(node, (ast.Import, ast.ImportFrom)):
            source = ast.get_source_segment(text, node)
            if source:
                lines.append(source)
    return "\n".join(lines)


def combined_helper_source(text: str, contents: dict[str, str],
                           helper_targets: dict[str, list[str]],
                           requires: tuple[str, ...]) -> str:
    """Combine ``--require`` helpers and explicit ``--helper`` sources."""
    chunks = []
    base = helper_context(text, requires)
    if base:
        chunks.append(base)
    for path, names in helper_targets.items():
        helper_text = contents.get(path, "")
        for name in names:
            source = function_source(helper_text, name)
            if source and source not in chunks:
                chunks.append(source[:4000])
    return "\n\n".join(chunks)


def referenced_module_helpers(text: str, name: str, *cues: str,
                              existing: str = "") -> str:
    """Return top-level helpers in the module named by issue/contract/region.

    Region prompts intentionally show only the target function and imports, so
    a helper named in the task contract (for example ``_format_timestamp``)
    would otherwise be invisible and the model often re-implements it as a
    forbidden nested ``def``. Including the existing helper source lets the
    model call it directly.
    """
    try:
        tree = ast.parse(text)
    except SyntaxError:
        return ""
    haystack = "\n".join(cues)
    if not haystack.strip():
        return ""
    chunks = []
    for node in tree.body:
        if not isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
            continue
        if node.name == name or not _has_token(haystack, node.name):
            continue
        source = ast.get_source_segment(text, node)
        if not source or source in existing or source in chunks:
            continue
        chunks.append(source[:4000])
    return "\n\n".join(chunks)


def focus_code(text: str, name: str, class_name: str = "") -> str:
    """Return imports plus only the target function/class from a file."""
    try:
        tree = ast.parse(text)
    except SyntaxError:
        return text[:4000]
    imports = [ast.get_source_segment(text, node)
               for node in tree.body
               if isinstance(node, (ast.Import, ast.ImportFrom))]
    imports = [item for item in imports if item]
    if class_name:
        for node in tree.body:
            if isinstance(node, ast.ClassDef) and node.name == class_name:
                for child in node.body:
                    if (isinstance(child, ast.FunctionDef)
                            and child.name == name):
                        source = ast.get_source_segment(text, child)
                        if source:
                            return "\n".join(imports + [source])
                source = ast.get_source_segment(text, node)
                if source:
                    return "\n".join(imports + [source])
    for node in tree.body:
        if isinstance(node, ast.FunctionDef) and node.name == name:
            source = ast.get_source_segment(text, node)
            if source:
                return "\n".join(imports + [source])
    tail = text[-2500:] if len(text) > 2500 else text
    return "\n".join(imports) + "\n" + tail


def _normalize_nested_fence(raw: str) -> str:
    """Remove an empty outer fence around an inner fenced block."""
    text = str(raw).strip()
    return re.sub(
        r"^```(?:python|py)?\s*```(?:python|py)?\s*", "```python\n", text,
        count=1, flags=re.IGNORECASE)


def extract_function(raw: str, name: str) -> tuple[str, list[str]]:
    """Return the requested function source and any imports around it."""
    raw = _normalize_nested_fence(raw)
    blocks = re.findall(r"```(?:python|py)?\s*\n?(.*?)```", raw,
                        re.DOTALL | re.IGNORECASE)
    candidates = blocks or ([str(raw).strip()]
                            if str(raw).strip().startswith(("def ", "async def "))
                            else [])
    chosen = ""
    for candidate in candidates:
        candidate = str(candidate).replace("\ufeff", "").strip()
        try:
            tree = ast.parse(candidate)
        except SyntaxError:
            continue
        if any(isinstance(node, ast.FunctionDef) and node.name == name
               for node in tree.body):
            chosen = candidate
            break
    if not chosen:
        index = str(raw).find(f"def {name}")
        if index < 0:
            raise ValueError("no fenced block with the requested function")
        lines = str(raw)[index:].replace("\ufeff", "").splitlines()
        while lines:
            candidate = "\n".join(lines).strip()
            try:
                tree = ast.parse(candidate)
            except SyntaxError:
                lines.pop()
                continue
            if any(isinstance(node, ast.FunctionDef) and node.name == name
                   for node in tree.body):
                chosen = candidate
                break
            lines.pop()
        if not chosen:
            raise ValueError("no fenced block with the requested function")
    chosen = chosen.replace("\ufeff", "").strip()
    tree = ast.parse(chosen)
    nodes = [node for node in tree.body
             if isinstance(node, ast.FunctionDef) and node.name == name]
    if len(nodes) != 1:
        raise ValueError("block must contain exactly the requested function")
    source = ast.get_source_segment(chosen, nodes[0])
    if not source:
        raise ValueError(f"cannot extract {name}")
    imports = [ast.get_source_segment(chosen, node)
               for node in tree.body
               if isinstance(node, (ast.Import, ast.ImportFrom))]
    return source, [item for item in imports if item]


def _import_insert_index(lines: list[str]) -> int:
    index = 0
    while index < len(lines) and lines[index].startswith("#"):
        index += 1
    probe = index
    while probe < len(lines) and not lines[probe].strip():
        probe += 1
    if probe < len(lines) and lines[probe].lstrip().startswith(('"""', "'''")):
        quote = lines[probe].lstrip()[:3]
        if lines[probe].count(quote) >= 2:
            index = probe + 1
        else:
            cursor = probe + 1
            while cursor < len(lines):
                if quote in lines[cursor]:
                    index = cursor + 1
                    break
                cursor += 1
    while index < len(lines):
        stripped = lines[index].strip()
        if stripped.startswith("from __future__") or not stripped:
            index += 1
        else:
            break
    return index


def _import_is_safe(line: str, text: str) -> bool:
    try:
        node = ast.parse(line).body[0]
    except SyntaxError:
        return False
    names = []
    if isinstance(node, ast.ImportFrom):
        module = node.module or ""
        if module == "__future__":
            return True
        try:
            if importlib.util.find_spec(module) is None:
                return False
        except (ImportError, ModuleNotFoundError, ValueError):
            return False
        names = [alias.name.split(".")[0] for alias in node.names]
    elif isinstance(node, ast.Import):
        for alias in node.names:
            try:
                if importlib.util.find_spec(alias.name.split(".")[0]) is None:
                    return False
            except (ImportError, ModuleNotFoundError, ValueError):
                return False
        return True
    else:
        return False
    for name in names:
        if re.search(rf"^(?:def|class)\s+{re.escape(name)}\b", text, re.M):
            return False
    return True


def apply_imports(text: str, imports: list[str]) -> str:
    lines = text.splitlines(True)
    index = _import_insert_index(lines)
    for item in imports:
        line = item.strip()
        if not line or line in text:
            continue
        if line.startswith("from __future__") and "from __future__" in text:
            continue
        if not _import_is_safe(line, text):
            continue
        lines.insert(index, line + "\n")
        index += 1
        text = "".join(lines)
    return "".join(lines)


def _replace_lines(text: str, start: int, end: int, block: str) -> str:
    lines = text.splitlines(True)
    replacement = block.splitlines(True)
    if replacement and not replacement[-1].endswith("\n"):
        replacement[-1] += "\n"
    lines[start - 1:end] = replacement
    new_text = "".join(lines)
    ast.parse(new_text)
    return new_text


def replace_function(text: str, name: str, block: str) -> str:
    existing = {f["name"]: f for f in functions_in(text)}
    if name not in existing:
        raise ValueError(f"function not found: {name}")
    code, imports = extract_function(block, name)
    old = existing[name]
    node = next(node for node in ast.parse(code).body
                if isinstance(node, ast.FunctionDef) and node.name == name)
    if [a.arg for a in old["node"].args.args] != \
            [a.arg for a in node.args.args]:
        raise ValueError("signature changed")
    if ast.dump(old["node"], include_attributes=False) == \
            ast.dump(node, include_attributes=False):
        new_text = apply_imports(text, imports)
        if new_text == text:
            raise ValueError("function body unchanged")
        ast.parse(new_text)
        return new_text
    new_text = _replace_lines(text, old["lineno"], old["end"], code)
    return apply_imports(new_text, imports)


def add_function(text: str, name: str, block: str) -> str:
    code, imports = extract_function(block, name)
    if any(f["name"] == name for f in functions_in(text)):
        return replace_function(text, name, block)
    new_text = apply_imports(text.rstrip() + "\n\n" + code + "\n", imports)
    ast.parse(new_text)
    return new_text


def add_method(text: str, class_name: str, name: str, block: str) -> str:
    code, imports = extract_function(block, name)
    indented = "\n".join(
        ("    " + line) if line.strip() else line
        for line in code.splitlines())
    classes = {c["name"]: c for c in classes_in(text)}
    if class_name not in classes:
        raise ValueError(f"class not found: {class_name}")
    methods = {m["name"]: m for m in methods_in(text)
               if m["class"] == class_name}
    if name in methods:
        old = methods[name]
        lines = text.splitlines(True)
        replacement = (indented + "\n").splitlines(True)
        lines[old["lineno"] - 1:old["end"]] = replacement
        new_text = "".join(lines)
    else:
        lines = text.splitlines(True)
        insert_at = classes[class_name]["end"]
        lines[insert_at:insert_at] = ["\n"] + (indented + "\n").splitlines(True)
        new_text = "".join(lines)
    new_text = apply_imports(new_text, imports)
    ast.parse(new_text)
    return new_text


def run_tests(workspace: Path, command: str) -> dict:
    result = sandbox.run_tests(
        workspace, command=shlex.split(command, posix=(os.name != "nt")),
        timeout=TIMEOUT)
    passed = result["returncode"] == 0
    output = (result.get("stdout_tail", "")
              + result.get("stderr_tail", ""))[-4000:]
    return {"passed": passed, "output": output,
            "tests_passed": result.get("tests_passed", 0),
            "tests_failed": result.get("tests_failed", 0)}


def focused_test_text(workspace: Path, command: str,
                      output: str = "") -> str:
    """Prefer the test files named by the task command or failure output."""
    seen: list[str] = []
    for text in (command, output):
        for match in re.findall(r"tests[\\/][A-Za-z0-9_./-]+\.py", text):
            rel = match.replace("\\", "/")
            if rel not in seen:
                seen.append(rel)
    chunks = []
    for rel in seen:
        path = workspace / rel
        if path.is_file():
            chunks.append(path.read_text(encoding="utf-8-sig"))
    if not chunks:
        for path in sorted(workspace.rglob("tests/test_*.py")):
            chunks.append(path.read_text(encoding="utf-8-sig"))
    return "\n\n".join(chunks)[:6000]


def read_py(workspace: Path) -> tuple[list[str], dict[str, str]]:
    files = []
    contents = {}
    for path in sorted(workspace.rglob("*.py")):
        rel = path.relative_to(workspace).as_posix()
        if any(part in {".git", "__pycache__"} for part in Path(rel).parts):
            continue
        files.append(rel)
        try:
            contents[rel] = path.read_text(encoding="utf-8-sig")
        except OSError:
            pass
    return files, contents


def parse_targets(values: list[str]) -> list[tuple[str, str]]:
    out = []
    for value in values:
        path, _, name = value.partition(":")
        if not path or not name:
            raise SystemExit(f"bad target: {value}")
        out.append((path, name))
    return out


def parse_method_targets(values: list[str]) -> list[tuple[str, str, str]]:
    out = []
    for value in values:
        path, _, rest = value.partition(":")
        cls, _, name = rest.partition(".")
        if not path or not cls or not name:
            raise SystemExit(f"bad method target: {value}")
        out.append((path, cls, name))
    return out


def parse_region_targets(values: list[str]) -> list[tuple[str, str, str, str]]:
    out = []
    for value in values:
        path, _, rest = value.partition(":")
        target, _, selector = rest.partition(":")
        if not path or not target or not selector:
            raise SystemExit(f"bad region target: {value}")
        if "." in target:
            class_name, name = target.split(".", 1)
        else:
            class_name, name = "", target
        out.append((path, class_name, name, selector))
    return out


def _shift_pending_line_selectors(edits, current, path, old_end, delta):
    """Rebase line-number selectors of later pending edits after line drift."""
    if not delta:
        return
    for other in edits:
        if other is current or other.get("path") != path:
            continue
        if other.get("action") != "replace_region":
            continue
        selector = str(other.get("selector", ""))
        if not selector.startswith("lines:"):
            continue
        parts = selector.split(":")
        if len(parts) != 3:
            continue
        try:
            start = int(parts[1])
            end = int(parts[2])
        except ValueError:
            continue
        if start > old_end:
            other["selector"] = f"lines:{start + delta}:{end + delta}"


def parse_helper_targets(values: list[str]) -> dict[str, list[str]]:
    """Parse ``path:function`` helper specs into a path -> names map."""
    out: dict[str, list[str]] = {}
    for value in values:
        path, _, name = value.partition(":")
        if not path or not name:
            raise SystemExit(f"bad helper target: {value}")
        out.setdefault(path, []).append(name)
    return out


def _region_statement(text: str, class_name: str, name: str, selector: str):
    node = _function_node(text, name, class_name)
    if node is None:
        raise ValueError(f"function not found: {name}")
    body = node.body
    if selector == "last_return":
        matches = [stmt for stmt in body if isinstance(stmt, ast.Return)]
        if not matches:
            raise ValueError(f"no return statement in {name}")
        return matches[-1]
    kind, _, raw_index = selector.partition(":")
    if kind in ("find", "find_last", "find_nth"):
        index = None
        if kind == "find":
            needle = selector.split(":", 1)[1].strip()
        elif kind == "find_last":
            needle = selector.split(":", 1)[1].strip()
        else:
            rest = selector.split(":", 1)[1]
            raw_number, sep, needle = rest.partition(":")
            needle = needle.strip()
            if not sep:
                raise ValueError(
                    "find_nth selector requires find_nth:<n>:<text>")
            if not raw_number.strip().isdigit():
                raise ValueError(
                    "find_nth selector requires a positive integer index")
            index = int(raw_number.strip())
        if not needle:
            raise ValueError(f"{kind} selector requires a statement substring")
        matches = []
        for stmt in ast.walk(node):
            if not isinstance(stmt, ast.stmt) or stmt is node:
                continue
            segment = ast.get_source_segment(text, stmt) or ""
            if needle in segment:
                matches.append((stmt.end_lineno - stmt.lineno,
                                stmt.lineno, stmt))
        if not matches:
            names = re.findall(r"[A-Za-z_][A-Za-z0-9_]*", needle)
            target_name = names[0] if names else ""
            for stmt in ast.walk(node):
                if not isinstance(stmt, (ast.Assign, ast.AnnAssign)) \
                        or stmt is node:
                    continue
                if isinstance(stmt, ast.Assign):
                    targets = [item.id for target in stmt.targets
                               for item in ast.walk(target)
                               if isinstance(item, ast.Name)]
                else:
                    targets = [item.id for item in ast.walk(stmt.target)
                               if isinstance(item, ast.Name)]
                    targets += [item.id for item in ast.walk(stmt.annotation)
                                if isinstance(item, ast.Name)]
                if target_name and target_name in targets:
                    matches.append((stmt.end_lineno - stmt.lineno,
                                    stmt.lineno, stmt))
        if not matches:
            raise ValueError(f"statement not found for selector: {selector}")
        ordered = sorted(matches, key=lambda row: (row[0], row[1]))
        shortest = [row for row in ordered if row[0] == ordered[0][0]]
        if kind == "find":
            return shortest[0][2]
        if kind == "find_last":
            return shortest[-1][2]
        if not 1 <= index <= len(shortest):
            raise ValueError(f"region index out of range: {selector}")
        return shortest[index - 1][2]
    if kind == "stmt":
        index = int(raw_index)
        statements = list(body)
        if (statements and isinstance(statements[0], ast.Expr)
                and isinstance(statements[0].value, ast.Constant)
                and isinstance(statements[0].value.value, str)):
            statements = statements[1:]
        if not 1 <= index <= len(statements):
            raise ValueError(f"statement index out of range: {selector}")
        return statements[index - 1]
    wanted = {"return": ast.Return, "if": ast.If}.get(kind)
    if wanted is not None:
        matches = [stmt for stmt in body if isinstance(stmt, wanted)]
        index = int(raw_index)
        if not 1 <= index <= len(matches):
            raise ValueError(f"region index out of range: {selector}")
        return matches[index - 1]
    raise ValueError(f"unknown region selector: {selector}")


def _parse_lines_selector(selector: str):
    if not selector.startswith("lines:"):
        return None
    parts = selector.split(":")
    if len(parts) != 3:
        raise ValueError(f"lines selector requires lines:<start>:<end>: {selector}")
    try:
        start = int(parts[1])
        end = int(parts[2])
    except ValueError as exc:
        raise ValueError(f"invalid lines selector: {selector}") from exc
    if start < 1 or end < start:
        raise ValueError(f"invalid lines selector range: {selector}")
    return start, end


def _line_region(text: str, class_name: str, name: str, selector: str):
    start, end = _parse_lines_selector(selector)
    node = _function_node(text, name, class_name)
    if node is None:
        raise ValueError(f"function not found: {name}")
    lines = text.splitlines()
    if end > len(lines) or not (node.lineno < start <= end <= node.end_lineno):
        raise ValueError(f"lines region outside function {name}: {selector}")
    raw_lines = lines[start - 1:end]
    first = next((line for line in raw_lines if line.strip()), None)
    if first is None:
        raise ValueError(f"lines region is empty: {selector}")
    indent = first[:len(first) - len(first.lstrip())]
    return start, end, raw_lines, indent


def region_line_span(text: str, class_name: str, name: str,
                     selector: str) -> tuple[int, int]:
    """Return the 1-based inclusive line span selected in ``name``."""
    if selector.startswith("lines:"):
        start, end, _, _ = _line_region(text, class_name, name, selector)
        return start, end
    statement = _region_statement(text, class_name, name, selector)
    return statement.lineno, statement.end_lineno


def region_source(text: str, class_name: str, name: str,
                  selector: str) -> str:
    if selector.startswith("lines:"):
        _, _, raw_lines, _ = _line_region(text, class_name, name, selector)
        return textwrap.dedent("\n".join(raw_lines)).strip("\n")
    statement = _region_statement(text, class_name, name, selector)
    return ast.get_source_segment(text, statement) or ""


def region_prompt_context(text: str, class_name: str, name: str,
                          selector: str) -> str:
    """Return imports, selected region and target function for a region edit."""
    try:
        region = region_source(text, class_name, name, selector)
    except Exception:  # noqa: BLE001
        return text
    imports = module_imports(text)
    try:
        target = function_source(text, name, class_name)
    except Exception:  # noqa: BLE001
        target = ""
    parts = []
    if imports:
        parts.extend([imports, ""])
    parts.extend(["Selected region to replace:", region])
    if target:
        parts.extend(["", "Target function context:", target])
    return "\n".join(parts)


def _fenced_body(raw: str) -> str:
    """Return the text of the longest fenced block, ignoring fence noise.

    Models sometimes emit double-opened or double-closed fences
    (``\u0060\u0060\u0060 \u0060\u0060\u0060python ... \u0060\u0060\u0060 \u0060\u0060\u0060``). Taking the last
    two fences breaks on the double-closed form, so every adjacent fence pair
    is a candidate and the longest stripped body wins.
    """
    text = str(raw)
    spans = [match.start() for match in re.finditer(r"\u0060\u0060\u0060", text)]
    if len(spans) < 2:
        return text
    candidates = []
    for start, end in zip(spans, spans[1:]):
        body = text[start + 3:end]
        body = re.sub(r"^\s*(?:python|py)\b[ \t]*\n?", "", body,
                      flags=re.IGNORECASE)
        body = body.strip("\n")
        if body.strip():
            candidates.append(body)
    return max(candidates, key=len) if candidates else ""


def extract_region_block(raw: str) -> str:
    raw = _normalize_nested_fence(raw)
    lines = [line for line in _fenced_body(raw).splitlines()
             if not line.strip().startswith("find:")]
    body = textwrap.dedent("\n".join(lines).replace("\ufeff", "")).strip()
    if not body:
        raise ValueError("empty region block")
    try:
        tree = ast.parse(body)
    except SyntaxError as exc:
        raise ValueError(f"region block does not parse: {exc}") from exc
    if any(isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef,
                             ast.ClassDef)) for node in tree.body):
        raise ValueError(
            "region block must contain statements, not a full function/class")
    return body


def replace_region(text: str, class_name: str, name: str,
                   selector: str, raw: str) -> str:
    block = extract_region_block(raw)
    if selector.startswith("lines:"):
        start, end, _, indent = _line_region(
            text, class_name, name, selector)
        replacement = [
            (indent + line) if line.strip() else ""
            for line in block.splitlines()]
        lines = text.splitlines(True)
        lines[start - 1:end] = [line + "\n" for line in replacement]
        new_text = "".join(lines)
        ast.parse(new_text)
        return new_text
    statement = _region_statement(text, class_name, name, selector)
    indent = " " * statement.col_offset
    replacement = [
        (indent + line) if line.strip() else ""
        for line in block.splitlines()]
    lines = text.splitlines(True)
    lines[statement.lineno - 1:statement.end_lineno] = [
        line + "\n" for line in replacement]
    new_text = "".join(lines)
    ast.parse(new_text)
    return new_text


def build_prompt(action: str, path: str, name: str, class_name: str,
                 issue: str, plan: str, test_text: str, file_text: str,
                 error: str, previous: str = "",
                 helper_source: str = "", graph_context: str = "",
                 selector: str = "", extra_contract: str = "",
                 preserve: tuple[str, ...] = (),
                 previous_rejected: bool = True) -> str:
    if action == "replace":
        rule = "Keep the same function name and parameter list."
        kind = "function"
        class_part = ""
    elif action == "add":
        rule = "Define the new top-level function exactly once."
        kind = "function"
        class_part = ""
    elif action == "replace_region":
        rule = ("Return only the replacement statements for the selected "
                "region; the harness adds indentation.")
        if preserve:
            rule += (" Preserve and reuse these existing identifiers from the "
                     "selected code: " + ", ".join(preserve) + ".")
        kind = "statement block"
        class_part = f" (region {selector})"
    else:
        rule = ("Return the method definition starting with `def`; the harness "
                "adds the class indentation.")
        kind = "method"
        class_part = f" (class {class_name})"
    assertions = "\n".join(
        line.strip() for line in error.splitlines()
        if "assert" in line.lower())[-800:]
    error_block = (f"FAILING ASSERTIONS (must all pass):\n{assertions}\n\n"
                   f"FULL TEST OUTPUT:\n{error[-1200:]}")
    relevant = (file_text[:4200] if action == "replace_region"
                else focus_code(file_text, name, class_name))
    previous_block = ""
    if previous.strip():
        label = ("Previous rejected body (do not repeat it):"
                 if previous_rejected else
                 "Previous applied body (tests still fail; improve it):")
        previous_block = (
            label + "\n"
            "<previous>\n" + previous[:1600] + "\n</previous>\n")
    repair_hint = ""
    if "must contain statements, not a full function/class" in error:
        repair_hint = (
            "Repair hint: your previous block contained a `def` or `class` "
            "line. Return ONLY the replacement statements for the selected "
            "region: no `def`, no `class`, and no helper definitions. Call the "
            "existing module helper shown above instead.\n"
        )
    if previous.strip() and not previous_rejected:
        repair_hint += (
            "Repair hint: the previous edit was applied but tests still fail. "
            "Read the failing assertion/exception in FULL TEST OUTPUT and "
            "return a DIFFERENT body that fixes it. Return only replacement "
            "statements for the selected region: no `def`, no `class`, and no "
            "helper definitions; keep the fix inline using existing helpers "
            "or expressions. If parsing can fail on invalid input, catch "
            "ValueError and TypeError and return the contract's exact "
            "fallback instead of letting it raise.\n"
        )
    if "UnboundLocalError" in error:
        repair_hint += (
            "Repair hint: the previous block read a local variable before "
            "assigning it. Initialize every new variable before the loop or "
            "branch that uses it.\n"
        )
    if "preserved region token missing" in error:
        repair_hint += (
            "Repair hint: the previous block removed an identifier that the "
            "selected region must preserve. Keep every identifier from the "
            "preserve rule, including the original fallback branch; do not "
            "drop existing identifiers or branches while rewriting the block.\n"
        )
    if "has no attribute 'isfinite'" in error:
        repair_hint += (
            "Repair hint: Python floats have no isfinite method. Check "
            "finiteness with value != value or abs(value) == float(\"inf\"), "
            "or import math and call math.isfinite(value).\n"
        )
    if "empty region block" in error:
        repair_hint += (
            "Repair hint: the previous answer contained no code statements "
            "in its fenced block (empty fences or prose only). Return "
            "exactly one ```python fenced block whose content is the "
            "replacement statements for the selected region, indented as in "
            "the file; do not repeat the prompt text.\n"
        )
    helper_block = ""
    if helper_source.strip():
        helper_block = (
            "Required helper in this file (match its return shape):\n"
            "<helper>\n" + helper_source[:2400] + "\n</helper>\n\n")
    graph_block = ""
    if graph_context.strip():
        graph_block = (
            "Task graph (requirements -> assertions/regions):\n"
            "<graph>\n" + graph_context[:1200] + "\n</graph>\n\n")
    contract_text = CONTRACT
    if extra_contract.strip():
        contract_text += (
            "\n\nTask-specific repair contract (must hold exactly):\n"
            + extra_contract.strip()[:1500])
    return REWRITE_PROMPT.format(
        system=(REGION_SYSTEM if action == "replace_region" else SYSTEM),
        action=action, name=name, path=path,
        class_part=class_part, plan=plan[:1000], issue=issue[:1800],
        test_text=test_text[:3000], file_text=relevant[:4200],
        error=error_block, previous_block=previous_block,
        repair_hint=repair_hint,
        helper_block=helper_block, graph_block=graph_block,
        contract=contract_text, signature_rule=rule, kind=kind)


def _function_node(text: str, name: str, class_name: str = ""):
    try:
        tree = ast.parse(text)
    except SyntaxError:
        return None
    if class_name:
        for node in tree.body:
            if isinstance(node, ast.ClassDef) and node.name == class_name:
                for child in node.body:
                    if (isinstance(child, ast.FunctionDef)
                            and child.name == name):
                        return child
        return None
    for node in tree.body:
        if isinstance(node, ast.FunctionDef) and node.name == name:
            return node
    return None


def _arg_names(node) -> list[str]:
    args = node.args
    names = []
    for kind, items in (("posonly", args.posonlyargs),
                        ("arg", args.args),
                        ("kwonly", args.kwonlyargs)):
        names.extend(f"{kind}:{item.arg}" for item in items)
    names.append("*:" + (args.vararg.arg if args.vararg else ""))
    names.append("**:" + (args.kwarg.arg if args.kwarg else ""))
    names.extend("default:" + ast.dump(item, include_attributes=False)
                 for item in args.defaults)
    names.extend("kwdefault:" + (ast.dump(item, include_attributes=False)
                                 if item is not None else "")
                 for item in args.kw_defaults)
    return names


def _own_return_dumps(node) -> list[str]:
    """Return AST dumps of returns in the function body, excluding nested defs."""
    dumps = []
    stack = list(getattr(node, "body", ()))
    while stack:
        item = stack.pop()
        if isinstance(item, ast.Return):
            dumps.append(ast.dump(item, include_attributes=False))
        elif isinstance(item, (ast.FunctionDef, ast.AsyncFunctionDef,
                               ast.Lambda, ast.ClassDef)):
            continue
        stack.extend(ast.iter_child_nodes(item))
    return dumps


def _own_return_count(node) -> int:
    return len(_own_return_dumps(node))


def shape_problems(old_text: str, new_text: str, name: str,
                   class_name: str = "") -> list[str]:
    """Reject truncated replacements that lose return paths or signature."""
    old_node = _function_node(old_text, name, class_name)
    new_node = _function_node(new_text, name, class_name)
    if old_node is None:
        return []
    if new_node is None:
        return ["function missing"]
    problems: list[str] = []
    if _arg_names(old_node) != _arg_names(new_node):
        problems.append("signature changed")
    old_returns = _own_return_count(old_node)
    new_returns = _own_return_count(new_node)
    if new_returns < old_returns:
        problems.append(
            f"return paths decreased ({old_returns} -> {new_returns})")
    if old_node.body and isinstance(old_node.body[-1], (ast.Return, ast.Raise)):
        if not new_node.body or not isinstance(
                new_node.body[-1], (ast.Return, ast.Raise)):
            problems.append("final return/raise removed")
    return problems


def function_source(text: str, name: str, class_name: str = "") -> str:
    """Return the source of one top-level function or class method."""
    try:
        tree = ast.parse(text)
    except SyntaxError:
        return ""
    if class_name:
        for node in tree.body:
            if isinstance(node, ast.ClassDef) and node.name == class_name:
                for child in node.body:
                    if isinstance(child, ast.FunctionDef) and child.name == name:
                        return ast.get_source_segment(text, child) or ""
        return ""
    for node in tree.body:
        if isinstance(node, ast.FunctionDef) and node.name == name:
            return ast.get_source_segment(text, node) or ""
    return ""


def target_graph_source(text: str, name: str, class_name: str = "") -> str:
    """Return the target function source for task graph building."""
    source = function_source(text, name, class_name)
    return textwrap.dedent(source) if source else text


def _has_token(text: str, token: str) -> bool:
    pattern = (r"(?<![A-Za-z0-9_])" + re.escape(token)
               + r"(?![A-Za-z0-9_])")
    return re.search(pattern, text) is not None


def _has_type_guard(test) -> bool:
    if isinstance(test, ast.UnaryOp) and isinstance(test.op, ast.Not):
        return False
    if isinstance(test, ast.BoolOp):
        checks = [_has_type_guard(value) for value in test.values]
        if isinstance(test.op, ast.And):
            return any(checks)
        if isinstance(test.op, ast.Or):
            return all(checks)
        return False
    if (isinstance(test, ast.Call) and isinstance(test.func, ast.Name)
            and test.func.id in {"isinstance", "hasattr"}):
        return True
    return False


def unguarded_attr_calls(node, methods) -> list[str]:
    """Return attribute calls in methods made outside an isinstance/hasattr guard."""
    wanted = {str(name) for name in methods}
    bad: list[str] = []

    def walk(item, guarded: bool) -> None:
        if isinstance(item, ast.If):
            branch_guarded = guarded or _has_type_guard(item.test)
            walk(item.test, guarded)
            for child in item.body:
                walk(child, branch_guarded)
            for child in item.orelse:
                walk(child, guarded)
            return
        if isinstance(item, ast.IfExp):
            branch_guarded = guarded or _has_type_guard(item.test)
            walk(item.test, guarded)
            walk(item.body, branch_guarded)
            walk(item.orelse, guarded)
            return
        if (isinstance(item, ast.Call)
                and isinstance(item.func, ast.Attribute)
                and item.func.attr in wanted and not guarded):
            bad.append("." + item.func.attr + "()")
        for child in ast.iter_child_nodes(item):
            walk(child, guarded)

    walk(node, False)
    return bad


def apply_edit(workspace: Path, action: str, path: str, name: str,
               class_name: str, block: str,
               requires: tuple[str, ...] = (),
               require_new: tuple[str, ...] = (),
               selector: str = "",
               require_changed_returns: int = 0,
               preserve: tuple[str, ...] = (),
               forbid: tuple[str, ...] = (),
               guard_attrs: tuple[str, ...] = ()) -> str:
    file = workspace / path
    old_text = file.read_text(encoding="utf-8-sig")
    if guard_attrs:
        candidate_code = ""
        if action == "replace_region":
            try:
                candidate_code = extract_region_block(block)
            except ValueError:
                candidate_code = ""
        elif action == "replace":
            try:
                candidate_code, _ = extract_function(block, name)
            except ValueError:
                candidate_code = ""
        if candidate_code:
            try:
                candidate_tree = ast.parse(candidate_code)
            except SyntaxError:
                candidate_tree = None
            bad_calls = (unguarded_attr_calls(candidate_tree, guard_attrs)
                         if candidate_tree is not None else [])
            if bad_calls:
                raise ValueError(
                    "unguarded attribute call: " + ", ".join(bad_calls)
                    + "; guard the receiver with isinstance/hasattr or avoid "
                      "calling the method on unchecked values")
    if action == "replace":
        try:
            candidate, _ = extract_function(block, name)
            old_node = _function_node(old_text, name, class_name)
            new_node = _function_node(candidate, name, class_name)
        except Exception:  # noqa: BLE001
            old_node = new_node = None
        if (old_node is not None and new_node is not None
                and ast.dump(old_node, include_attributes=False)
                == ast.dump(new_node, include_attributes=False)):
            raise ValueError(
                "no-op guard: returned body is identical to the current "
                "function; change the failing condition instead of copying it")
    if action == "replace":
        new_text = replace_function(old_text, name, block)
    elif action == "add":
        new_text = add_function(old_text, name, block)
    elif action == "replace_region":
        new_text = replace_region(
            old_text, class_name, name, selector, block)
    else:
        new_text = add_method(old_text, class_name, name, block)
    if new_text == old_text:
        raise ValueError("edit produced no change")
    if action == "replace_region" and preserve:
        try:
            candidate_code = extract_region_block(block)
            old_region = region_source(old_text, class_name, name, selector)
        except Exception:  # noqa: BLE001
            candidate_code = old_region = ""
        missing_region = [item for item in preserve
                          if _has_token(old_region, item)
                          and not _has_token(candidate_code, item)]
        if missing_region:
            raise ValueError(
                "collateral change: preserved region token missing: "
                + ", ".join(missing_region))
    problems = shape_problems(old_text, new_text, name, class_name)
    if problems:
        raise ValueError("shape check failed: " + "; ".join(problems))
    new_source = function_source(new_text, name, class_name)
    if requires:
        missing = [item for item in requires if item not in new_source]
        if missing:
            raise ValueError(
                "required contract missing: " + ", ".join(missing))
    if require_new:
        old_source = function_source(old_text, name, class_name)
        missing = [item for item in require_new
                   if item not in new_source or item in old_source]
        if missing:
            raise ValueError(
                "required new contract missing: " + ", ".join(missing))
    old_source = function_source(old_text, name, class_name)
    if preserve:
        missing = [item for item in preserve
                   if _has_token(old_source, item)
                   and not _has_token(new_source, item)]
        if missing:
            raise ValueError(
                "collateral change: preserved token missing: "
                + ", ".join(missing))
    if forbid:
        introduced = [item for item in forbid
                      if _has_token(new_source, item)
                      and not _has_token(old_source, item)]
        if introduced:
            raise ValueError(
                "collateral change: forbidden token present: "
                + ", ".join(introduced))
    if require_changed_returns > 0:
        old_node = _function_node(old_text, name, class_name)
        new_node = _function_node(new_text, name, class_name)
        old_dumps = _own_return_dumps(old_node) if old_node else []
        new_dumps = _own_return_dumps(new_node) if new_node else []
        changed = 0
        for dump in old_dumps:
            if dump in new_dumps:
                new_dumps.remove(dump)
            else:
                changed += 1
        if changed < require_changed_returns:
            raise ValueError(
                f"branch coverage: changed {changed} of {len(old_dumps)} "
                f"return paths; need {require_changed_returns}")
    file.write_text(new_text, encoding="utf-8")
    return new_text


def repair_round_budget(max_repairs: int, round_index: int,
                        last_applied: bool) -> bool:
    """Return True when another repair round may run.

    ``max_repairs`` rounds are always allowed. One extra round is allowed when
    the last round applied an edit (no guard rejection) but the tests still
    failed, so a bounded second chance exists after an applied-but-failing
    repair.
    """
    if max_repairs <= 0:
        return False
    if round_index < max_repairs:
        return True
    return round_index == max_repairs and last_applied


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--workspace", required=True)
    parser.add_argument("--issue", required=True)
    parser.add_argument("--test-cmd", required=True)
    parser.add_argument("--url", default=os.environ.get(
        "ATOMZERO_GENERATE_URL",
        "https://donfi-136-119-137-219.free.pinggy.net/generate"))
    parser.add_argument("--replace", action="append", default=[])
    parser.add_argument("--add", action="append", default=[])
    parser.add_argument("--add-method", action="append", default=[])
    parser.add_argument("--replace-region", action="append", default=[],
                        help="path:Function|Class.method:selector")
    parser.add_argument("--require", action="append", default=[],
                        help="substring that must appear in the generated body")
    parser.add_argument("--require-new", action="append", default=[],
                        help="substring that must be added by the edit")
    parser.add_argument("--require-changed-returns", type=int, default=0,
                        help="minimum old return paths that must change")
    parser.add_argument("--preserve", action="append", default=[],
                        help="token that must remain in the new body")
    parser.add_argument("--forbid", action="append", default=[],
                        help="new token that must not be introduced")
    parser.add_argument("--contract", action="append", default=[],
                        help="task-specific repair contract text")
    parser.add_argument("--helper", action="append", default=[],
                        help="path:function helper source to include in prompt")
    parser.add_argument("--guard-attr", action="append", default=[],
                        help="method name that requires an isinstance/hasattr guard")
    parser.add_argument("--max-repairs", type=int, default=2)
    parser.add_argument("--out", default="")
    args = parser.parse_args(argv)

    requires = tuple(args.require)
    require_new = tuple(args.require_new)
    require_changed_returns = max(0, int(args.require_changed_returns))
    preserve = tuple(args.preserve)
    forbid = tuple(args.forbid)
    guard_attrs = tuple(args.guard_attr)
    contract = "\n".join(args.contract)
    helper_targets = parse_helper_targets(args.helper)
    last_errors: dict[tuple[str, str], str] = {}
    workspace = Path(args.workspace).resolve()
    issue = Path(args.issue).read_text(encoding="utf-8")
    test_text = focused_test_text(workspace, args.test_cmd)
    files, contents = read_py(workspace)
    baseline = run_tests(workspace, args.test_cmd)
    test_text = focused_test_text(workspace, args.test_cmd, baseline["output"])
    steps = [{"phase": "baseline", **baseline}]

    def checkpoint() -> None:
        if not args.out:
            return
        try:
            Path(args.out).write_text(
                json.dumps({"passed": False, "steps": steps,
                            "in_progress": True},
                           indent=2, ensure_ascii=False),
                encoding="utf-8")
        except OSError:
            pass

    checkpoint()

    if baseline["passed"]:
        result = {"passed": True, "steps": steps, "summary": "already passing"}
        if args.out:
            Path(args.out).write_text(json.dumps(result, indent=2,
                                                 ensure_ascii=False),
                                      encoding="utf-8")
        print(json.dumps({"passed": True, "note": "already passing"}))
        return 0

    plan = ""
    try:
        plan = model(PLAN_PROMPT + "\n\nIssue:\n" + issue[:3000]
                     + "\n\nTests:\n" + test_text[:5000], args.url, 256)
        steps.append({"phase": "plan", "text": plan[:2000]})
        checkpoint()
    except Exception as exc:  # noqa: BLE001
        steps.append({"phase": "plan", "error": str(exc)[:300]})
        checkpoint()

    edits: list[dict] = []
    applied: dict[tuple[str, str], str] = {}
    for path, name in parse_targets(args.replace):
        edits.append({"action": "replace", "path": path, "name": name})
    for path, name in parse_targets(args.add):
        edits.append({"action": "add", "path": path, "name": name})
    for path, cls, name in parse_method_targets(args.add_method):
        edits.append({"action": "add_method", "path": path,
                      "class_name": cls, "name": name})
    for path, cls, name, selector in parse_region_targets(args.replace_region):
        edits.append({"action": "replace_region", "path": path,
                      "class_name": cls, "name": name,
                      "selector": selector})
    if not edits:
        failing, trace = [], []
        for line in baseline["output"].splitlines():
            match = re.match(r"FAILED\s+(\S+)", line.strip())
            if match:
                failing.append(match.group(1))
            trace.extend((p[2:] if p.startswith("./") else p, int(n))
                         for p, n in re.findall(
                             r"^([A-Za-z0-9_./-]+\.py):(\d+):",
                             baseline["output"], re.M))
        for path, function, text in localize(files, contents, failing,
                                             trace)[:2]:
            edits.append({"action": "replace", "path": path,
                          "name": function["name"]})

    if not edits:
        steps.append({"phase": "plan", "error": "no targets"})
    for edit in edits:
        path = edit["path"]
        name = edit["name"]
        class_name = edit.get("class_name", "")
        selector = edit.get("selector", "")
        full_text = contents.get(path, "")
        if edit["action"] == "replace_region":
            file_text = region_prompt_context(
                full_text, class_name, name, selector)
        else:
            file_text = full_text
        try:
            error_text = baseline["output"]
            if (path, name) in last_errors:
                error_text += ("\nEDIT ERROR:\n"
                               + last_errors[(path, name)])
            graph_code = target_graph_source(full_text, name, class_name)
            graph_context = build_graph(
                issue, test_text, graph_code, error_text,
                requires, require_new)["context"]
            helper_source = combined_helper_source(
                full_text, contents, helper_targets, requires)
            if edit["action"] == "replace_region":
                extra = referenced_module_helpers(
                    full_text, name, issue, contract, selector, file_text,
                    existing=helper_source)
                if extra:
                    helper_source = (helper_source + "\n\n" + extra).strip()
            prompt = build_prompt(edit["action"], path, name, class_name,
                                  issue, plan, test_text, file_text,
                                  error_text,
                                  applied.get((path, name), ""),
                                  helper_source,
                                  graph_context, selector, contract,
                                  preserve=preserve,
                                  previous_rejected=(
                                      (path, name) in last_errors))
            checkpoint()
            block = model(prompt, args.url)
            applied[(path, name)] = block
            steps.append({"phase": "model", **edit, "raw": block[:1200]})
            checkpoint()
            start_line = 0
            old_end = 0
            if edit["action"] == "replace_region":
                try:
                    start_line, old_end = region_line_span(
                        (workspace / path).read_text(encoding="utf-8-sig"),
                        class_name, name, selector)
                except Exception:  # noqa: BLE001
                    start_line = old_end = 0
            new_text = apply_edit(workspace, edit["action"], path, name,
                                  class_name, block, requires, require_new,
                                  selector, require_changed_returns,
                                  preserve, forbid, guard_attrs)
            if edit["action"] == "replace_region" and start_line:
                block_lines = extract_region_block(block).splitlines()
                if block_lines:
                    delta = len(block_lines) - (old_end - start_line + 1)
                    _shift_pending_line_selectors(
                        edits, edit, path, old_end, delta)
                    edit["selector"] = (
                        f"lines:{start_line}:"
                        f"{start_line + len(block_lines) - 1}")
            last_errors.pop((path, name), None)
            contents[path] = new_text
            result = run_tests(workspace, args.test_cmd)
            steps.append({"phase": "edit", **edit, "passed": result["passed"],
                          "output": result["output"][-1500:]})
            checkpoint()
        except Exception as exc:  # noqa: BLE001
            last_errors[(path, name)] = f"{type(exc).__name__}: {exc}"
            steps.append({"phase": "edit", **edit,
                          "error": f"{type(exc).__name__}: {exc}"})
            checkpoint()
    result = run_tests(workspace, args.test_cmd)

    round_index = 0
    last_applied = True
    while (not result["passed"]
           and repair_round_budget(args.max_repairs, round_index,
                                   last_applied)):
        round_index += 1
        last_applied = False
        lowered = result["output"].lower()
        targets = [edit for edit in edits
                   if edit["name"].lower() in lowered
                   or (bool(edit.get("class_name")) and str(edit.get("class_name", "")).lower() in lowered)]
        targets = targets or edits
        for edit in targets:
            path = edit["path"]
            name = edit["name"]
            class_name = edit.get("class_name", "")
            selector = edit.get("selector", "")
            full_text = (workspace / path).read_text(encoding="utf-8-sig")
            if edit["action"] == "replace_region":
                file_text = region_prompt_context(
                    full_text, class_name, name, selector)
            else:
                file_text = full_text
            try:
                error_text = result["output"]
                if (path, name) in last_errors:
                    error_text += ("\nEDIT ERROR:\n"
                                   + last_errors[(path, name)])
                graph_code = target_graph_source(full_text, name, class_name)
                graph_context = build_graph(
                    issue, test_text, graph_code, error_text,
                    requires, require_new)["context"]
                helper_source = combined_helper_source(
                    full_text, contents, helper_targets, requires)
                if edit["action"] == "replace_region":
                    extra = referenced_module_helpers(
                        full_text, name, issue, contract, selector, file_text,
                        existing=helper_source)
                    if extra:
                        helper_source = (helper_source + "\n\n" + extra).strip()
                prompt = build_prompt(edit["action"], path, name, class_name,
                                      issue, plan, test_text, file_text,
                                      error_text,
                                      applied.get((path, name), ""),
                                      helper_source,
                                      graph_context, selector, contract,
                                      preserve=preserve,
                                      previous_rejected=(
                                          (path, name) in last_errors))
                checkpoint()
                block = model(prompt, args.url)
                applied[(path, name)] = block
                steps.append({"phase": "repair_model", **edit,
                              "raw": block[:1200]})
                checkpoint()
                start_line = 0
                old_end = 0
                if edit["action"] == "replace_region":
                    try:
                        start_line, old_end = region_line_span(
                            full_text, class_name, name, selector)
                    except Exception:  # noqa: BLE001
                        start_line = old_end = 0
                new_text = apply_edit(workspace, edit["action"], path, name,
                                      class_name, block, requires, require_new,
                                      selector, require_changed_returns,
                                      preserve, forbid, guard_attrs)
                if edit["action"] == "replace_region" and start_line:
                    block_lines = extract_region_block(block).splitlines()
                    if block_lines:
                        delta = len(block_lines) - (old_end - start_line + 1)
                        _shift_pending_line_selectors(
                            edits, edit, path, old_end, delta)
                        edit["selector"] = (
                            f"lines:{start_line}:"
                            f"{start_line + len(block_lines) - 1}")
                last_errors.pop((path, name), None)
                contents[path] = new_text
                last_applied = True
            except Exception as exc:  # noqa: BLE001
                last_errors[(path, name)] = f"{type(exc).__name__}: {exc}"
                steps.append({"phase": "repair", **edit,
                              "error": f"{type(exc).__name__}: {exc}"})
                checkpoint()
        result = run_tests(workspace, args.test_cmd)
        steps.append({"phase": "repair_test", **result})
        checkpoint()
        if result["passed"]:
            break

    final = {"passed": result["passed"], "steps": steps,
             "plan": plan[:2000], "targets": edits,
             "final": result}
    text = json.dumps(final, indent=2, ensure_ascii=False)
    if args.out:
        Path(args.out).write_text(text, encoding="utf-8")
    _safe_print(text[:3000])
    return 0 if final["passed"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
