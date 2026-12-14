"""Collect full teacher tool-call trajectories for v37.

The teacher is a local Qwen/Qwen2.5-1.5B-Instruct (4-bit nf4, greedy).  Each
task starts as a disposable directory on the Ubuntu VM containing only
``buggy.py`` and ``test_buggy.py``.  The teacher sees the training SYSTEM
contract and the task, and every turn must be exactly one fenced bash command.
Commands are executed on the VM with a 30 second timeout and the real exit code
and output are fed back.  At most 8 turns are allowed.  Every trajectory is
kept, including failed ones.  A hidden pytest run after every turn records
whether the tests pass; it is never shown to the teacher.
"""
from __future__ import annotations

import argparse
import base64
import hashlib
import json
import re
import shlex
import subprocess
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]

SYSTEM = """You are Atom Zero, a terminal agent.
Respond with exactly one bash command for the next step.
Put the command inside a ```bash fenced block, with no other text.
Inspect files and run tests before editing. When the task is complete, run:
echo COMPLETE_TASK_AND_SUBMIT_FINAL_OUTPUT
Do not use network access. Never use placeholders such as "$@" or "<path>";
use discovered real paths.
The test runner on this machine is:
`/home/byjameson/atom-zero/.venv/bin/python -m pytest test_buggy.py -q`"""

FENCE = re.compile(r"```(?:bash|sh)?\s*\n?(.*?)```", re.DOTALL | re.IGNORECASE)
COMPLETE = "echo COMPLETE_TASK_AND_SUBMIT_FINAL_OUTPUT"
HEREDOC_HINT = """When a fix changes more than one line, rewrite the whole file with a
quoted heredoc instead of repeating single-line substitutions:
cat > buggy.py <<'PY'
<entire corrected file>
PY
Prefer one complete rewrite over several sed edits when two or more lines must
change."""

REPO_SYSTEM = """You are Atom Zero, a terminal agent working inside a small Python repository.
Respond with exactly one bash command for the next step.
Put the command inside a ```bash fenced block, with no other text.
Inspect the repository and its tests before editing.
The test runner from the repository root is:
`/home/byjameson/atom-zero/.venv/bin/python -m pytest -q`
When a fix changes more than one line, rewrite the whole file with a quoted
heredoc. Run the tests again after the rewrite.
When all tests pass, run: echo COMPLETE_TASK_AND_SUBMIT_FINAL_OUTPUT
Do not use network access. Never use placeholders such as "$@" or "<path>";
use discovered real paths."""

REPO_SCAFFOLD = (
    "ls -la",
    "find . -maxdepth 3 -type f | sort | head -60",
    "cat README.md 2>/dev/null | head -80",
    "/home/byjameson/atom-zero/.venv/bin/python -m pytest -q",
)


def norm(text: str) -> str:
    return " ".join((text or "").split())


def parse_fenced(text: str,
                 allow_extra_fences: bool = False
                 ) -> tuple[str | None, str | None, int, bool]:
    matches = FENCE.findall(text)
    stripped = text.strip()
    outside = not (stripped.startswith("```") and stripped.endswith("```"))
    if not matches:
        return None, "no_fence", 0, outside
    extra = len(matches) - 1
    if not allow_extra_fences:
        if len(matches) != 1:
            return None, "not_exactly_one_fence", extra, outside
        if outside:
            return None, "text_outside_fence", extra, outside
    command = matches[0].strip()
    if not command:
        return None, "empty_command", extra, outside
    return command, None, extra, outside


def task_prompt(name: str, repo_mode: bool = False) -> str:
    if repo_mode:
        return "Make the test suite in this repository pass."
    return f"Fix {name} in buggy.py so all tests in test_buggy.py pass."


SHOT = "cat buggy.py"


