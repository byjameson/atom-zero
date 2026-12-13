"""Kaggle T4 teacher run for the frozen v39 terminal tasks.

Sixteen fresh code-repair tasks are embedded directly. The proven v38
forced-inspection harness is reused: Qwen/Qwen2.5-Coder-7B-Instruct in 4-bit
nf4 (fallback: Qwen/Qwen2.5-Coder-3B-Instruct only if the 7B cannot load),
``cat buggy.py`` plus ``cat test_buggy.py`` as seeded setup observations, one
fenced bash command per turn, an 8-turn limit, a 30 second command timeout and
a hidden pytest run after every turn. Every trajectory, including failures, is
kept. The kernel needs no dataset.
"""
from __future__ import annotations

import gc
import hashlib
import json
import os
import re
import shutil
import signal
import subprocess
import sys
import time
import traceback
from pathlib import Path

WORK = Path("/kaggle/working")
if not WORK.is_dir():
    WORK = Path.cwd()
RUN_ROOT = WORK / "run"
MAX_NEW_TOKENS = 192
MAX_TURNS = 8
COMMAND_TIMEOUT = 30
VERIFY_TIMEOUT = 30
OUTPUT_LIMIT = 4000
SEED_INSPECT = ("cat buggy.py", "cat test_buggy.py")
REQUESTED_MODEL = "Qwen/Qwen2.5-Coder-7B-Instruct"
FALLBACK_MODEL = "Qwen/Qwen2.5-Coder-3B-Instruct"

