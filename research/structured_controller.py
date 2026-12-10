"""Structured, human-gated coding controller.

The model emits one JSON tool call per step. The harness executes it in an
isolated workspace, returns the observation, and stops on ``finish`` or when
the step budget is exhausted. Tools are deliberately small:

    read_file   {"path": "buggy.py"}
    search      {"pattern": "run_length", "glob": "*.py"}
    apply_patch {"path": "buggy.py", "content": "<full file>"}
    apply_patch {"path": "buggy.py", "find": "old", "replace": "new"}
    run_tests   {"command": "python -m pytest test_buggy.py -q"}
    finish      {"summary": "..."}

The controller never merges or pushes. Turning a verified result into a
repository change requires a packet from ``agentzero.agent_bridge`` plus an
approval file whose hash matches the packet; only then does it prepare a git
worktree and run ``agentzero.agent_runner.verify``.

Usage:
  python research/structured_controller.py \
    --task-dir examples/agent_loop_fresh/run_length_encode \
    --policy hf --base byjameson/atom-zero-1.5b \
    --adapter dist/portfolio/adapters/v1 --out tmp/controller_trace.json
"""
from __future__ import annotations

import argparse
import hashlib
import json
import os
import re
import shlex
import shutil
import sys
import tempfile
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "src"))

from atomzero import agent_bridge, agent_runner, sandbox  # noqa: E402

TOOL_SYSTEM = """You are a coding controller. Reply with exactly one JSON
object per step and no prose.

Tools:
- read_file: {"tool":"read_file","args":{"path":"buggy.py"}}
- search: {"tool":"search","args":{"pattern":"needle","glob":"*.py"}}
- apply_patch: {"tool":"apply_patch","args":{"path":"buggy.py","content":"<complete file>"}} or find/replace
- run_tests: {"tool":"run_tests","args":{"command":"python -m pytest test_buggy.py -q"}}
- finish: {"tool":"finish","args":{"summary":"done"}}

Read the target and tests, patch only buggy.py, run the tests, and call finish
only after a passing test run."""

_TOOLS = ("read_file", "search", "apply_patch", "run_tests", "finish")


class ToolError(ValueError):
    pass


def _safe(root: Path, value: str) -> Path:
    path = Path(str(value))
    if path.is_absolute() or ".." in path.parts or not str(path).strip():
        raise ToolError(f"path must be workspace-relative: {value}")
    target = (root / path).resolve()
    if root.resolve() not in target.parents and target != root.resolve():
        raise ToolError(f"path escapes workspace: {value}")
    return target


