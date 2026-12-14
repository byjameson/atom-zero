"""Cava Agent: repo-level multi-file repair loop.

The model emits one JSON tool call per step. The harness executes it in a
workspace (normally a git worktree), returns the observation, and stops on
``finish`` or when the step budget is exhausted. Tests decide success; a
``finish`` call is never trusted on its own.

Usage:
  python research/cava_repo_agent.py \
    --workspace tmp/cava_eval/task1 --issue task1/issue.md \
    --test-cmd "python -m pytest tests/test_task1.py -q" \
    --out tmp/cava_eval/task1/trace.json
"""
from __future__ import annotations

import argparse
import ast
import json
import os
import re
import shlex
import sys
import time
from pathlib import Path

import httpx

ROOT = Path(__file__).resolve().parents[1]
for path in (ROOT, ROOT / "src"):
    if str(path) not in sys.path:
        sys.path.insert(0, str(path))

from research.structured_controller import (  # noqa: E402
    ToolError,
    ToolSession,
    parse_tool_call,
)

SYSTEM = """You are Cava Agent, a careful repository maintainer.
Reply with exactly one JSON object per step and no prose.

Tools:
- read_file: {"tool":"read_file","args":{"path":"src/module.py"}}
- search: {"tool":"search","args":{"pattern":"needle","glob":"*.py"}}
- append_file: {"tool":"append_file","args":{"path":"src/module.py","content":"\ndef new_function(...):\n    ..."}}
- apply_patch: {"tool":"apply_patch","args":{"path":"src/module.py","find":"old text","replace":"new text"}}
  or {"tool":"apply_patch","args":{"path":"src/module.py","content":"<complete file>"}}
- run_tests: {"tool":"run_tests","args":{"command":"python -m pytest tests/test_x.py -q"}}
- finish: {"tool":"finish","args":{"summary":"what changed and which tests passed"}}

Rules:
- Read the issue, the relevant source files and the existing tests before editing.
- Patch every file the issue requires; keep the change minimal.
- Never edit files under tests/ or named test_*.py.
- Prefer small find/replace patches. Use append_file only to add a new
  top-level function at the end of a file; do not rewrite a large file.
- Run the targeted tests after patching. If they fail, read the failure and repair.
- Call finish only after a passing test run."""

MAX_STEPS = 14
MAX_NEW = 512
MAX_PATCH_CHARS = 200_000


class RepoSession(ToolSession):
    """ToolSession with repo-level guards."""

    def __init__(self, workspace: Path, test_timeout: int = 180):
        super().__init__(workspace, test_timeout=test_timeout)
        self.summary = ""

    def apply_patch(self, path: str, content: str | None = None,
                    find: str | None = None, replace: str | None = None) -> dict:
        normalized = path.replace("\\", "/")
        if normalized.startswith("tests/") or "/tests/" in normalized \
                or Path(normalized).name.startswith("test_"):
            raise ToolError("tests are read-only; patch source files only")
        if content is not None and len(content) > MAX_PATCH_CHARS:
            raise ToolError("patch content too large")
        return super().apply_patch(path, content=content, find=find,
                                   replace=replace)

    def run_tests(self, command: str = "python -m pytest -q") -> dict:
        if not re.match(r"^(python3?|py) -m (pytest|unittest)\b", command):
            raise ToolError("only python -m pytest / unittest commands are allowed")
        return super().run_tests(command)

    def append_file(self, path: str, content: str) -> dict:
        normalized = path.replace("\\", "/")
        if normalized.startswith("tests/") or "/tests/" in normalized \
                or Path(normalized).name.startswith("test_"):
            raise ToolError("tests are read-only; patch source files only")
        if len(content) > MAX_PATCH_CHARS:
            raise ToolError("append content too large")
        file = (self.root / normalized).resolve()
        if self.root not in file.parents or not file.is_file():
            raise ToolError(f"not a workspace file: {path}")
        text = file.read_text(encoding="utf-8")
        addition = content if text.endswith("\n") else "\n" + content
        if not addition.endswith("\n"):
            addition += "\n"
        file.write_text(text + addition, encoding="utf-8")
        result = {"path": path, "mode": "append", "bytes": len(content)}
        self.trace.append({"tool": "append_file",
                           "args": {"path": path}, "result": result})
        return result

    def execute(self, call: dict) -> dict:
        if isinstance(call, dict) and call.get("tool") == "append_file":
            args = call.get("args") or {}
            if not isinstance(args, dict) or set(args) - {"path", "content"}:
                raise ToolError("append_file takes exactly path and content")
            return self.append_file(str(args.get("path", "")),
                                    str(args.get("content", "")))
        return super().execute(call)

    def finish(self, summary: str = "") -> dict:
        self.summary = str(summary)[:1000]
        return super().finish(summary)


