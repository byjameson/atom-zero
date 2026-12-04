"""A closed coding loop: propose a patch, run tests, read the failure, retry.

The loop is deliberately small and bounded. It copies a demo package into a
temporary directory, asks a proposer for the complete target file, runs the
task's test command in the sanitized sandbox, and records every attempt. A
verified attempt is the only success; the loop never merges, pushes or
publishes.

Run the harness demo:

    python research/agent_coding_loop.py --proposer scripted --out ...
"""
from __future__ import annotations

import argparse
import json
import re
import shutil
import sys
import tempfile
from dataclasses import dataclass
from pathlib import Path

from atomzero import sandbox

ROOT = Path(__file__).resolve().parents[1]
DEMO = ROOT / "examples/agent_loop_demo"


@dataclass
class CodingTask:
    name: str
    source_dir: Path
    target_file: str
    test_command: list[str]
    prompt: str


def scripted_proposer(task: CodingTask, current: str, last_error: str) -> str:
    """A deterministic two-step demo: partial fix, then the real fix."""
    if not last_error:
        return (
            "def parse_duration(text: str) -> int:\n"
            "    \"\"\"Parse a duration such as ``1h 30m`` into minutes.\"\"\"\n"
            "    return int(text[:-1])\n")
    return (
        "def parse_duration(text: str) -> int:\n"
        "    \"\"\"Parse a duration such as ``1h 30m`` into minutes.\"\"\"\n"
        "    total = 0\n"
        "    for part in text.split():\n"
        "        if part.endswith(\"h\"):\n"
        "            total += int(part[:-1]) * 60\n"
        "        elif part.endswith(\"m\"):\n"
        "            total += int(part[:-1])\n"
        "    return total\n")


def _extract_code(text: str) -> str:
    match = re.search(r"```(?:python)?\s*(.*?)```", text, re.DOTALL)
    if match:
        return match.group(1).strip() + "\n"
    return text.strip() + "\n"


def _task_spec(task: CodingTask, current: str) -> tuple[str, str]:
    """Extract the docstring specification and signature from the buggy file."""
    doc = task.prompt.strip()
    if not doc:
        match = re.search(r'"""(.*?)"""', current, re.DOTALL)
        doc = match.group(1).strip() if match else ""
    signature = next(
        (line.strip() for line in current.splitlines()
         if line.lstrip().startswith("def ")), "")
    return doc, signature


def hf_proposer(model_name: str, device: str = "cuda", max_new: int = 256,
                adapter: str = "", prompt_mode: str = "repair",
                model=None, tokenizer=None, temperature: float = 0.0,
                seed: int | None = None):
    """Proposer backed by a Hugging Face chat model (the 1.5B bridge)."""
    import torch
    from transformers import AutoModelForCausalLM, AutoTokenizer

    if tokenizer is None:
        tokenizer = AutoTokenizer.from_pretrained(
            model_name, trust_remote_code=True)
    if model is None:
        # Load through CPU with low_cpu_mem_usage instead of passing a CUDA
        # device_map. On Windows the latter can hit the page-file limit while
        # safetensors is mmapped (OSError 1455) before the weights reach the GPU.
        dtype = torch.float32 if device == "cpu" else torch.float16
        model = AutoModelForCausalLM.from_pretrained(
            model_name, torch_dtype=dtype, low_cpu_mem_usage=True,
            trust_remote_code=True)
        if adapter:
            from peft import PeftModel

            model = PeftModel.from_pretrained(model, adapter)
        model.to(device)
        model.eval()

    def propose(task: CodingTask, current: str, last_error: str) -> str:
        test_text = ""
        test_path = next(
            iter(sorted(task.source_dir.glob("test_*.py"))), None)
        if test_path is not None:
            test_text = test_path.read_text(encoding="utf-8")[:4000]
        if prompt_mode == "generate" and not last_error:
            doc, signature = _task_spec(task, current)
            instruction = (
                "Write a Python function for this task.\n"
                f"{doc}\n"
                f"Signature: {signature}\n"
                "Return only the complete function code in one Python code block.")
        else:
            instruction = (
                "Fix this Python file so the tests pass. Return only the "
                "complete fixed file in one Python code block.\n\n"
                f"File: {task.target_file}\n{current}\n\n"
                f"Tests:\n{test_text or 'not available'}\n\n"
                f"Test failure:\n{last_error or 'none'}")
        prompt = tokenizer.apply_chat_template(
            [{"role": "user", "content": instruction}],
            tokenize=False, add_generation_prompt=True)
        inputs = tokenizer(prompt, return_tensors="pt").to(device)
        if seed is not None:
            torch.manual_seed(seed)
            if torch.cuda.is_available():
                torch.cuda.manual_seed_all(seed)
        gen_kwargs = {
            "max_new_tokens": max_new,
            "pad_token_id": tokenizer.eos_token_id,
        }
        if temperature > 0:
            gen_kwargs.update(do_sample=True, temperature=temperature,
                              top_p=0.95)
        else:
            gen_kwargs.update(do_sample=False)
        with torch.inference_mode():
            output = model.generate(**inputs, **gen_kwargs)
        text = tokenizer.decode(
            output[0][inputs["input_ids"].shape[1]:],
            skip_special_tokens=True)
        return _extract_code(text)

    return propose