def state_prompt(name: str, history: list[tuple[str, str]],
                 style: str = "embedded", repo_mode: bool = False,
                 plan_text: str = "") -> str:
    if repo_mode:
        history = [(command, output[:1500])
                   for command, output in history[-3:]]
    text = SYSTEM + "\n\nTask:\n" + task_prompt(name, repo_mode)
    if plan_text:
        text += "\n\nPlanner findings (deterministic):\n" + plan_text
    if history:
        text += "\n\nPrevious steps:\n" + "\n\n".join(
            f"Command:\n{command}\nOutput:\n{output}"
            for command, output in history)
    if style == "fewshot":
        text += ("\n\nExample reply:\n```bash\n"
                 f"{SHOT}\n```")
    elif style != "embedded":
        raise SystemExit(f"unknown prompt style: {style}")
    return text + "\n\nAssistant:"


def run(cmd: list[str], timeout: int = 90) -> subprocess.CompletedProcess:
    return subprocess.run(cmd, capture_output=True, text=True, encoding="utf-8",
                          errors="replace", timeout=timeout)


def build_repo_plan(vm, task_name: str, scaffold_outputs: dict[str, str],
                    timeout: int) -> tuple[str, list[str]]:
    """Deterministic file map: failing tests, traceback targets, file contents."""
    find_out = scaffold_outputs.get(
        "find . -maxdepth 3 -type f | sort | head -60", "")
    pytest_out = scaffold_outputs.get(
        "/home/byjameson/atom-zero/.venv/bin/python -m pytest -q", "")
    files = [line.strip() for line in find_out.splitlines() if line.strip()]
    files = [f[2:] if f.startswith("./") else f for f in files]

    failing = []
    for line in pytest_out.splitlines():
        match = re.match(r"FAILED\s+(\S+)", line.strip())
        if match:
            failing.append(match.group(1))

    targets: list[str] = []
    for path, _line in re.findall(r"^([A-Za-z0-9_./-]+\.py):(\d+):",
                                  pytest_out, re.M):
        path = path[2:] if path.startswith("./") else path
        if path.startswith("tests/") or path.startswith("test_"):
            continue
        if path in files and path not in targets:
            targets.append(path)

    if not targets:
        for test in failing[:2]:
            test_file = test.split("::")[0]
            _code, out, _err = vm.execute(
                task_name, f"cat {shlex.quote(test_file)}", timeout)
            for module in re.findall(r"^(?:from|import)\s+([A-Za-z_][\w.]*)",
                                     out, re.M):
                parts = module.split(".")
                candidates = ["/".join(parts) + ".py"]
                if len(parts) > 1:
                    candidates.append(parts[0] + "/__init__.py")
                for candidate in candidates:
                    if candidate in files and "tests/" not in candidate:
                        if candidate not in targets:
                            targets.append(candidate)
                        break

    targets = targets[:2]
    parts = [
        "Repository files: " + ", ".join(files[:30]),
        "Test command: /home/byjameson/atom-zero/.venv/bin/python -m pytest -q",
        "Failing tests: " + (", ".join(failing[:6]) or "see pytest output"),
        "Likely source targets: " + (", ".join(targets) or "unknown"),
        "Do not edit tests; fix the source modules.",
    ]
    for target in targets:
        _code, out, _err = vm.execute(
            task_name, f"cat {shlex.quote(target)}", timeout)
        parts.append(f"\n--- {target} ---\n" + out[:2500])
    seen: set[str] = set()
    for test in failing[:2]:
        test_file = test.split("::")[0]
        if test_file in seen:
            continue
        seen.add(test_file)
        _code, out, _err = vm.execute(
            task_name, f"cat {shlex.quote(test_file)}", timeout)
        parts.append(f"\n--- {test_file} ---\n" + out[:1500])
    return "\n".join(parts), targets


