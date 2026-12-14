"""Harbor agent: repo discovery + constrained function repair + fallback loop.

The agent runs on the VM, talks to either an OpenAI-compatible endpoint or the
Colab `/generate` endpoint, and executes discovery/tests/file writes inside the
task container through Harbor's environment. It is an evaluation adapter.
"""
from __future__ import annotations

import ast
import base64
import json
import os
import re
import shlex
import time
from pathlib import Path

import httpx

from harbor.agents.base import BaseAgent
from harbor.environments.base import BaseEnvironment
from harbor.models.agent.context import AgentContext

SYSTEM = """You are Atom Zero, a terminal agent.
Respond with exactly one bash command for the next step.
Put the command inside a ```bash fenced block, with no other text.
Inspect files and run tests before editing.
When all tests pass, run: echo COMPLETE_TASK_AND_SUBMIT_FINAL_OUTPUT
Do not use network access. Use discovered real paths."""

REPAIR_PROMPT = """You are Atom Zero, a careful Python repair assistant.
You receive one failing test, its error output, a plan and an existing function
that is known to be WRONG. Rewrite the logic so the failing assertions pass.
Reply with exactly one ```python fenced block containing the complete corrected
function definition. No prose, no shell commands. Keep the same function name
and parameter names. Do not edit tests and do not return the current body
unchanged."""

PLAN_PROMPT = """You are a senior Python debugger. Read the failing test, its
assertions, the pytest error and the existing function. Derive the intended
behavior in 2-5 short sentences: what the function should compute, which
tiers/inputs/edge cases matter, and what the current logic does wrong. Do not
write code. Answer with the plan only."""

MAX_TURNS = 8
COMMAND_TIMEOUT = 120
MAX_NEW = 448


def extract_command(text: str) -> str | None:
    matches = re.findall(r"```(?:bash|sh)?\s*\n?(.*?)```", text,
                         re.DOTALL | re.IGNORECASE)
    if matches:
        command = matches[0].strip()
    else:
        command = text.strip()
        if not command or command.startswith(("I ", "We ", "The ", "Here")):
            return None
    if command.startswith("$ "):
        command = command[2:].strip()
    return command or None


def parse_pytest(output: str) -> tuple[list[str], list[tuple[str, int]]]:
    failing = []
    for line in output.splitlines():
        match = re.match(r"FAILED\s+(\S+)", line.strip())
        if match:
            failing.append(match.group(1))
    trace = [(path[2:] if path.startswith("./") else path, int(line))
             for path, line in re.findall(
                 r"^([A-Za-z0-9_./-]+\.py):(\d+):", output, re.M)]
    return failing, trace


def functions_in(text: str) -> list[dict]:
    tree = ast.parse(text)
    return [{"name": node.name, "node": node,
             "lineno": node.lineno, "end": node.end_lineno}
            for node in tree.body if isinstance(node, ast.FunctionDef)]


def methods_in(text: str) -> list[dict]:
    tree = ast.parse(text)
    out: list[dict] = []
    for node in tree.body:
        if isinstance(node, ast.ClassDef):
            for sub in node.body:
                if isinstance(sub, ast.FunctionDef):
                    out.append({"name": sub.name, "node": sub,
                                "lineno": sub.lineno, "end": sub.end_lineno})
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
    sources = [path for path in files
               if path.endswith(".py") and not path.startswith("tests/")
               and path in contents]
    funcs: dict[tuple[str, str], dict] = {}
    methods: dict[str, list[tuple[str, dict]]] = {}
    for path in sources:
        try:
            for func in functions_in(contents[path]):
                funcs[(path, func["name"])] = func
            for method in methods_in(contents[path]):
                methods.setdefault(method["name"], []).append((path, method))
        except SyntaxError:
            continue
    if not funcs:
        return []

    primary = None
    test_texts: dict[str, str] = {}
    for node in failing:
        test_file, _, raw_name = node.partition("::")
        test_name = raw_name.split("[")[0]
        if test_file not in test_texts:
            test_texts[test_file] = contents.get(test_file, "")
        stem = test_name[5:] if test_name.startswith("test_") else test_name
        exact = [(p, n) for p, n in funcs if n == stem]
        pool = exact or [(p, n) for p, n in funcs
                         if len(n) >= 4 and n in stem]
        if pool:
            primary = max(pool, key=lambda item: len(item[1]))
            break
        body = test_body(test_texts[test_file], test_name)
        calls = set(re.findall(r"\b([a-z_][a-z0-9_]*)\s*\(", body))
        called = [(p, n) for p, n in funcs if n in calls]
        if called:
            primary = called[0]
            break
        helpers: list[tuple[str, str]] = []
        for method_name in calls:
            for path, method in methods.get(method_name, []):
                source = ast.get_source_segment(
                    contents[path], method["node"]) or ""
                for inner in re.findall(
                        r"\b([a-z_][a-z0-9_]*)\s*\(", source):
                    for key in funcs:
                        if key[1] == inner and key not in helpers:
                            helpers.append(key)
        if helpers:
            primary = helpers[0]
            break

    if primary is None:
        for path, line in trace:
            if path in contents:
                matches = [f for f in functions_in(contents[path])
                           if f["lineno"] <= line <= f["end"]]
                if matches:
                    primary = (path, matches[-1]["name"])
                    break
    if primary is None:
        for path in sources:
            try:
                found = functions_in(contents[path])
            except SyntaxError:
                continue
            if found:
                primary = (path, found[0]["name"])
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


