"""Sandbox for model-proposed v26 tools.

The model writes code; this module extracts it, statically rejects dangerous
constructs, and runs the public/validation/hidden tests in a fresh Python
subprocess with a restricted import/builtin set and a timeout.
"""
from __future__ import annotations

import ast
import json
import re
import subprocess
import sys
from pathlib import Path

ALLOWED_IMPORTS = {"datetime", "_strptime", "re", "time"}
FORBIDDEN_NAMES = {
    "os", "sys", "subprocess", "socket", "pathlib", "shutil", "requests",
    "urllib", "http", "open", "eval", "exec", "compile", "__import__",
    "input", "globals", "locals", "vars", "getattr", "setattr", "delattr",
}
FORBIDDEN_CALLS = {"eval", "exec", "compile", "open", "__import__"}
MAX_CODE = 4000


class ToolSandboxError(ValueError):
    pass


def extract_code(output: str, function: str = "add_minutes") -> str | None:
    text = (output or "").strip()
    marker = f"def {function}"
    if "```" in text:
        blocks = re.findall(r"```(?:python)?\s*(.*?)```", text, re.S)
        for block in blocks:
            if marker in block:
                text = block.strip()
                break
    match = re.search(rf"(?m)^(?:from |import |def {re.escape(function)})", text)
    if not match:
        return None
    stripped = text.strip()
    try:
        tree = ast.parse(stripped)
    except SyntaxError:
        tree = None
    if tree is not None:
        functions = [node for node in tree.body
                     if isinstance(node, ast.FunctionDef)
                     and node.name == function]
        if functions:
            first_line = tree.body[0].lineno - 1
            last_line = functions[0].end_lineno
            code = "\n".join(
                stripped.splitlines()[first_line:last_line]).rstrip()
            return code or None
    lines = text[match.start():].splitlines()
    def_index = None
    for index, line in enumerate(lines):
        if re.match(rf"^def {re.escape(function)}\b", line):
            def_index = index
            break
    if def_index is None:
        return None
    end = len(lines)
    for index in range(def_index + 1, len(lines)):
        line = lines[index]
        if line.strip() and not line[0].isspace():
            end = index
            break
    code = "\n".join(lines[:end]).rstrip()
    return code or None


def static_check(code: str, function: str = "add_minutes") -> None:
    if not code or len(code) > MAX_CODE:
        raise ToolSandboxError("code missing or too long")
    try:
        tree = ast.parse(code)
    except SyntaxError as exc:
        raise ToolSandboxError(f"syntax error: {exc}") from exc
    has_function = False
    for node in ast.walk(tree):
        if isinstance(node, ast.FunctionDef) and node.name == function:
            has_function = True
        if isinstance(node, ast.Import):
            for alias in node.names:
                if alias.name.split(".")[0] not in ALLOWED_IMPORTS:
                    raise ToolSandboxError(f"forbidden import: {alias.name}")
        if isinstance(node, ast.ImportFrom):
            module = (node.module or "").split(".")[0]
            if module not in ALLOWED_IMPORTS:
                raise ToolSandboxError(f"forbidden import: {node.module}")
        if isinstance(node, ast.Name) and node.id in FORBIDDEN_NAMES:
            raise ToolSandboxError(f"forbidden name: {node.id}")
        if isinstance(node, ast.Attribute) and node.attr.startswith("__"):
            raise ToolSandboxError(f"forbidden attribute: {node.attr}")
        if isinstance(node, ast.Call) and isinstance(node.func, ast.Name):
            if node.func.id in FORBIDDEN_CALLS:
                raise ToolSandboxError(f"forbidden call: {node.func.id}")
    if not has_function:
        raise ToolSandboxError(f"{function} function is missing")


HARNESS = r"""
import json
import sys

data = json.load(sys.stdin)
code = data["code"]
tests = data["tests"]
function = data.get("function", "add_minutes")
allowed = {"datetime", "_strptime", "re", "time"}


def _import(name, *args, **kwargs):
    if name.split(".")[0] not in allowed:
        raise ImportError(name)
    return __import__(name, *args, **kwargs)


safe = {
    "int": int, "str": str, "len": len, "divmod": divmod, "range": range,
    "map": map, "filter": filter, "list": list, "tuple": tuple,
    "dict": dict, "set": set, "enumerate": enumerate, "zip": zip,
    "sum": sum, "min": min, "max": max, "abs": abs, "sorted": sorted,
    "bool": bool, "float": float, "round": round,
    "ValueError": ValueError, "Exception": Exception, "print": print,
    "__import__": _import,
}
namespace = {"__builtins__": safe}
try:
    exec(compile(code, "<tool>", "exec"), namespace)
    fn = namespace[function]
except Exception as exc:
    print(json.dumps({"error": f"{type(exc).__name__}: {exc}"}))
    sys.exit(0)

failures = []
for item in tests:
    args = item["args"]
    expected = item["expected"]
    try:
        got = fn(*args)
        ok = got == expected
    except Exception as exc:
        got = f"{type(exc).__name__}: {exc}"
        ok = False
    if not ok:
        failures.append({"args": args, "expected": expected, "got": got})
print(json.dumps({"passed": len(tests) - len(failures),
                  "total": len(tests), "failures": failures[:5]}))
"""


def run_tests(code: str, tests: list[dict], timeout: int = 15,
              function: str = "add_minutes") -> dict:
    static_check(code, function)
    try:
        proc = subprocess.run(
            [sys.executable, "-I", "-c", HARNESS],
            input=json.dumps({"code": code, "tests": tests,
                              "function": function}),
            capture_output=True, text=True, encoding="utf-8", errors="replace",
            timeout=timeout)
    except subprocess.TimeoutExpired as exc:
        raise ToolSandboxError(f"sandbox timeout after {timeout}s") from exc
    if proc.returncode != 0:
        raise ToolSandboxError(
            f"sandbox failed: {(proc.stderr or proc.stdout)[-500:]}")
    try:
        result = json.loads(proc.stdout.strip().splitlines()[-1])
    except (ValueError, IndexError) as exc:
        raise ToolSandboxError(f"bad sandbox output: {proc.stdout[-300:]}") from exc
    if result.get("error"):
        raise ToolSandboxError(result["error"])
    return result