class VM:
    def __init__(self, user: str, host: str, key: str | None,
                 remote_root: str):
        self.user = user
        self.host = host
        self.remote_root = remote_root
        self.base = ["ssh", "-o", "BatchMode=yes", "-o",
                     "StrictHostKeyChecking=no"]
        self.scp = ["scp", "-q", "-o", "BatchMode=yes", "-o",
                    "StrictHostKeyChecking=no"]
        if key:
            self.base += ["-i", key]
            self.scp += ["-i", key]
        self.target = f"{user}@{host}"

    def ssh(self, script: str, timeout: int = 90) -> subprocess.CompletedProcess:
        return run(self.base + [self.target, script], timeout=timeout)

    def setup(self, tasks: list[dict], repo_mode: bool = False) -> None:
        script = (
            f"rm -rf {shlex.quote(self.remote_root)} && "
            f"mkdir -p {shlex.quote(self.remote_root)}/bin && "
            "ln -sf /home/byjameson/atom-zero/.venv/bin/python "
            f"{shlex.quote(self.remote_root)}/bin/python && "
            f"mkdir -p {shlex.quote(self.remote_root)}/logs")
        result = self.ssh(script, timeout=30)
        if result.returncode != 0:
            raise SystemExit(f"VM setup failed: {result.stderr}")
        for task in tasks:
            task_dir = f"{self.remote_root}/{task['name']}"
            self.ssh(f"mkdir -p {shlex.quote(task_dir)}", timeout=30)
            if repo_mode:
                for entry in sorted(task["dir"].iterdir()):
                    result = run(
                        self.scp + ["-r", str(entry),
                                    f"{self.target}:{task_dir}/"],
                        timeout=180)
                    if result.returncode != 0:
                        raise SystemExit(
                            f"scp failed for {task['name']}/{entry.name}: "
                            f"{result.stderr}")
                pristine = f"{task_dir}_pristine"
                result = self.ssh(
                    f"rm -rf {shlex.quote(pristine)} && "
                    f"cp -a {shlex.quote(task_dir)} {shlex.quote(pristine)}",
                    timeout=30)
                if result.returncode != 0:
                    raise SystemExit(
                        f"pristine copy failed for {task['name']}: "
                        f"{result.stderr}")
                continue
            files = [str(task["dir"] / "buggy.py"),
                     str(task["dir"] / "test_buggy.py")]
            result = run(self.scp + files + [f"{self.target}:{task_dir}/"],
                         timeout=60)
            if result.returncode != 0:
                raise SystemExit(
                    f"scp failed for {task['name']}: {result.stderr}")

    def execute(self, task_name: str, command: str,
                timeout: int = 30) -> tuple[int | None, str, str | None]:
        task_dir = shlex.quote(f"{self.remote_root}/{task_name}")
        payload = base64.b64encode(command.encode("utf-8")).decode("ascii")
        script = (
            "export PATH="
            f"{shlex.quote(self.remote_root)}/bin:"
            "/home/byjameson/atom-zero/.venv/bin:$PATH; "
            f"cd {task_dir} && "
            f"echo {payload} | base64 -d > /tmp/atom_v37_cmd.sh && "
            f"timeout {timeout} bash /tmp/atom_v37_cmd.sh")
        try:
            result = run(self.base + [self.target, script], timeout=timeout + 45)
        except subprocess.TimeoutExpired:
            return None, f"ssh transport timeout after {timeout + 45}s", \
                "transport_timeout"
        output = (result.stdout or "") + (result.stderr or "")
        if result.returncode == 255 and "ssh:" in (result.stderr or "").lower():
            return None, output, "ssh_error"
        return result.returncode, output, None

    def verify(self, task_name: str, timeout: int = 30,
               repo_mode: bool = False
               ) -> tuple[bool, str]:
        task_dir = shlex.quote(f"{self.remote_root}/{task_name}")
        if repo_mode:
            pristine = shlex.quote(
                f"{self.remote_root}/{task_name}_pristine")
            script = (
                f"cd {task_dir} && rm -rf .verify_tests && "
                f"cp -a {pristine}/tests .verify_tests && "
                "timeout 30 /home/byjameson/atom-zero/.venv/bin/python "
                "-m pytest .verify_tests -q 2>&1")
        else:
            script = (
                f"cd {task_dir} && "
                "timeout 30 /home/byjameson/atom-zero/.venv/bin/python "
                "-m pytest test_buggy.py -q 2>&1")
        try:
            result = self.ssh(script, timeout=timeout + 30)
        except subprocess.TimeoutExpired:
            return False, "verify timeout"
        return result.returncode == 0, (result.stdout or "") + (
            result.stderr or "")

    def source(self, task_name: str) -> str:
        task_dir = shlex.quote(f"{self.remote_root}/{task_name}")
        try:
            result = self.ssh(f"cd {task_dir} && cat buggy.py 2>&1",
                              timeout=30)
        except subprocess.TimeoutExpired:
            return "<cat timeout>"
        return (result.stdout or "") + (result.stderr or "")