def apply_rewrite(file_text: str, raw: str) -> str:
    matches = re.findall(r"```(?:python|py)\s*\n?(.*?)```", raw,
                         re.DOTALL | re.IGNORECASE)
    if len(matches) != 1:
        raise ValueError("need exactly one ```python block")
    code = matches[0].strip()
    try:
        tree = ast.parse(code)
    except SyntaxError as exc:
        raise ValueError(f"python syntax error: {exc.msg}") from exc
    nodes = [node for node in tree.body if isinstance(node, ast.FunctionDef)]
    if not nodes or len(nodes) != len(tree.body):
        raise ValueError("block must contain only function definitions")
    existing = {f["name"]: f for f in functions_in(file_text)}
    edits = []
    for node in nodes:
        if node.name not in existing:
            raise ValueError(f"unknown function: {node.name}")
        old = existing[node.name]
        if [a.arg for a in old["node"].args.args] != \
                [a.arg for a in node.args.args]:
            raise ValueError(f"signature changed for {node.name}")
        if ast.dump(old["node"], include_attributes=False) == \
                ast.dump(node, include_attributes=False):
            raise ValueError(f"function body unchanged for {node.name}")
        source = ast.get_source_segment(code, node)
        if not source:
            raise ValueError(f"cannot extract {node.name}")
        edits.append((old["lineno"], old["end"], source))
    lines = file_text.splitlines(True)
    for start, end, source in sorted(edits, reverse=True):
        replacement = source.splitlines(True)
        if replacement and not replacement[-1].endswith("\n"):
            replacement[-1] += "\n"
        lines[start - 1:end] = replacement
    new_text = "".join(lines)
    try:
        ast.parse(new_text)
    except SyntaxError as exc:
        raise ValueError(f"resulting file does not parse: {exc.msg}") from exc
    return new_text


def plan_request(target: str, function: dict, file_text: str,
                 test_file: str, test_text: str, error: str) -> str:
    source = ast.get_source_segment(file_text, function["node"])
    assertions = "\n".join(
        line.strip() for line in error.splitlines()
        if "assert" in line.lower())[-900:]
    return f"""{PLAN_PROMPT}

Target file: {target}
Existing function: {function['name']}

<function>
{source}
</function>

Failing test file: {test_file}
<test>
{test_text[:2200]}
</test>

Failing assertion evidence:
<assertions>
{assertions}
</assertions>

Current pytest error:
<error>
{error[-1800:]}
</error>

Answer with the plan only, no code."""


def repair_prompt(target: str, function: dict, file_text: str,
                  test_file: str, test_text: str, error: str,
                  plan: str = "") -> str:
    source = ast.get_source_segment(file_text, function["node"])
    assertions = "\n".join(
        line.strip() for line in error.splitlines()
        if "assert" in line.lower())[-900:]
    return f"""{REPAIR_PROMPT}

Derived plan:
<plan>
{plan}
</plan>

Target file: {target}
Existing function: {function['name']}

<function>
{source}
</function>

Failing test file: {test_file}
<test>
{test_text[:2200]}
</test>

Failing assertion evidence:
<assertions>
{assertions}
</assertions>

Current pytest error:
<error>
{error[-1800:]}
</error>

Use the plan. Reply with exactly one ```python fenced block containing the
complete corrected function. Same name and parameters; no shell commands."""