TASKS = {
  "abs_diff": {
    "buggy.py": "def abs_diff(a, b):\n    \"\"\"Return the absolute difference between a and b.\"\"\"\n    return a - b\n",
    "test_buggy.py": "from buggy import abs_diff\n\n\ndef test_larger_first():\n    assert abs_diff(5, 3) == 2\n\n\ndef test_larger_second():\n    assert abs_diff(3, 5) == 2\n\n\ndef test_equal():\n    assert abs_diff(7, 7) == 0\n",
    "fixed.py": "def abs_diff(a, b):\n    \"\"\"Return the absolute difference between a and b.\"\"\"\n    return abs(a - b)\n"
  },
  "bool_to_int": {
    "buggy.py": "def bool_to_int(value):\n    \"\"\"Return 1 for True and 0 for False.\"\"\"\n    return value\n",
    "test_buggy.py": "from buggy import bool_to_int\n\n\ndef test_true():\n    assert bool_to_int(True) is 1\n\n\ndef test_false():\n    assert bool_to_int(False) is 0\n\n\ndef test_truthy():\n    assert bool_to_int(1) == 1\n",
    "fixed.py": "def bool_to_int(value):\n    \"\"\"Return 1 for True and 0 for False.\"\"\"\n    return 1 if value else 0\n"
  },
  "capitalize_first": {
    "buggy.py": "def capitalize_first(text):\n    \"\"\"Uppercase the first character and keep the rest unchanged.\"\"\"\n    return text.lower()\n",
    "test_buggy.py": "from buggy import capitalize_first\n\n\ndef test_lowercase_word():\n    assert capitalize_first(\"hello\") == \"Hello\"\n\n\ndef test_keep_rest():\n    assert capitalize_first(\"HELLO\") == \"HELLO\"\n\n\ndef test_empty():\n    assert capitalize_first(\"\") == \"\"\n",
    "fixed.py": "def capitalize_first(text):\n    \"\"\"Uppercase the first character and keep the rest unchanged.\"\"\"\n    return text[:1].upper() + text[1:]\n"
  },
  "count_above": {
    "buggy.py": "def count_above(values, threshold):\n    \"\"\"Count the values strictly greater than threshold.\"\"\"\n    return sum(1 for value in values if value >= threshold)\n",
    "test_buggy.py": "from buggy import count_above\n\n\ndef test_mixed():\n    assert count_above([1, 2, 3], 2) == 1\n\n\ndef test_boundary():\n    assert count_above([3, 3], 3) == 0\n\n\ndef test_empty():\n    assert count_above([], 0) == 0\n",
    "fixed.py": "def count_above(values, threshold):\n    \"\"\"Count the values strictly greater than threshold.\"\"\"\n    return sum(1 for value in values if value > threshold)\n"
  },
  "double_values": {
    "buggy.py": "def double_values(values):\n    \"\"\"Return each value multiplied by two.\"\"\"\n    return [value + 2 for value in values]\n",
    "test_buggy.py": "from buggy import double_values\n\n\ndef test_positive():\n    assert double_values([1, 2, 3]) == [2, 4, 6]\n\n\ndef test_zero():\n    assert double_values([0]) == [0]\n\n\ndef test_negative():\n    assert double_values([-1]) == [-2]\n",
    "fixed.py": "def double_values(values):\n    \"\"\"Return each value multiplied by two.\"\"\"\n    return [value * 2 for value in values]\n"
  },
  "drop_last": {
    "buggy.py": "def drop_last(items):\n    \"\"\"Return all items except the last one.\"\"\"\n    return items[-1:]\n",
    "test_buggy.py": "from buggy import drop_last\n\n\ndef test_three():\n    assert drop_last([1, 2, 3]) == [1, 2]\n\n\ndef test_single():\n    assert drop_last([1]) == []\n\n\ndef test_empty():\n    assert drop_last([]) == []\n",
    "fixed.py": "def drop_last(items):\n    \"\"\"Return all items except the last one.\"\"\"\n    return items[:-1]\n"
  },
  "find_index": {
    "buggy.py": "def find_index(values, target):\n    \"\"\"Return the first index of target, or -1 when absent.\"\"\"\n    return values.index(target)\n",
    "test_buggy.py": "from buggy import find_index\n\n\ndef test_present():\n    assert find_index([10, 20, 30], 20) == 1\n\n\ndef test_absent():\n    assert find_index([\"a\", \"b\"], \"z\") == -1\n\n\ndef test_empty():\n    assert find_index([], 1) == -1\n",
    "fixed.py": "def find_index(values, target):\n    \"\"\"Return the first index of target, or -1 when absent.\"\"\"\n    try:\n        return values.index(target)\n    except ValueError:\n        return -1\n"
  },
  "first_char": {
    "buggy.py": "def first_char(text):\n    \"\"\"Return the first character, or an empty string.\"\"\"\n    return text[0]\n",
    "test_buggy.py": "from buggy import first_char\n\n\ndef test_word():\n    assert first_char(\"abc\") == \"a\"\n\n\ndef test_empty():\n    assert first_char(\"\") == \"\"\n\n\ndef test_single():\n    assert first_char(\"Z\") == \"Z\"\n",
    "fixed.py": "def first_char(text):\n    \"\"\"Return the first character, or an empty string.\"\"\"\n    return text[:1]\n"
  },
  "is_even": {
    "buggy.py": "def is_even(value):\n    \"\"\"Return True when value is even.\"\"\"\n    return value % 2 == 1\n",
    "test_buggy.py": "from buggy import is_even\n\n\ndef test_four():\n    assert is_even(4) is True\n\n\ndef test_three():\n    assert is_even(3) is False\n\n\ndef test_zero():\n    assert is_even(0) is True\n",
    "fixed.py": "def is_even(value):\n    \"\"\"Return True when value is even.\"\"\"\n    return value % 2 == 0\n"
  },
  "join_words": {
    "buggy.py": "def join_words(words):\n    \"\"\"Join words with a comma and a space.\"\"\"\n    return \"\".join(words)\n",
    "test_buggy.py": "from buggy import join_words\n\n\ndef test_two():\n    assert join_words([\"a\", \"b\"]) == \"a, b\"\n\n\ndef test_single():\n    assert join_words([\"solo\"]) == \"solo\"\n\n\ndef test_empty():\n    assert join_words([]) == \"\"\n",
    "fixed.py": "def join_words(words):\n    \"\"\"Join words with a comma and a space.\"\"\"\n    return \", \".join(words)\n"
  },
  "max_of_three": {
    "buggy.py": "def max_of_three(a, b, c):\n    \"\"\"Return the largest of three values.\"\"\"\n    return max(a, b)\n",
    "test_buggy.py": "from buggy import max_of_three\n\n\ndef test_last_is_largest():\n    assert max_of_three(1, 2, 3) == 3\n\n\ndef test_first_is_largest():\n    assert max_of_three(9, 1, 2) == 9\n\n\ndef test_middle_is_largest():\n    assert max_of_three(1, 9, 2) == 9\n",
    "fixed.py": "def max_of_three(a, b, c):\n    \"\"\"Return the largest of three values.\"\"\"\n    return max(a, b, c)\n"
  },
  "mean_ints": {
    "buggy.py": "def mean_ints(values):\n    \"\"\"Return the arithmetic mean, or 0.0 for an empty list.\"\"\"\n    return sum(values) // len(values)\n",
    "test_buggy.py": "from buggy import mean_ints\n\n\ndef test_even_mean():\n    assert mean_ints([1, 2, 3]) == 2.0\n\n\ndef test_fractional_mean():\n    assert mean_ints([1, 2]) == 1.5\n\n\ndef test_empty():\n    assert mean_ints([]) == 0.0\n",
    "fixed.py": "def mean_ints(values):\n    \"\"\"Return the arithmetic mean, or 0.0 for an empty list.\"\"\"\n    if not values:\n        return 0.0\n    return sum(values) / len(values)\n"
  },
  "min_max_diff": {
    "buggy.py": "def min_max_diff(values):\n    \"\"\"Return the difference between the largest and smallest values.\"\"\"\n    return len(values)\n",
    "test_buggy.py": "from buggy import min_max_diff\n\n\ndef test_spread():\n    assert min_max_diff([1, 4, 9]) == 8\n\n\ndef test_flat():\n    assert min_max_diff([5, 5]) == 0\n\n\ndef test_single():\n    assert min_max_diff([3]) == 0\n",
    "fixed.py": "def min_max_diff(values):\n    \"\"\"Return the difference between the largest and smallest values.\"\"\"\n    return max(values) - min(values)\n"
  },
  "remove_spaces": {
    "buggy.py": "def remove_spaces(text):\n    \"\"\"Remove every space character from text.\"\"\"\n    return text.strip()\n",
    "test_buggy.py": "from buggy import remove_spaces\n\n\ndef test_internal():\n    assert remove_spaces(\"a b c\") == \"abc\"\n\n\ndef test_edges():\n    assert remove_spaces(\" a \") == \"a\"\n\n\ndef test_none():\n    assert remove_spaces(\"ab\") == \"ab\"\n",
    "fixed.py": "def remove_spaces(text):\n    \"\"\"Remove every space character from text.\"\"\"\n    return text.replace(\" \", \"\")\n"
  },
  "sign_text": {
    "buggy.py": "def sign_text(value):\n    \"\"\"Return \"positive\", \"negative\" or \"zero\".\"\"\"\n    return \"positive\" if value > 0 else \"negative\"\n",
    "test_buggy.py": "from buggy import sign_text\n\n\ndef test_positive():\n    assert sign_text(5) == \"positive\"\n\n\ndef test_negative():\n    assert sign_text(-2) == \"negative\"\n\n\ndef test_zero():\n    assert sign_text(0) == \"zero\"\n",
    "fixed.py": "def sign_text(value):\n    \"\"\"Return \"positive\", \"negative\" or \"zero\".\"\"\"\n    if value > 0:\n        return \"positive\"\n    if value < 0:\n        return \"negative\"\n    return \"zero\"\n"
  },
  "swap_case": {
    "buggy.py": "def swap_case(text):\n    \"\"\"Swap the case of every letter.\"\"\"\n    return text.upper()\n",
    "test_buggy.py": "from buggy import swap_case\n\n\ndef test_mixed():\n    assert swap_case(\"AbC\") == \"aBc\"\n\n\ndef test_lower():\n    assert swap_case(\"hello\") == \"HELLO\"\n\n\ndef test_digits():\n    assert swap_case(\"123\") == \"123\"\n",
    "fixed.py": "def swap_case(text):\n    \"\"\"Swap the case of every letter.\"\"\"\n    return text.swapcase()\n"
  }
}
TASK_BUNDLE_SHA256 = hashlib.sha256(
    json.dumps(TASKS, sort_keys=True, ensure_ascii=False).encode("utf-8")
).hexdigest()