class ToolSession:
    """Execute bounded tools inside one workspace."""

    def __init__(self, workspace: Path, target_file: str = "buggy.py",
                 test_timeout: int = 120):
        self.root = workspace.resolve()
        self.target_file = target_file
        self.test_timeout = test_timeout
        self.trace: list[dict] = []
        self.finished = False

    def read_file(self, path: str) -> dict:
        file = _safe(self.root, path)
        if not file.is_file():
            raise ToolError(f"not a file: {path}")
        return {"path": path, "content": file.read_text(encoding="utf-8")[:12000]}

    def search(self, pattern: str, glob: str = "*.py") -> dict:
        try:
            regex = re.compile(pattern)
        except re.error as exc:
            raise ToolError(f"invalid pattern: {exc}") from exc
        hits = []
        for file in sorted(self.root.rglob(glob)):
            if not file.is_file():
                continue
            try:
                lines = file.read_text(encoding="utf-8").splitlines()
            except (OSError, UnicodeDecodeError):
                continue
            for number, line in enumerate(lines, 1):
                if regex.search(line):
                    hits.append({
                        "path": str(file.relative_to(self.root)),
                        "line": number,
                        "text": line[:240],
                    })
                    if len(hits) >= 50:
                        return {"hits": hits, "truncated": True}
        return {"hits": hits, "truncated": False}

    def apply_patch(self, path: str, content: str | None = None,
                    find: str | None = None, replace: str | None = None) -> dict:
        file = _safe(self.root, path)
        if content is not None:
            file.parent.mkdir(parents=True, exist_ok=True)
            file.write_text(content, encoding="utf-8")
            return {"path": path, "mode": "write", "bytes": len(content)}
        if find is None or replace is None:
            raise ToolError("apply_patch needs content or find+replace")
        if not file.is_file():
            raise ToolError(f"not a file: {path}")
        text = file.read_text(encoding="utf-8")
        count = text.count(find)
        if count != 1:
            raise ToolError(f"find must match exactly once (matched {count})")
        file.write_text(text.replace(find, replace, 1), encoding="utf-8")
        return {"path": path, "mode": "replace", "matched": count}

    def run_tests(self, command: str = "python -m pytest test_buggy.py -q") -> dict:
        result = sandbox.run_tests(
            self.root,
            command=shlex.split(command, posix=(os.name != "nt")),
            timeout=self.test_timeout)
        return {
            "passed": result["returncode"] == 0,
            "returncode": result["returncode"],
            "tests_passed": result.get("tests_passed", 0),
            "tests_failed": result.get("tests_failed", 0),
            "output": (result.get("stdout_tail", "")
                       + result.get("stderr_tail", ""))[-4000:],
        }

    def finish(self, summary: str = "") -> dict:
        self.finished = True
        return {"summary": str(summary)[:1000], "finished": True}

    def execute(self, call: dict) -> dict:
        if not isinstance(call, dict):
            raise ToolError("tool call must be an object")
        name = call.get("tool") or call.get("name")
        args = call.get("args") or call.get("arguments") or {}
        if name not in _TOOLS:
            raise ToolError(f"unknown tool: {name!r}")
        if not isinstance(args, dict):
            raise ToolError("args must be an object")
        allowed = {
            "read_file": {"path"},
            "search": {"pattern", "glob"},
            "apply_patch": {"path", "content", "find", "replace"},
            "run_tests": {"command"},
            "finish": {"summary"},
        }[name]
        extra = set(args) - allowed
        if extra:
            raise ToolError(f"unexpected args for {name}: {sorted(extra)}")
        result = getattr(self, name)(**args)
        self.trace.append({"tool": name, "args": args, "result": result})
        return result


def parse_tool_call(text: str, allow_truncated_patch: bool = False) -> dict:
    """Parse a JSON tool call; tolerate a fenced code answer as a patch.

    ``allow_truncated_patch`` is for the two-model eval only: the tool model
    picks the action, but the code model supplies the patch body, so a
    ``generate`` cap that cuts the body off must not discard the decision.
    """
    raw = str(text or "").strip()
    fenced = re.search(r"```(?:json)?\s*(.*?)```", raw, re.DOTALL)
    if fenced:
        raw = fenced.group(1).strip()
    start = raw.find("{")
    if start >= 0:
        candidate = raw[start:]
        try:
            # raw_decode stops at the first complete object, so a stray
            # trailing brace from the model does not invalidate the call.
            data, _ = json.JSONDecoder().raw_decode(candidate)
        except json.JSONDecodeError:
            # Small tool models often escape single quotes (\\') even though
            # JSON forbids that escape. Retry with those escapes repaired;
            # the controller still runs the tests before accepting a patch.
            try:
                data, _ = json.JSONDecoder().raw_decode(
                    candidate.replace("\\'", "'"))
            except json.JSONDecodeError:
                data = None
        if isinstance(data, dict):
            if "tool" in data or "name" in data:
                return data
    # Tolerant fallback: a code answer is treated as a full-file patch. The
    # harness still executes the tests before accepting it.
    code = raw
    code_match = re.search(r"```(?:python)?\s*(.*?)```", str(text or ""),
                           re.DOTALL)
    if code_match:
        code = code_match.group(1).strip()
    if code.lstrip().startswith(("def ", "class ", "import ", "from ")):
        return {"tool": "apply_patch",
                "args": {"path": "buggy.py", "content": code + "\n"}}
    if (allow_truncated_patch and "apply_patch" in raw
            and '"path"' in raw):
        match = re.search(r'"path"\s*:\s*"([^"]+)"', raw)
        if match:
            # The code proposer fills this in; the tests still decide.
            return {"tool": "apply_patch",
                    "args": {"path": match.group(1), "content": ""}}
    raise ToolError("no JSON tool call and no Python code answer")


class ScriptedPolicy:
    def __init__(self, calls: list[dict]):
        self.calls = list(calls)
        self.index = 0

    def __call__(self, messages) -> str:
        if self.index >= len(self.calls):
            return json.dumps({"tool": "finish", "args": {"summary": "script end"}})
        call = self.calls[self.index]
        self.index += 1
        return json.dumps(call)