def teacher_generate(model, tokenizer, prompt: str, max_new: int,
                     temperature: float = 0.0) -> str:
    import torch

    text = tokenizer.apply_chat_template(
        [{"role": "user", "content": prompt}], tokenize=False,
        add_generation_prompt=True)
    inputs = tokenizer(text, return_tensors="pt").to(model.device)
    kwargs = {
        "max_new_tokens": max_new,
        "pad_token_id": tokenizer.eos_token_id,
    }
    if temperature > 0:
        kwargs.update({"do_sample": True, "temperature": temperature,
                       "top_p": 0.95})
    else:
        kwargs["do_sample"] = False
    with torch.inference_mode():
        output = model.generate(**inputs, **kwargs)
    return tokenizer.decode(
        output[0][inputs["input_ids"].shape[1]:],
        skip_special_tokens=True).strip()


def sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def load_tasks(tasks_root: Path, repo_mode: bool = False) -> list[dict]:
    tasks = []
    for directory in sorted(tasks_root.iterdir()):
        if not directory.is_dir():
            continue
        required = ("buggy.py", "test_buggy.py", "fixed.py")
        if repo_mode:
            required = ()
        missing = [name for name in required
                   if not (directory / name).is_file()]
        if missing:
            raise SystemExit(f"{directory} missing {missing}")
        tasks.append({"name": directory.name, "dir": directory})
    if not tasks:
        raise SystemExit(f"no tasks under {tasks_root}")
    return tasks


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--model", default="Qwen/Qwen2.5-1.5B-Instruct")
    parser.add_argument("--adapter", default="",
                        help="optional PEFT adapter for rollout evaluation")
    parser.add_argument("--tasks-root",
                        default=str(ROOT / "data" / "terminal_tool_v37"
                                    / "tasks"))
    parser.add_argument("--out-dir",
                        default=str(ROOT / "data" / "terminal_tool_v37"))
    parser.add_argument("--max-new", type=int, default=192)
    parser.add_argument("--temperature", type=float, default=0.0,
                        help="sampling temperature; 0 keeps greedy decoding")
    parser.add_argument("--max-turns", type=int, default=8)
    parser.add_argument("--prompt-style", choices=("embedded", "fewshot"),
                        default="embedded")
    parser.add_argument("--seed-ls", action="store_true",
                        help="run one real ls -la as a setup observation")
    parser.add_argument("--seed-inspect", action="store_true",
                        help="seed cat buggy.py and cat test_buggy.py")
    parser.add_argument("--allow-extra-fences", action="store_true",
                        help="execute only the first fenced block and record "
                             "the extra fences as a format violation")
    parser.add_argument("--heredoc-hint", action="store_true",
                        help="append the multi-line rewrite hint to SYSTEM")
    parser.add_argument("--repo-mode", action="store_true",
                        help="repo-level scaffold: copy whole repo, discover "
                             "tests, run full pytest")
    parser.add_argument("--planner", action="store_true",
                        help="repo mode: build a deterministic file map and "
                             "show target/test file contents")
    parser.add_argument("--command-timeout", type=int, default=30)
    parser.add_argument("--vm-user", default="byjameson")
    parser.add_argument("--vm-host", default="192.168.121.128")
    parser.add_argument("--vm-key",
                        default=str(Path.home() / ".ssh" / "id_ed25519"))
    parser.add_argument("--remote-root", default="/tmp/atom_v37/run")
    parser.add_argument("--allow-download", action="store_true")
    parser.add_argument("--limit", type=int, default=0)
    args = parser.parse_args(argv)

    global SYSTEM
    if args.repo_mode:
        SYSTEM = REPO_SYSTEM
    elif args.heredoc_hint:
        SYSTEM = SYSTEM + "\n" + HEREDOC_HINT

    tasks = load_tasks(Path(args.tasks_root), args.repo_mode)
    if args.limit:
        tasks = tasks[:args.limit]

    import torch
    from transformers import (AutoModelForCausalLM, AutoTokenizer,
                              BitsAndBytesConfig)

    tokenizer = AutoTokenizer.from_pretrained(
        args.model, local_files_only=not args.allow_download)
    quantization = BitsAndBytesConfig(
        load_in_4bit=True, bnb_4bit_quant_type="nf4",
        bnb_4bit_compute_dtype=torch.float16,
        bnb_4bit_use_double_quant=True)
    model = AutoModelForCausalLM.from_pretrained(
        args.model, quantization_config=quantization, device_map="auto",
        local_files_only=not args.allow_download)
    if args.adapter:
        from peft import PeftModel
        model = PeftModel.from_pretrained(model, args.adapter)
    model.eval()

    vm = VM(args.vm_user, args.vm_host, args.vm_key or None, args.remote_root)
    vm.setup(tasks, args.repo_mode)

    trajectories = []
    for task in tasks:
        name = task["name"]
        initial_ok, initial_out = vm.verify(name, repo_mode=args.repo_mode)
        history: list[tuple[str, str]] = []
        setup_steps = []
        if args.seed_ls:
            ls_code, ls_out, ls_error = vm.execute(name, "ls -la")
            ls_shown = ls_out[:4000]
            history.append(("ls -la", ls_shown))
            setup_steps.append({
                "command": "ls -la",
                "exit_code": ls_code,
                "output": ls_shown,
                "ssh_error": ls_error,
            })
        if args.seed_inspect:
            for seed_cmd in ("cat buggy.py", "cat test_buggy.py"):
                seed_code, seed_out, seed_error = vm.execute(name, seed_cmd)
                seed_shown = seed_out[:4000]
                history.append((seed_cmd, seed_shown))
                setup_steps.append({
                    "command": seed_cmd,
                    "exit_code": seed_code,
                    "output": seed_shown,
                    "ssh_error": seed_error,
                })
        plan_text = ""
        if args.repo_mode:
            scaffold_outputs = {}
            for scaffold_cmd in REPO_SCAFFOLD:
                code, out, err = vm.execute(
                    name, scaffold_cmd, args.command_timeout)
                shown = out[:4000]
                scaffold_outputs[scaffold_cmd] = shown
                history.append((scaffold_cmd, shown))
                setup_steps.append({
                    "command": scaffold_cmd,
                    "exit_code": code,
                    "output": shown,
                    "ssh_error": err,
                })
            if args.planner:
                plan_text, _targets = build_repo_plan(
                    vm, name, scaffold_outputs, args.command_timeout)
        steps = []
        marker_seen = False
        parse_error = None
        transport_error = None
        for turn in range(1, args.max_turns + 1):
            prompt = state_prompt(name, history, args.prompt_style,
                                  args.repo_mode, plan_text)
            raw = teacher_generate(model, tokenizer, prompt, args.max_new,
                                   args.temperature)
            command, error, extra, outside = parse_fenced(
                raw, args.allow_extra_fences)
            step = {
                "task": name,
                "turn": turn,
                "prompt": prompt,
                "history": [{"command": c, "output": o}
                            for c, o in history],
                "model_text": raw,
                "parsed_command": command,
                "parse_error": error,
                "extra_fences": extra,
                "text_outside_fence": outside,
                "format_violation": (error or
                                     ("extra_fences" if extra else None) or
                                     ("text_outside_fence" if outside else None)),
                "exit_code": None,
                "output": None,
                "output_truncated": False,
                "tests_passed_after": None,
                "ssh_error": None,
            }
            if command is None:
                parse_error = error
                steps.append(step)
                print(f"{name} turn {turn}: parse_error={error}", flush=True)
                break
            exit_code, output, ssh_error = vm.execute(
                name, command, args.command_timeout)
            truncated = len(output) > 4000
            shown = output[:4000] + ("\n[output truncated at 4000 chars]"
                                     if truncated else "")
            step.update({
                "exit_code": exit_code,
                "output": shown,
                "output_truncated": truncated,
                "ssh_error": ssh_error,
            })
            if ssh_error:
                transport_error = ssh_error
            passed, verify_out = vm.verify(name,
                                           repo_mode=args.repo_mode)
            step["tests_passed_after"] = passed
            step["verify_output"] = verify_out[:1000]
            steps.append(step)
            history.append((command, shown))
            print(f"{name} turn {turn}: cmd={command!r} "
                  f"exit={exit_code} pass={passed}", flush=True)
            if norm(command) == COMPLETE:
                marker_seen = True
                break
            if transport_error:
                break

        final_passed, final_verify = vm.verify(
            name, repo_mode=args.repo_mode)
        final_source = vm.source(name)
        if parse_error:
            status = "parse_error"
        elif transport_error:
            status = "transport_error"
        elif marker_seen and final_passed:
            status = "passed"
        elif final_passed:
            status = "unmarked_pass"
        elif len(steps) >= args.max_turns:
            status = "turn_limit"
        else:
            status = "tests_failed"
        trajectories.append({
            "task": name,
            "task_prompt": task_prompt(name, args.repo_mode),
            "plan_text": plan_text,
            "system": SYSTEM,
            "prompt_style": args.prompt_style,
            "history_modes": "live",
            "teacher": {
                "model": args.model,
                "quantization": "4-bit nf4",
                "decoding": "greedy",
                "max_new_tokens": args.max_new,
            },
            "vm": {
                "user": args.vm_user,
                "host": args.vm_host,
                "remote_root": args.remote_root,
                "python": "/home/byjameson/atom-zero/.venv/bin/python",
                "command_timeout_seconds": args.command_timeout,
            },
            "initial_tests_passed": initial_ok,
            "initial_verify_output": initial_out[:1000],
            "setup_steps": setup_steps,
            "steps": steps,
            "turns_used": len(steps),
            "marker_seen": marker_seen,
            "parse_error": parse_error,
            "transport_error": transport_error,
            "tests_passed": final_passed,
            "final_verify_output": final_verify[:1000],
            "final_source": final_source,
            "status": status,
        })
        print(f"{name}: status={status} pass={final_passed} "
              f"turns={len(steps)}", flush=True)

    out = Path(args.out_dir)
    out.mkdir(parents=True, exist_ok=True)
    transcripts_path = out / "transcripts.jsonl"
    transcripts_path.write_text(
        "".join(json.dumps(row, ensure_ascii=False) + "\n"
                for row in trajectories),
        encoding="utf-8", newline="\n")
    summary = {
        "teacher_model": args.model,
        "quantization": "4-bit nf4 (double quant, float16 compute)",
        "decoding": "greedy (do_sample=False)",
        "max_new_tokens": args.max_new,
        "prompt_style": args.prompt_style,
        "seed_ls": bool(args.seed_ls),
        "parse_policy": ("first_fence" if args.allow_extra_fences
                         else "strict_single_fence"),
        "max_turns": args.max_turns,
        "command_timeout_seconds": args.command_timeout,
        "tasks": [row["task"] for row in trajectories],
        "transcripts": len(trajectories),
        "kept": len(trajectories),
        "passed": sum(1 for row in trajectories if row["tests_passed"]),
        "failed": sum(1 for row in trajectories if not row["tests_passed"]),
        "marker_seen": sum(1 for row in trajectories if row["marker_seen"]),
        "parse_errors": sum(1 for row in trajectories
                            if row["parse_error"]),
        "format_violations": sum(
            1 for row in trajectories for step in row["steps"]
            if step.get("format_violation")),
        "status_counts": {
            status: sum(1 for row in trajectories
                        if row["status"] == status)
            for status in sorted({row["status"] for row in trajectories})
        },
        "transcripts_path": str(transcripts_path),
        "transcripts_sha256": sha256(transcripts_path),
        "created_at": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
    }
    (out / "transcripts_summary.json").write_text(
        json.dumps(summary, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(summary, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