def tree(workspace: Path, limit: int = 120) -> list[str]:
    out = []
    for path in sorted(workspace.rglob("*")):
        if not path.is_file():
            continue
        rel = path.relative_to(workspace).as_posix()
        if any(part in {".git", "__pycache__", ".pytest_cache", "node_modules"}
               for part in Path(rel).parts):
            continue
        out.append(rel)
        if len(out) >= limit:
            break
    return out


def render_prompt(issue: str, files: list[str], context: str,
                  history: list[dict]) -> str:
    lines = [SYSTEM, "", "ISSUE", issue.strip()]
    if context:
        lines.extend(["", "INITIAL TEST FAILURE AND RELEVANT FILES", context])
    lines.extend(["", "WORKSPACE FILES"])
    lines.extend(files)
    lines.append("")
    lines.append("TRANSCRIPT")
    for item in history:
        role = item["role"]
        if role == "assistant":
            lines.append("assistant: " + item["content"][:3000])
        else:
            lines.append("observation: " + item["content"][:6000])
    lines.append("")
    lines.append("Next step: reply with exactly one JSON tool call.")
    return "\n".join(lines)


def generate(prompt: str, url: str, max_new: int = MAX_NEW) -> str:
    last: Exception | None = None
    for attempt in range(2):
        try:
            response = httpx.post(
                url, json={"prompt": prompt, "max_new": max_new,
                           "temperature": 0.0}, timeout=600.0)
            response.raise_for_status()
            return response.json()["text"]
        except (httpx.HTTPError, KeyError) as exc:
            last = exc
            if attempt == 0:
                time.sleep(30)
    raise RuntimeError(f"model request failed after retries: {last}")


def parse_model_call(raw: str) -> dict:
    """Parse JSON, tolerating Python-style literals from small code models."""
    try:
        return parse_tool_call(raw)
    except ToolError:
        text = str(raw or "").strip()
        fenced = re.search(r"```(?:json|python)?\s*(.*?)```", text,
                           re.DOTALL)
        if fenced:
            text = fenced.group(1).strip()
        start = text.find("{")
        if start < 0:
            raise
        candidate = text[start:]
        try:
            data = ast.literal_eval(candidate)
        except (SyntaxError, ValueError):
            end = candidate.rfind("}")
            if end <= 0:
                raise
            data = ast.literal_eval(candidate[:end + 1])
        if not isinstance(data, dict) or not (
                "tool" in data or "name" in data):
            raise ToolError("no JSON tool call and no Python code answer")
        return data


def build_context(workspace: Path, test_output: str) -> str:
    """Show the failing tests and the source files named in the trace."""
    parts = ["<pytest-output>", test_output[-3500:], "</pytest-output>"]
    seen: set[str] = set()
    for match in re.finditer(r"^([A-Za-z0-9_./\\-]+\.py):(\d+):", test_output, re.M):
        rel = match.group(1).replace("\\", "/").lstrip("./")
        if rel in seen:
            continue
        seen.add(rel)
        path = workspace / rel
        if path.is_file() and path.stat().st_size < 60_000:
            parts.extend([f"<file path=\"{rel}\">",
                          path.read_text(encoding="utf-8", errors="replace"),
                          "</file>"])
    for match in re.finditer(r"FAILED\s+([^\s:]+)::([^\s\[]+)", test_output):
        rel = match.group(1).replace("\\", "/").lstrip("./")
        if rel in seen:
            continue
        seen.add(rel)
        path = workspace / rel
        if path.is_file() and path.stat().st_size < 60_000:
            parts.extend([f"<file path=\"{rel}\">",
                          path.read_text(encoding="utf-8", errors="replace"),
                          "</file>"])
    return "\n".join(parts)