class HFPolicy:
    """Small local model policy; one JSON tool call or code answer per step."""

    def __init__(self, base: str, adapter: str = "", device: str = "cuda",
                 max_new: int = 256):
        import torch
        from transformers import AutoModelForCausalLM, AutoTokenizer

        self.torch = torch
        self.device = device
        self.max_new = max_new
        self.tokenizer = AutoTokenizer.from_pretrained(
            base, trust_remote_code=True)
        # The base repos ship chat_template.jinja as a separate file, which
        # AutoTokenizer does not attach.  Without it apply_chat_template
        # raises and the controller records zero tool steps.
        if not getattr(self.tokenizer, "chat_template", None):
            from pathlib import Path

            template = None
            local = Path(base) / "chat_template.jinja"
            if local.is_file():
                template = local
            else:
                from huggingface_hub import hf_hub_download

                template = Path(hf_hub_download(base, "chat_template.jinja"))
            self.tokenizer.chat_template = template.read_text(
                encoding="utf-8")
        dtype = torch.float32 if device == "cpu" else torch.float16
        self.model = AutoModelForCausalLM.from_pretrained(
            base, torch_dtype=dtype, low_cpu_mem_usage=True,
            trust_remote_code=True)
        if adapter:
            from peft import PeftModel

            self.model = PeftModel.from_pretrained(self.model, adapter)
        self.model.to(device).eval()

    def __call__(self, messages) -> str:
        prompt = self.tokenizer.apply_chat_template(
            messages, tokenize=False, add_generation_prompt=True)
        inputs = self.tokenizer(prompt, return_tensors="pt").to(self.device)
        with self.torch.inference_mode():
            output = self.model.generate(
                **inputs, max_new_tokens=self.max_new, do_sample=False,
                pad_token_id=self.tokenizer.eos_token_id)
        return self.tokenizer.decode(
            output[0][inputs["input_ids"].shape[1]:],
            skip_special_tokens=True)