SYSTEM_TEMPLATE = """You are Atom Zero, a terminal agent.
Respond with exactly one bash command for the next step.
Put the command inside a ```bash fenced block, with no other text.
Inspect files and run tests before editing. When the task is complete, run:
echo COMPLETE_TASK_AND_SUBMIT_FINAL_OUTPUT
Do not use network access. Never use placeholders such as "$@" or "<path>";
use discovered real paths.
The test runner on this machine is:
`{python} -m pytest test_buggy.py -q`"""
SYSTEM = SYSTEM_TEMPLATE.format(python=sys.executable)

FENCE = re.compile(r"```(?:bash|sh)?\s*\n?(.*?)```", re.DOTALL | re.IGNORECASE)
COMPLETE = "echo COMPLETE_TASK_AND_SUBMIT_FINAL_OUTPUT"


def norm(text: str) -> str:
    return " ".join((text or "").split())


def parse_fenced(text: str) -> tuple[str | None, str | None, int, bool]:
    """Require exactly one fenced block and no text outside it."""
    matches = FENCE.findall(text)
    stripped = text.strip()
    outside = not (stripped.startswith("```") and stripped.endswith("```"))
    if not matches:
        return None, "no_fence", 0, outside
    extra = len(matches) - 1
    if len(matches) != 1:
        return None, "not_exactly_one_fence", extra, outside
    if outside:
        return None, "text_outside_fence", extra, outside
    command = matches[0].strip()
    if not command:
        return None, "empty_command", extra, outside
    return command, None, extra, outside


