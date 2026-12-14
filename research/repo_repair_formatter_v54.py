"""v54: constrained repair formatter for repo tasks.

The model never emits shell commands. Given a planner-selected target file,
function and failing test, it replies with exactly one ```python fenced block
containing the corrected function definition(s). The harness parses the block
with ast, checks names/signatures and applies it deterministically. Visible
pytest is run after each attempt; the final score uses pristine hidden tests.
"""
from __future__ import annotations

import argparse
import ast
import base64
import hashlib
import json
import re
import shlex
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from research.generate_teacher_loop_v37 import (  # noqa: E402
    REPO_SCAFFOLD, VM, build_repo_plan, load_tasks, teacher_generate)

PYTEST = "/home/byjameson/atom-zero/.venv/bin/python -m pytest -q"

SYSTEM = """You are Atom Zero, a careful Python repair assistant.
You receive one failing test, its error output and an existing function.
Reply with exactly one ```python fenced block containing the complete corrected
function definition(s). No prose, no shell commands. Keep the same function
name and parameter names. Do not edit tests."""


def sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def rel(path: Path) -> str:
    return path.resolve().relative_to(ROOT).as_posix()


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


def choose_function(text: str, trace_lines: list[int],
                    test_text: str) -> dict | None:
    funcs = functions_in(text)
    if not funcs:
        return None
    for line in trace_lines:
        matches = [f for f in funcs if f["lineno"] <= line <= f["end"]]
        if matches:
            return matches[-1]
    for func in funcs:
        if re.search(r"\b" + re.escape(func["name"]) + r"\s*\(", test_text):
            return func
    return funcs[0]


def apply_rewrite(file_text: str, raw: str) -> tuple[str, list[str]]:
    matches = re.findall(r"```(?:python|py)\s*\n?(.*?)```", raw,
                         re.DOTALL | re.IGNORECASE)
    if len(matches) != 1:
        raise ValueError("need exactly one ```python fenced block")
    code = matches[0].strip()
    try:
        tree = ast.parse(code)
    except SyntaxError as exc:
        raise ValueError(f"python syntax error: {exc.msg}") from exc
    nodes = [node for node in tree.body
             if isinstance(node, ast.FunctionDef)]
    if not nodes or len(nodes) != len(tree.body):
        raise ValueError("block must contain only function definitions")
    existing = {f["name"]: f for f in functions_in(file_text)}
    edits = []
    for node in nodes:
        if node.name not in existing:
            raise ValueError(f"unknown function: {node.name}")
        old = existing[node.name]
        old_args = [arg.arg for arg in old["node"].args.args]
        new_args = [arg.arg for arg in node.args.args]
        if old_args != new_args:
            raise ValueError(f"signature changed for {node.name}")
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
    return new_text, [node.name for node in nodes]


def write_remote(vm: VM, task: str, path: str, content: str) -> None:
    encoded = base64.b64encode(content.encode("utf-8")).decode("ascii")
    script = (f"cd {shlex.quote(vm.remote_root + '/' + task)} && "
              f"echo {encoded} | base64 -d > {shlex.quote(path)}")
    result = vm.ssh(script, timeout=30)
    if result.returncode != 0:
        raise RuntimeError(f"write failed: {result.stderr}")


def build_prompt(task: str, target: str, function: dict, file_text: str,
                 test_file: str, test_text: str, error: str,
                 plan: str, feedback: str) -> str:
    source = ast.get_source_segment(file_text, function["node"])
    return f"""{SYSTEM}

Task: make the test suite in this repository pass.

Planner file map:
{plan}

Target file: {target}
Existing function to repair: {function['name']}

<function>
{source}
</function>

Failing test file: {test_file}
<test>
{test_text[:2200]}
</test>

Current pytest error:
<error>
{error[-1800:]}
</error>

{feedback}

Reply now with exactly one ```python fenced block containing the complete
corrected function definition(s). Same function name and parameters; no shell
commands."""