class Controller:
    def __init__(self, policy, *, max_steps: int = 8,
                 target_file: str = "buggy.py",
                 test_command: str = "python -m pytest test_buggy.py -q",
                 keep: bool = False, patch_provider=None,
                 repair_provider=None, repair_attempts: int = 0,
                 test_timeout: int = 120,
                 allow_truncated_patch: bool = False):
        self.policy = policy
        self.max_steps = max_steps
        self.target_file = target_file
        self.test_command = test_command
        self.test_timeout = test_timeout
        self.allow_truncated_patch = allow_truncated_patch
        self.keep = keep
        # Optional callback (target, current_code, spec) -> code. The tool
        # model chooses apply_patch; this lets a second code model supply the
        # actual patch without changing the tool protocol.
        self.patch_provider = patch_provider
        # Optional callback (target, current_code, spec, test_output) -> code.
        # After a failed test run, the controller can ask the code model for
        # one verified repair; the tests still decide whether it is accepted.
        self.repair_provider = repair_provider
        self.repair_attempts = repair_attempts

    def run(self, source_dir: Path, *, spec: str = "") -> dict:
        workspace = Path(tempfile.mkdtemp(prefix="atomzero-controller-"))
        shutil.copytree(source_dir, workspace, dirs_exist_ok=True)
        session = ToolSession(workspace, self.target_file,
                              test_timeout=self.test_timeout)
        target = workspace / self.target_file
        current = target.read_text(encoding="utf-8") if target.is_file() else ""
        files = sorted(p.name for p in workspace.iterdir() if p.is_file())
        test_file = next(
            (name for name in files if name.startswith("test_")
             and name.endswith(".py")), "test_buggy.py")
        messages = [{"role": "system", "content": TOOL_SYSTEM}]
        messages.append({
            "role": "user",
            "content": (
                f"Task directory: {source_dir.name}\n"
                f"Target file: {self.target_file}\n"
                f"Test file: {test_file}\n"
                f"Files: {', '.join(files)}\n"
                f"Spec:\n{spec or current}\n\n"
                "Start by reading the target file and the tests."),
        })
        error = ""
        parse_errors = []
        repairs_left = self.repair_attempts
        final_code = ""
        try:
            for step in range(1, self.max_steps + 1):
                try:
                    output = self.policy(messages)
                except Exception as exc:  # noqa: BLE001 - report the model failure
                    error = f"policy failed: {type(exc).__name__}: {exc}"
                    break
                messages.append({"role": "assistant", "content": output})
                try:
                    call = parse_tool_call(
                        output,
                        allow_truncated_patch=self.allow_truncated_patch)
                    if (call.get("tool") == "run_tests"
                            and not any(item["tool"] == "apply_patch"
                                        for item in session.trace)):
                        if self.patch_provider is None:
                            raise ToolError(
                                "run_tests requires apply_patch first; "
                                "patch the target file, then run tests")
                        auto_patch = {
                            "tool": "apply_patch",
                            "args": {
                                "path": self.target_file,
                                "content": self.patch_provider(
                                    self.target_file,
                                    target.read_text(encoding="utf-8")
                                    if target.is_file() else "",
                                    spec),
                            },
                        }
                        auto_result = session.execute(auto_patch)
                        messages.append({
                            "role": "user",
                            "content": (
                                "Automatic apply_patch before the first test "
                                "run:\n" + json.dumps(
                                    auto_result, ensure_ascii=False)[:2000]),
                        })
                    if (call.get("tool") == "apply_patch"
                            and self.patch_provider is not None):
                        provider_call = dict(call)
                        provider_args = dict(provider_call.get("args") or {})
                        provider_args.pop("find", None)
                        provider_args.pop("replace", None)
                        provider_args["content"] = self.patch_provider(
                            self.target_file,
                            target.read_text(encoding="utf-8")
                            if target.is_file() else "",
                            spec)
                        provider_call["args"] = provider_args
                        call = provider_call
                    result = session.execute(call)
                    if (call.get("tool") == "run_tests"
                            and not result.get("passed", True)
                            and self.repair_provider is not None
                            and repairs_left > 0):
                        repairs_left -= 1
                        repair_call = {
                            "tool": "apply_patch",
                            "args": {
                                "path": self.target_file,
                                "content": self.repair_provider(
                                    self.target_file,
                                    target.read_text(encoding="utf-8")
                                    if target.is_file() else "",
                                    spec,
                                    str(result.get("output", ""))[-4000:]),
                            },
                        }
                        repair_result = session.execute(repair_call)
                        messages.append({
                            "role": "user",
                            "content": (
                                "Automatic repair patch after the failed test "
                                "run:\n" + json.dumps(
                                    repair_result, ensure_ascii=False)[:2000]),
                        })
                        result = session.execute(call)
                except ToolError as exc:
                    error = str(exc)
                    parse_errors.append({"step": step, "error": error,
                                         "raw": output[:2000]})
                    messages.append({
                        "role": "user",
                        "content": f"Tool error: {error}\nReturn one valid JSON tool call.",
                    })
                    continue
                messages.append({
                    "role": "user",
                    "content": "Observation:\n" + json.dumps(
                        result, ensure_ascii=False)[:6000],
                })
                if call.get("tool") == "finish" or session.finished:
                    break
            final = session.run_tests(self.test_command)
            final_code = (target.read_text(encoding="utf-8")
                          if target.is_file() else "")
        finally:
            if not self.keep:
                shutil.rmtree(workspace, ignore_errors=True)
        return {
            "workspace": str(workspace),
            "success": bool(final["passed"]),
            "error": error,
            "parse_errors": parse_errors,
            "steps": len(session.trace),
            "trace": session.trace,
            "final_tests": final,
            "final_code": final_code,
        }


def _packet(task: dict, *, allowed_files, checks) -> dict:
    action = {
        "action_id": f"controller-{task['name']}",
        "kind": "code_fix",
        "title": f"Fix {task['name']}",
        "detail": task.get("spec", "Make the tests pass."),
        "acceptance": "The allowlisted tests pass.",
        "requires_human": True,
    }
    return agent_bridge.build_task_packet(
        action, allowed_files=allowed_files, checks=checks,
        repository=task.get("repository", "."))


def packet_digest(packet: dict) -> str:
    raw = json.dumps(packet, sort_keys=True, ensure_ascii=False).encode("utf-8")
    return hashlib.sha256(raw).hexdigest()


def write_approval(packet: dict, path: Path, *, approved_by: str = "human") -> dict:
    data = {
        "packet_sha256": packet_digest(packet),
        "decision": "approve",
        "approved_by": approved_by,
        "approved_at": datetime.now(timezone.utc).strftime(
            "%Y-%m-%dT%H:%M:%SZ"),
    }
    path.write_text(json.dumps(data, indent=2) + "\n", encoding="utf-8")
    return data