def task_prompt(name: str) -> str:
    return f"Fix {name} in buggy.py so all tests in test_buggy.py pass."


def state_prompt(name: str, history: list[tuple[str, str]]) -> str:
    text = SYSTEM + "\n\nTask:\n" + task_prompt(name)
    if history:
        text += "\n\nPrevious steps:\n" + "\n\n".join(
            f"Command:\n{command}\nOutput:\n{output}"
            for command, output in history)
    return text + "\n\nAssistant:"


def sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def command_env() -> dict:
    env = os.environ.copy()
    env["PATH"] = str(Path(sys.executable).parent) + os.pathsep + env.get(
        "PATH", "")
    env["PYTHONUNBUFFERED"] = "1"
    env["PIP_DISABLE_PIP_VERSION_CHECK"] = "1"
    return env


def run_bash(command: str, cwd: Path,
             timeout: int = COMMAND_TIMEOUT) -> tuple[int | None, str]:
    """Execute one teacher command locally, killing the whole group on timeout."""
    proc = subprocess.Popen(
        ["bash", "-c", command], cwd=str(cwd), stdout=subprocess.PIPE,
        stderr=subprocess.STDOUT, text=True, encoding="utf-8",
        errors="replace", env=command_env(), start_new_session=True)
    try:
        output, _ = proc.communicate(timeout=timeout)
        return proc.returncode, output
    except subprocess.TimeoutExpired:
        try:
            os.killpg(os.getpgid(proc.pid), signal.SIGKILL)
        except Exception:
            proc.kill()
        try:
            output, _ = proc.communicate(timeout=10)
        except Exception:
            output = ""
        return None, output + f"\n[command killed after {timeout}s]"


def verify(cwd: Path) -> tuple[bool, str]:
    """Hidden pytest check, never shown to the teacher."""
    try:
        result = subprocess.run(
            [sys.executable, "-m", "pytest", "test_buggy.py", "-q"],
            cwd=str(cwd), capture_output=True, text=True, encoding="utf-8",
            errors="replace", timeout=VERIFY_TIMEOUT, env=command_env())
    except subprocess.TimeoutExpired:
        return False, "verify timeout"
    return result.returncode == 0, (result.stdout or "") + (
        result.stderr or "")


def setup_task(name: str, files: dict) -> Path:
    task_dir = RUN_ROOT / name
    if task_dir.exists():
        shutil.rmtree(task_dir)
    task_dir.mkdir(parents=True)
    for filename in ("buggy.py", "test_buggy.py"):
        (task_dir / filename).write_text(
            files[filename], encoding="utf-8", newline="\n")
    return task_dir


def read_source(task_dir: Path) -> str:
    try:
        return (task_dir / "buggy.py").read_text(
            encoding="utf-8", errors="replace")
    except Exception as exc:
        return f"<unreadable: {exc}>"


def require_modules() -> None:
    missing = []
    for name in ("torch", "transformers", "bitsandbytes", "accelerate",
                 "pytest"):
        try:
            __import__(name)
        except Exception as exc:
            missing.append(f"{name}: {exc}")
    if not missing:
        return
    print("missing modules:", missing, flush=True)
    if any(item.startswith("torch:") for item in missing):
        raise RuntimeError("torch is unavailable in this image")
    subprocess.check_call([
        sys.executable, "-m", "pip", "install", "-q",
        "transformers>=4.37", "bitsandbytes", "accelerate", "pytest",
    ])