class AtomZeroRepoAgent(BaseAgent):
    @staticmethod
    def name() -> str:
        return "atomzero-repo"

    def version(self) -> str | None:
        return "v59"

    async def setup(self, environment: BaseEnvironment) -> None:
        return None

    async def run(self, instruction: str, environment: BaseEnvironment,
                  context: AgentContext) -> None:
        base_url = (os.environ.get("ATOMZERO_BASE_URL")
                    or self._base_url
                    or "http://192.168.121.1:8000/v1").rstrip("/")
        if not base_url.endswith("/v1"):
            base_url += "/v1"
        generate_url = os.environ.get("ATOMZERO_GENERATE_URL", "")
        model = self.model_name or "atomzero"
        transcript: list[str] = []
        started = time.time()

        async with httpx.AsyncClient(timeout=900.0) as client:
            async def call_model(prompt: str) -> str:
                if generate_url:
                    response = await client.post(
                        generate_url, json={"prompt": prompt,
                                            "max_new": MAX_NEW,
                                            "temperature": 0.0})
                    response.raise_for_status()
                    return response.json()["text"]
                response = await client.post(
                    f"{base_url}/chat/completions",
                    json={"model": model,
                          "messages": [{"role": "user", "content": prompt}],
                          "max_tokens": MAX_NEW, "temperature": 0.0})
                response.raise_for_status()
                return response.json()["choices"][0]["message"]["content"]

            async def sh(command: str, cwd: str = ".",
                         timeout: int = COMMAND_TIMEOUT) -> tuple[int | None, str]:
                safe = ("timeout 60s bash -c "
                        + shlex.quote(command) + " < /dev/null")
                if cwd and cwd != ".":
                    safe = f"cd {shlex.quote(cwd)} && " + safe
                transcript.append(f"--- command ---\n{command}")
                try:
                    result = await environment.exec(safe,
                                                    timeout_sec=timeout + 30)
                    code = result.return_code
                    output = (result.stdout or "") + (result.stderr or "")
                except Exception as exc:
                    code = 124
                    output = f"command failed: {type(exc).__name__}: {exc}"
                output = output[-5000:]
                transcript.append(f"--- output (exit {code}) ---\n{output}")
                return code, output

            _code, probe = await sh("test -d /app && echo APP_OK || true")
            cwd = "/app" if "APP_OK" in probe else "."
            _code, listing = await sh("ls -la", cwd)
            _code, find_out = await sh(
                "find . -maxdepth 3 -type f | sort | head -60", cwd)
            _code, readme = await sh(
                "cat README.md 2>/dev/null | head -80", cwd)
            files = [line.strip()[2:] if line.strip().startswith("./")
                     else line.strip()
                     for line in find_out.splitlines() if line.strip()]

            test_cmd = ""
            test_code = None
            test_out = ""
            for candidate in ("python -m pytest -q", "python3 -m pytest -q",
                              "pytest -q"):
                code, out = await sh(candidate, cwd)
                if "No module named pytest" in out or \
                        "command not found" in out:
                    continue
                test_cmd, test_code, test_out = candidate, code, out
                break

            repaired = False
            if test_code not in (0, None) and "FAILED" in test_out:
                failing, trace = parse_pytest(test_out)
                contents: dict[str, str] = {}
                for path in files:
                    if path.endswith(".py"):
                        _c, text = await sh(f"cat {shlex.quote(path)}", cwd)
                        contents[path] = text
                candidates = localize(files, contents, failing, trace)
                test_file = failing[0].split("::")[0] if failing else ""
                test_text = contents.get(test_file, "")
                for path, function, file_text in candidates[:2]:
                    plan = ""
                    try:
                        plan = await call_model(plan_request(
                            path, function, file_text, test_file,
                            test_text, test_out))
                        transcript.append(
                            f"--- plan ({function['name']}) ---\n{plan}")
                    except Exception as exc:
                        transcript.append(
                            f"--- plan failed ---\n{type(exc).__name__}: {exc}")
                    for _attempt in range(2):
                        prompt = repair_prompt(path, function, file_text,
                                               test_file, test_text,
                                               test_out, plan)
                        raw = await call_model(prompt)
                        transcript.append(f"--- repair ({path}/"
                                          f"{function['name']}) ---\n{raw}")
                        try:
                            new_text = apply_rewrite(file_text, raw)
                        except ValueError as exc:
                            transcript.append(f"--- repair rejected ---\n{exc}")
                            continue
                        encoded = base64.b64encode(
                            new_text.encode("utf-8")).decode("ascii")
                        write = (f"echo {encoded} | base64 -d > "
                                 f"{shlex.quote(path)}")
                        await sh(write, cwd)
                        test_code, test_out = await sh(test_cmd, cwd)
                        if test_code == 0:
                            repaired = True
                            break
                    if repaired:
                        break

            if not repaired:
                history: list[str] = []
                for _turn in range(MAX_TURNS):
                    prompt = SYSTEM + "\n\nTask:\n" + instruction.strip()
                    if history:
                        prompt += "\n\nPrevious steps:\n" + "\n\n".join(
                            history[-4:])
                    prompt += "\n\nAssistant:"
                    raw = await call_model(prompt)
                    command = extract_command(raw)
                    transcript.append(f"--- fallback model ---\n{raw}")
                    if not command:
                        break
                    code, out = await sh(command, cwd)
                    history.append(f"Command:\n{command}\nOutput:\n{out}")
                    if command.strip() == \
                            "echo COMPLETE_TASK_AND_SUBMIT_FINAL_OUTPUT":
                        break

        context.n_input_tokens = 0
        context.n_output_tokens = 0
        context.metadata = {
            "agent": "atomzero-repo",
            "version": "v59",
            "repo_repaired": repaired,
            "elapsed_sec": round(time.time() - started, 1),
        }
        log = Path(self.logs_dir) / "atomzero_repo.txt"
        log.parent.mkdir(parents=True, exist_ok=True)
        log.write_text("\n\n".join(transcript), encoding="utf-8")