def run(workspace: Path, issue: str, test_cmd: str, url: str,
        max_steps: int = MAX_STEPS, test_timeout: int = 180) -> dict:
    workspace = workspace.resolve()
    session = RepoSession(workspace, test_timeout=test_timeout)
    files = tree(workspace)
    history: list[dict] = []
    steps: list[dict] = []
    error = ""
    baseline = session.run_tests(test_cmd)
    steps.append({"step": 0, "baseline": baseline})
    if baseline.get("passed"):
        return {"workspace": str(workspace), "test_cmd": test_cmd,
                "passed": True, "final_test": baseline, "steps": steps,
                "summary": "already passing", "error": "",
                "model_calls": 0}
    context = build_context(workspace, str(baseline.get("output", "")))
    patched = False
    for step in range(1, max_steps + 1):
        prompt = render_prompt(issue, files, context, history)
        try:
            raw = generate(prompt, url)
        except Exception as exc:  # noqa: BLE001 - record the model failure
            error = f"model failed: {type(exc).__name__}: {exc}"
            steps.append({"step": step, "error": error})
            break
        history.append({"role": "assistant", "content": raw})
        try:
            call = parse_model_call(raw)
        except ToolError as exc:
            error = str(exc)
            steps.append({"step": step, "raw": raw[:2000], "error": error})
            history.append({"role": "observation",
                            "content": f"Tool error: {error}. Reply with one valid JSON object."})
            continue
        tool = call.get("tool")
        if tool == "run_tests" and not patched:
            observation = "No patch yet. Read the failing tests, patch the source, then run tests."
            steps.append({"step": step, "call": call, "rejected": observation})
            history.append({"role": "observation", "content": observation})
            continue
        if tool == "finish":
            final = session.run_tests(test_cmd)
            if final.get("passed"):
                session.finish(str((call.get("args") or {}).get("summary", "")))
                steps.append({"step": step, "call": call, "result": final})
                break
            observation = ("finish rejected: the tests still fail. Read the failure "
                           "and patch the source again.\n"
                           + str(final.get("output", ""))[-3000:])
            steps.append({"step": step, "call": call, "rejected": observation})
            history.append({"role": "observation", "content": observation})
            continue
        try:
            result = session.execute(call)
        except ToolError as exc:
            error = str(exc)
            steps.append({"step": step, "raw": raw[:2000], "error": error})
            history.append({"role": "observation",
                            "content": f"Tool error: {error}"})
            continue
        if tool in ("apply_patch", "append_file"):
            patched = True
        steps.append({"step": step, "call": call, "result": result})
        history.append({"role": "observation",
                        "content": json.dumps(result, ensure_ascii=False)[:6000]})
        error = ""
    final = session.run_tests(test_cmd)
    return {
        "workspace": str(workspace),
        "test_cmd": test_cmd,
        "passed": bool(final.get("passed")),
        "final_test": final,
        "steps": steps,
        "summary": session.summary,
        "error": error,
        "model_calls": sum(1 for s in steps if "call" in s),
    }


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--workspace", required=True)
    parser.add_argument("--issue", required=True)
    parser.add_argument("--test-cmd", required=True)
    parser.add_argument("--url", default=os.environ.get(
        "ATOMZERO_GENERATE_URL",
        "https://cant-actress-telecharger-solomon.trycloudflare.com/generate"))
    parser.add_argument("--max-steps", type=int, default=MAX_STEPS)
    parser.add_argument("--test-timeout", type=int, default=180)
    parser.add_argument("--out", default="")
    args = parser.parse_args(argv)
    issue = Path(args.issue).read_text(encoding="utf-8")
    result = run(Path(args.workspace), issue, args.test_cmd, args.url,
                 max_steps=args.max_steps, test_timeout=args.test_timeout)
    text = json.dumps(result, indent=2, ensure_ascii=False)
    if args.out:
        Path(args.out).parent.mkdir(parents=True, exist_ok=True)
        Path(args.out).write_text(text, encoding="utf-8")
    print(text[:4000])
    return 0 if result["passed"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