def verify_approval(packet: dict, approval_file: Path) -> dict:
    if not approval_file.is_file():
        raise ToolError(f"approval file missing: {approval_file}")
    data = json.loads(approval_file.read_text(encoding="utf-8"))
    if data.get("decision") != "approve":
        raise ToolError("approval decision is not approve")
    if data.get("packet_sha256") != packet_digest(packet):
        raise ToolError("approval hash does not match the packet")
    if not str(data.get("approved_by") or "").strip():
        raise ToolError("approval must name the human approver")
    return data


def apply_gated(packet: dict, approval_file: Path, *, repo: Path,
                result: dict, worktree_root: Path | None = None,
                base: str = "main") -> dict:
    """Verify approval, prepare a worktree and copy the verified file(s)."""
    approval = verify_approval(packet, approval_file)
    prepared = agent_runner.prepare(
        packet, repo_root=repo, base=base, worktree_root=worktree_root)
    worktree = Path(prepared["worktree"])
    for name in packet["allowed_files"]:
        source = Path(result["workspace"]) / name
        if not source.is_file():
            raise ToolError(f"controller did not produce {name}")
        target = worktree / name
        target.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(source, target)
    verified = agent_runner.verify(packet, worktree=worktree, base=base)
    return {
        "approval": approval,
        "prepared": prepared,
        "verified": verified,
        "auto_merged": False,
    }


def _parse_script(path: str) -> list[dict]:
    data = json.loads(Path(path).read_text(encoding="utf-8-sig"))
    if not isinstance(data, list):
        raise SystemExit("script must be a JSON list of tool calls")
    return data


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--task-dir", required=True)
    parser.add_argument("--target-file", default="buggy.py")
    parser.add_argument("--test-command", default="python -m pytest test_buggy.py -q")
    parser.add_argument("--spec", default="")
    parser.add_argument("--policy", choices=["scripted", "hf"], default="scripted")
    parser.add_argument("--script", default="")
    parser.add_argument("--base", default="byjameson/atom-zero-1.5b")
    parser.add_argument("--adapter", default="")
    parser.add_argument("--device", default="cuda")
    parser.add_argument("--max-steps", type=int, default=8)
    parser.add_argument("--max-new", type=int, default=256)
    parser.add_argument("--out", required=True)
    parser.add_argument("--packet-out", default="")
    parser.add_argument("--check", default="pytest:test_buggy.py")
    parser.add_argument("--repo", default="")
    parser.add_argument("--approval-file", default="")
    parser.add_argument("--worktree-root", default="")
    parser.add_argument("--apply", action="store_true")
    args = parser.parse_args(argv)

    source = Path(args.task_dir).resolve()
    if args.policy == "scripted":
        if not args.script:
            parser.error("--script is required for scripted policy")
        policy = ScriptedPolicy(_parse_script(args.script))
    else:
        policy = HFPolicy(args.base, args.adapter, args.device, args.max_new)

    controller = Controller(
        policy, max_steps=args.max_steps, target_file=args.target_file,
        test_command=args.test_command)
    result = controller.run(source, spec=args.spec)
    Path(args.out).write_text(
        json.dumps(result, indent=2) + "\n", encoding="utf-8")
    print(json.dumps({
        "success": result["success"], "steps": result["steps"],
        "error": result["error"], "final_tests": result["final_tests"]["passed"],
        "out": args.out,
    }, indent=2))

    if args.packet_out:
        packet = _packet(
            {"name": source.name, "spec": args.spec,
             "repository": args.repo or "."},
            allowed_files=[args.target_file],
            checks=[args.check],
        )
        Path(args.packet_out).write_text(
            json.dumps(packet, indent=2) + "\n", encoding="utf-8")
        print(json.dumps({"packet": args.packet_out,
                          "packet_sha256": packet_digest(packet),
                          "requires_human": True}, indent=2))
        if args.apply:
            if not args.approval_file:
                raise SystemExit("--apply requires --approval-file")
            applied = apply_gated(
                packet, Path(args.approval_file), repo=Path(args.repo or "."),
                result=result,
                worktree_root=Path(args.worktree_root) if args.worktree_root else None)
            print(json.dumps(applied, indent=2))
    return 0 if result["success"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