def model_proposer(checkpoint: str, device: str = "cpu"):
    from research import product_suite

    tokenizer = product_suite._checkpoint_tokenizer(checkpoint)
    model, tok = product_suite._load_checkpoint(
        checkpoint, device=device, tokenizer=tokenizer)

    def propose(task: CodingTask, current: str, last_error: str) -> str:
        test_text = ""
        test_path = next(iter(sorted(task.source_dir.glob("test_*.py"))), None)
        if test_path is not None:
            test_text = test_path.read_text(encoding="utf-8")[:4000]
        prompt = (
            "<|user|> Fix this Python file so the tests pass. Return only the "
            "complete fixed file in one Python code block.\n\n"
            f"File: {task.target_file}\n{current}\n\n"
            f"Tests:\n{test_text or 'not available'}\n\n"
            f"Test failure:\n{last_error or 'none'}\n<|assistant|>")
        text = product_suite.generate(model, tok, prompt, 256)
        return _extract_code(text)

    return propose


def _save_skill(task: CodingTask, workspace: Path, attempts: list[dict],
                library: Path) -> Path:
    from datetime import datetime, timezone

    skill_dir = library / task.name
    skill_dir.mkdir(parents=True, exist_ok=True)
    target = workspace / task.target_file
    (skill_dir / task.target_file).write_text(
        target.read_text(encoding="utf-8"), encoding="utf-8")
    for candidate in sorted(workspace.glob("test_*.py")):
        (skill_dir / candidate.name).write_text(
            candidate.read_text(encoding="utf-8"), encoding="utf-8")
    record = {
        "name": task.name,
        "prompt": task.prompt,
        "target_file": task.target_file,
        "test_command": task.test_command,
        "verified_at": datetime.now(timezone.utc).isoformat(),
        "attempts": len(attempts),
        "success": True,
    }
    (skill_dir / "skill.json").write_text(
        json.dumps(record, indent=2, ensure_ascii=False) + "\n",
        encoding="utf-8")
    return skill_dir


def run_loop(task: CodingTask, proposer, *, max_attempts: int = 3,
             keep: bool = False, skill_library: Path | None = None) -> dict:
    workspace = Path(tempfile.mkdtemp(prefix="atomzero-agent-"))
    try:
        shutil.copytree(task.source_dir, workspace, dirs_exist_ok=True)
        target = workspace / task.target_file
        current = target.read_text(encoding="utf-8")
        attempts = []
        last_error = ""
        passed = False
        for attempt in range(1, max_attempts + 1):
            proposed = proposer(task, current, last_error)
            target.write_text(proposed, encoding="utf-8")
            result = sandbox.run_tests(
                workspace, command=task.test_command, timeout=120)
            passed = result["returncode"] == 0
            output = (result.get("stdout_tail", "")
                      + result.get("stderr_tail", ""))[-4000:]
            attempts.append({
                "attempt": attempt,
                "returncode": result["returncode"],
                "tests_passed": result.get("tests_passed", 0),
                "tests_failed": result.get("tests_failed", 0),
                "passed": passed,
                "output": output,
                "proposal": proposed[:2000],
                "proposal_sha256": __import__("hashlib").sha256(
                    proposed.encode("utf-8")).hexdigest(),
            })
            if passed:
                break
            last_error = output
        skill_dir = None
        if passed and skill_library is not None:
            skill_dir = _save_skill(task, workspace, attempts, skill_library)
        return {
            "task": task.name,
            "success": passed,
            "attempts": attempts,
            "skill_dir": str(skill_dir) if skill_dir else None,
            "workdir": str(workspace) if keep else None,
        }
    finally:
        if not keep:
            shutil.rmtree(workspace, ignore_errors=True)


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--proposer", choices=("scripted", "model"),
                        default="scripted")
    parser.add_argument("--checkpoint",
                        default="checkpoints/atom-zero-300m-routed-v24")
    parser.add_argument("--device", default="cpu")
    parser.add_argument("--max-attempts", type=int, default=3)
    parser.add_argument("--keep", action="store_true")
    parser.add_argument("--skills-dir", default="data/agent_skills")
    parser.add_argument("--out", default="")
    args = parser.parse_args(argv)

    task = CodingTask(
        name="parse_duration",
        source_dir=DEMO,
        target_file="buggy.py",
        test_command=[sys.executable, "-m", "pytest", "test_buggy.py", "-q"],
        prompt="Fix parse_duration so it accepts '1h 30m' and '45m'.",
    )
    proposer = (scripted_proposer if args.proposer == "scripted"
                else model_proposer(args.checkpoint, args.device))
    result = run_loop(task, proposer, max_attempts=args.max_attempts,
                      keep=args.keep,
                      skill_library=Path(args.skills_dir)
                      if args.skills_dir else None)
    text = json.dumps(result, indent=2, ensure_ascii=False) + "\n"
    if args.out:
        Path(args.out).write_text(text, encoding="utf-8")
    print(text)
    return 0 if result["success"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