def load_teacher() -> tuple[object, object, dict]:
    import torch
    from transformers import (AutoModelForCausalLM, AutoTokenizer,
                              BitsAndBytesConfig)

    info = {
        "model_requested": REQUESTED_MODEL,
        "model": None,
        "fallback_used": False,
        "fallback_reason": None,
    }
    errors = []
    for model_id, is_fallback in ((REQUESTED_MODEL, False),
                                  (FALLBACK_MODEL, True)):
        try:
            print(f"loading {model_id} (fallback={is_fallback})", flush=True)
            tokenizer = AutoTokenizer.from_pretrained(model_id)
            quantization = BitsAndBytesConfig(
                load_in_4bit=True, bnb_4bit_quant_type="nf4",
                bnb_4bit_compute_dtype=torch.float16,
                bnb_4bit_use_double_quant=True)
            model = AutoModelForCausalLM.from_pretrained(
                model_id, quantization_config=quantization,
                device_map="auto", low_cpu_mem_usage=True)
            model.eval()
            info["model"] = model_id
            info["fallback_used"] = is_fallback
            if errors:
                info["fallback_reason"] = " | ".join(errors)[:2000]
            print(f"loaded {model_id}", flush=True)
            return tokenizer, model, info
        except Exception as exc:
            message = f"{model_id}: {type(exc).__name__}: {exc}"
            errors.append(message[:1500])
            print("load failed:", message, flush=True)
            gc.collect()
            try:
                torch.cuda.empty_cache()
            except Exception:
                pass
    raise RuntimeError("no teacher model could be loaded: " +
                       " | ".join(errors))


def teacher_generate(model, tokenizer, prompt: str) -> str:
    import torch

    text = tokenizer.apply_chat_template(
        [{"role": "user", "content": prompt}], tokenize=False,
        add_generation_prompt=True)
    inputs = tokenizer(text, return_tensors="pt").to(model.device)
    with torch.inference_mode():
        output = model.generate(
            **inputs, max_new_tokens=MAX_NEW_TOKENS, do_sample=False,
            pad_token_id=tokenizer.eos_token_id)
    return tokenizer.decode(
        output[0][inputs["input_ids"].shape[1]:],
        skip_special_tokens=True).strip()