def run(args) -> int:
    tasks = load_tasks(Path(args.tasks_root), repo_mode=True)
    if args.limit:
        tasks = tasks[:args.limit]

    vm = VM(args.vm_user, args.vm_host, args.vm_key or None, args.remote_root)
    vm.setup(tasks, repo_mode=True)

    import torch
    from peft import PeftModel
    from transformers import (AutoModelForCausalLM, AutoTokenizer,
                              BitsAndBytesConfig)

    tokenizer = AutoTokenizer.from_pretrained(args.model)
    quantization = BitsAndBytesConfig(
        load_in_4bit=True, bnb_4bit_quant_type="nf4",
        bnb_4bit_compute_dtype=torch.float16,
        bnb_4bit_use_double_quant=True)
    model = AutoModelForCausalLM.from_pretrained(
        args.model, quantization_config=quantization, device_map="auto")
    model = PeftModel.from_pretrained(model, args.adapter)
    model.eval()

    trajectories = []
    for task in tasks:
        name = task["name"]
        scaffold = {}
        for command in REPO_SCAFFOLD:
            _code, output, _err = vm.execute(
                name, command, args.command_timeout)
            scaffold[command] = output
        plan, plan_targets = build_repo_plan(
            vm, name, scaffold, args.command_timeout)
        py_out = scaffold[PYTEST]
        failing, trace = parse_pytest(py_out)
        files = [line.strip()[2:] if line.strip().startswith("./")
                 else line.strip()
                 for line in scaffold[REPO_SCAFFOLD[1]].splitlines()
                 if line.strip()]

        attempts = []
        visible_green = False
        feedback = ""
        for attempt in range(1, args.max_attempts + 1):
            target = None
            file_text = ""
            function = None
            candidates: list[str] = []
            for path, _line in trace:
                if path in files and "tests/" not in path and path not in candidates:
                    candidates.append(path)
            for path in plan_targets:
                if path in files and path not in candidates:
                    candidates.append(path)
            for path in files:
                if path.endswith(".py") and "tests/" not in path \
                        and path not in candidates:
                    candidates.append(path)
            test_file = failing[0].split("::")[0] if failing else ""
            _c, test_text, _e = (vm.execute(name, f"cat {shlex.quote(test_file)}",
                                            args.command_timeout)
                                 if test_file else (0, "", ""))
            for path in candidates:
                _code, text, _err = vm.execute(
                    name, f"cat {shlex.quote(path)}", args.command_timeout)
                try:
                    funcs = functions_in(text)
                except SyntaxError:
                    continue
                if not funcs:
                    continue
                lines = [line for p, line in trace if p == path]
                chosen = choose_function(text, lines, test_text)
                if chosen:
                    target, file_text, function = path, text, chosen
                    break
            if not function:
                attempts.append({"attempt": attempt, "error": "no target function",
                                 "raw": None})
                break

            prompt = build_prompt(name, target, function, file_text,
                                  test_file, test_text, py_out, plan, feedback)
            started = time.time()
            raw = teacher_generate(model, tokenizer, prompt,
                                   args.max_new, 0.0)
            record = {"attempt": attempt, "target": target,
                      "function": function["name"], "prompt": prompt,
                      "raw": raw, "elapsed_sec": round(time.time() - started, 1)}
            try:
                new_text, applied = apply_rewrite(file_text, raw)
                write_remote(vm, name, target, new_text)
                record["applied"] = applied
                feedback = ""
            except ValueError as exc:
                record["apply_error"] = str(exc)
                feedback = (f"Your previous reply was rejected: {exc}. "
                            "Reply again with only a valid ```python block.")
                attempts.append(record)
                continue

            _code, py_out, _err = vm.execute(
                name, PYTEST, args.command_timeout)
            failing, trace = parse_pytest(py_out)
            record["visible_exit"] = _code
            record["visible_tail"] = py_out[-1200:]
            attempts.append(record)
            if _code == 0:
                visible_green = True
                break

        hidden_ok, hidden_out = vm.verify(name, repo_mode=True)
        status = "passed" if hidden_ok else "failed"
        trajectories.append({
            "task": name, "status": status, "hidden_ok": hidden_ok,
            "visible_green": visible_green, "initial_failing": failing,
            "plan": plan, "plan_targets": plan_targets,
            "attempts": attempts, "hidden_tail": hidden_out[-1200:],
        })
        print(f"{name}: status={status} hidden={hidden_ok} "
              f"attempts={len(attempts)}", flush=True)

    out = Path(args.out_dir)
    out.mkdir(parents=True, exist_ok=True)
    path = out / "transcripts.jsonl"
    path.write_text("".join(json.dumps(row, ensure_ascii=False) + "\n"
                            for row in trajectories),
                    encoding="utf-8", newline="\n")
    summary = {
        "model": args.model, "adapter": args.adapter,
        "adapter_sha256": sha256(Path(args.adapter) / "adapter_model.safetensors")
        if (Path(args.adapter) / "adapter_model.safetensors").is_file() else None,
        "max_attempts": args.max_attempts, "max_new_tokens": args.max_new,
        "tasks": [row["task"] for row in trajectories],
        "passed": sum(1 for row in trajectories if row["hidden_ok"]),
        "failed": sum(1 for row in trajectories if not row["hidden_ok"]),
        "status_counts": {},
        "transcripts": len(trajectories),
        "transcripts_path": str(path),
        "transcripts_sha256": sha256(path),
        "created_at": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
    }
    for row in trajectories:
        summary["status_counts"][row["status"]] = \
            summary["status_counts"].get(row["status"], 0) + 1
    (out / "transcripts_summary.json").write_text(
        json.dumps(summary, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(summary, indent=2))
    return 0


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--model", default="Qwen/Qwen2.5-Coder-3B-Instruct")
    parser.add_argument("--adapter", default=str(
        ROOT / "tmp" / "hf_v41" / "v41_3b" / "adapter"))
    parser.add_argument("--tasks-root", default=str(
        ROOT / "data" / "terminal_tool_v51" / "repos"))
    parser.add_argument("--out-dir", default=str(
        ROOT / "data" / "terminal_tool_v54" / "rollout"))
    parser.add_argument("--max-attempts", type=int, default=4)
    parser.add_argument("--max-new", type=int, default=448)
    parser.add_argument("--limit", type=int, default=0)
    parser.add_argument("--command-timeout", type=int, default=30)
    parser.add_argument("--vm-user", default="byjameson")
    parser.add_argument("--vm-host", default="192.168.121.128")
    parser.add_argument("--vm-key", default=str(
        Path.home() / ".ssh" / "id_ed25519"))
    parser.add_argument("--remote-root", default="/tmp/atom_v54/run")
    args = parser.parse_args(argv)
    return run(args)


if __name__ == "__main__":
    raise SystemExit(main())