def run_task(name: str, files: dict, tokenizer, model,
             load_info: dict, environment: dict) -> dict:
    started = time.time()
    task_prompt_text = task_prompt(name)
    task_dir = setup_task(name, files)
    initial_ok, initial_out = verify(task_dir)
    print(f"{name}: initial pass={initial_ok}", flush=True)

    history: list[tuple[str, str]] = []
    setup_steps = []
    for seed_command in SEED_INSPECT:
        seed_code, seed_out = run_bash(seed_command, task_dir)
        seed_shown = seed_out[:OUTPUT_LIMIT]
        history.append((seed_command, seed_shown))
        setup_steps.append({
            "command": seed_command,
            "exit_code": seed_code,
            "output": seed_shown,
            "ssh_error": None,
        })
        print(f"{name} setup: cmd={seed_command!r} exit={seed_code}",
              flush=True)
    steps = []
    marker_seen = False
    parse_error = None
    transport_error = None
    for turn in range(1, MAX_TURNS + 1):
        prompt = state_prompt(name, history)
        turn_started = time.time()
        generate_seconds = None
        try:
            raw = teacher_generate(model, tokenizer, prompt)
        except Exception as exc:
            raw = ""
            parse_error = f"generation_error: {type(exc).__name__}: {exc}"
            print(f"{name} turn {turn}: {parse_error}", flush=True)
            step = {
                "task": name,
                "turn": turn,
                "prompt": prompt,
                "history": [{"command": c, "output": o}
                            for c, o in history],
                "model_text": raw,
                "parsed_command": None,
                "parse_error": parse_error,
                "extra_fences": 0,
                "text_outside_fence": False,
                "format_violation": "generation_error",
                "exit_code": None,
                "output": None,
                "output_truncated": False,
                "tests_passed_after": None,
                "ssh_error": None,
                "duration_seconds": None,
            }
            steps.append(step)
            break
        generate_seconds = round(time.time() - turn_started, 3)
        command, error, extra, outside = parse_fenced(raw)
        step = {
            "task": name,
            "turn": turn,
            "prompt": prompt,
            "history": [{"command": c, "output": o} for c, o in history],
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
            "duration_seconds": None,
        }
        if command is None:
            parse_error = error
            step["duration_seconds"] = generate_seconds
            steps.append(step)
            print(f"{name} turn {turn}: parse_error={error}", flush=True)
            break
        exec_started = time.time()
        exit_code, output = run_bash(command, task_dir)
        truncated = len(output) > OUTPUT_LIMIT
        shown = output[:OUTPUT_LIMIT] + (
            "\n[output truncated at 4000 chars]" if truncated else "")
        passed, verify_out = verify(task_dir)
        step.update({
            "exit_code": exit_code,
            "output": shown,
            "output_truncated": truncated,
            "tests_passed_after": passed,
            "verify_output": verify_out[:1000],
            "duration_seconds": round(time.time() - exec_started, 3),
        })
        steps.append(step)
        history.append((command, shown))
        print(f"{name} turn {turn}: cmd={command!r} exit={exit_code} "
              f"pass={passed} gen={generate_seconds}s", flush=True)
        if norm(command) == COMPLETE:
            marker_seen = True
            break

    final_passed, final_verify = verify(task_dir)
    final_source = read_source(task_dir)
    if parse_error:
        status = "parse_error"
    elif transport_error:
        status = "transport_error"
    elif marker_seen and final_passed:
        status = "passed"
    elif final_passed:
        status = "unmarked_pass"
    elif len(steps) >= MAX_TURNS:
        status = "turn_limit"
    else:
        status = "tests_failed"
    row = {
        "task": name,
        "task_prompt": task_prompt_text,
        "system": SYSTEM,
        "prompt_style": "embedded",
        "history_modes": "live",
        "teacher": {
            "model": load_info["model"],
            "model_requested": load_info["model_requested"],
            "fallback_used": load_info["fallback_used"],
            "fallback_reason": load_info["fallback_reason"],
            "quantization": "4-bit nf4 (double quant, float16 compute)",
            "decoding": "greedy",
            "max_new_tokens": MAX_NEW_TOKENS,
        },
        "environment": environment,
        "vm": {
            "kind": "local subprocess inside Kaggle T4 container",
            "user": environment.get("user"),
            "host": "localhost",
            "remote_root": str(RUN_ROOT),
            "python": sys.executable,
            "command_timeout_seconds": COMMAND_TIMEOUT,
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
        "elapsed_seconds": round(time.time() - started, 3),
    }
    print(f"{name}: status={status} pass={final_passed} "
          f"turns={len(steps)}", flush=True)
    return row


def build_summary(transcripts: list[dict], load_info: dict,
                  environment: dict, error: str | None,
                  started: float) -> dict:
    return {
        "teacher_model": load_info.get("model"),
        "teacher_model_requested": REQUESTED_MODEL,
        "fallback_model": FALLBACK_MODEL,
        "fallback_used": bool(load_info.get("fallback_used")),
        "fallback_reason": load_info.get("fallback_reason"),
        "quantization": "4-bit nf4 (double quant, float16 compute)",
        "decoding": "greedy (do_sample=False)",
        "max_new_tokens": MAX_NEW_TOKENS,
        "prompt_style": "embedded",
        "seed_ls": False,
        "seed_inspect": list(SEED_INSPECT),
        "parse_policy": "strict_single_fence",
        "max_turns": MAX_TURNS,
        "command_timeout_seconds": COMMAND_TIMEOUT,
        "tasks": [row["task"] for row in transcripts],
        "task_bundle_sha256": TASK_BUNDLE_SHA256,
        "transcripts": len(transcripts),
        "kept": len(transcripts),
        "passed": sum(1 for row in transcripts if row["tests_passed"]),
        "failed": sum(1 for row in transcripts
                      if not row["tests_passed"]),
        "marker_seen": sum(1 for row in transcripts if row["marker_seen"]),
        "parse_errors": sum(1 for row in transcripts if row["parse_error"]),
        "format_violations": sum(
            1 for row in transcripts for step in row["steps"]
            if step.get("format_violation")),
        "status_counts": {
            status: sum(1 for row in transcripts if row["status"] == status)
            for status in sorted({row["status"] for row in transcripts})
        },
        "tasks_detail": [
            {
                "task": row["task"],
                "turns_used": row["turns_used"],
                "status": row["status"],
                "tests_passed": row["tests_passed"],
                "marker_seen": row["marker_seen"],
                "parse_error": row["parse_error"],
                "initial_tests_passed": row["initial_tests_passed"],
                "format_violations": sum(
                    1 for step in row["steps"]
                    if step.get("format_violation")),
            }
            for row in transcripts
        ],
        "environment": environment,
        "transcripts_path": str(WORK / "transcripts.jsonl"),
        "transcripts_sha256": (sha256(WORK / "transcripts.jsonl")
                               if (WORK / "transcripts.jsonl").is_file()
                               else None),
        "created_at": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
        "elapsed_seconds": round(time.time() - started, 3),
        "error": error[-4000:] if error else None,
    }


def write_outputs(transcripts: list[dict], load_info: dict,
                  environment: dict, error: str | None,
                  started: float, final: bool) -> dict:
    WORK.mkdir(parents=True, exist_ok=True)
    transcripts_path = WORK / "transcripts.jsonl"
    with transcripts_path.open("w", encoding="utf-8", newline="\n") as handle:
        for row in transcripts:
            handle.write(json.dumps(row, ensure_ascii=False) + "\n")
    summary = build_summary(transcripts, load_info, environment, error,
                            started)
    # Recompute after the file is final so the recorded digest matches it.
    summary["transcripts_sha256"] = sha256(transcripts_path)
    payload = json.dumps(summary, indent=2) + "\n"
    (WORK / "transcripts_summary.json").write_text(
        payload, encoding="utf-8", newline="\n")
    (WORK / "manifest.json").write_text(
        payload, encoding="utf-8", newline="\n")
    summary["manifest_sha256"] = sha256(WORK / "manifest.json")
    if final:
        (WORK / "transcripts_summary.json").write_text(
            json.dumps(summary, indent=2) + "\n", encoding="utf-8",
            newline="\n")
        print(json.dumps(summary, indent=2), flush=True)
    return summary


def main() -> int:
    started = time.time()
    WORK.mkdir(parents=True, exist_ok=True)
    RUN_ROOT.mkdir(parents=True, exist_ok=True)
    environment = {
        "python": sys.executable,
        "python_version": sys.version.split()[0],
        "user": os.environ.get("USER", "unknown"),
        "cwd": os.getcwd(),
        "gpu": None,
        "torch": None,
        "transformers": None,
        "cuda": None,
    }
    load_info = {
        "model_requested": REQUESTED_MODEL,
        "model": None,
        "fallback_used": False,
        "fallback_reason": None,
    }
    transcripts: list[dict] = []
    error = None
    try:
        require_modules()
        import torch
        import transformers

        environment.update({
            "torch": torch.__version__,
            "transformers": transformers.__version__,
            "cuda": getattr(torch.version, "cuda", None),
            "gpu": (torch.cuda.get_device_name(0)
                    if torch.cuda.is_available() else None),
        })
        if torch.cuda.is_available():
            free, total = torch.cuda.mem_get_info()
            environment["gpu_memory_total_gb"] = round(total / 1e9, 2)
            environment["gpu_memory_free_gb"] = round(free / 1e9, 2)
        print("environment:", json.dumps(environment), flush=True)
        if not torch.cuda.is_available():
            raise RuntimeError("CUDA is not available; refusing to run the "
                               "teacher on CPU")
        tokenizer, model, load_info = load_teacher()
        print("teacher loaded:", json.dumps(load_info), flush=True)
        for name in sorted(TASKS):
            row = run_task(name, TASKS[name], tokenizer, model, load_info,
                           environment)
            transcripts.append(row)
            write_outputs(transcripts, load_info, environment, None,
                          started, final=False)
        gc.collect()
        try:
            torch.cuda.empty_cache()
        except Exception:
            pass
    except Exception:
        error = traceback.format_exc()
        print(error, flush=True)
    summary = write_outputs(transcripts, load_info, environment, error,
                            started, final=True)
    print("FINAL: model={} transcripts={} passed={} failed={} statuses={}"
          .format(summary["teacher_model"], summary["transcripts"],
                  summary["passed"], summary["failed"],
                  summary["status_counts"]), flush=True)
    return 1 if error else 0


if __name__ == "__main__":
    raise SystemExit(main())
