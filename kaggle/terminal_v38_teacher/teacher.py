"""Kaggle T4 teacher run for the frozen v38 terminal tasks.

Sixteen fresh code-repair tasks are embedded directly. The stronger teacher is
Qwen/Qwen2.5-Coder-7B-Instruct loaded in 4-bit nf4 (fallback:
Qwen/Qwen2.5-Coder-3B-Instruct only if the 7B cannot load).  Each task starts as
a disposable directory containing only buggy.py and test_buggy.py, and
``cat buggy.py`` plus ``cat test_buggy.py`` are executed as the seeded setup
observations before the first teacher turn.  Every turn must be exactly one
fenced bash command, commands run locally with a 30 second timeout, and a hidden
pytest run after every turn records whether the tests pass.  Every trajectory,
including failures, is kept.  The kernel needs no dataset.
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
  "clamp01": {
    "buggy.py": "def clamp01(value):\n    \"\"\"Clamp value to the inclusive range [0, 1].\"\"\"\n    return max(value, 0)\n",
    "test_buggy.py": "from buggy import clamp01\n\n\ndef test_below_zero():\n    assert clamp01(-0.5) == 0\n\n\ndef test_inside():\n    assert clamp01(0.25) == 0.25\n\n\ndef test_above_one():\n    assert clamp01(1.5) == 1\n",
    "fixed.py": "def clamp01(value):\n    \"\"\"Clamp value to the inclusive range [0, 1].\"\"\"\n    return min(max(value, 0), 1)\n"
  },
  "count_occurrences": {
    "buggy.py": "def count_occurrences(text, sub):\n    \"\"\"Return how many non-overlapping times sub appears in text.\"\"\"\n    return text.find(sub)\n",
    "test_buggy.py": "from buggy import count_occurrences\n\n\ndef test_repeated():\n    assert count_occurrences(\"aaaa\", \"aa\") == 2\n\n\ndef test_word():\n    assert count_occurrences(\"banana\", \"na\") == 2\n\n\ndef test_absent():\n    assert count_occurrences(\"abc\", \"z\") == 0\n",
    "fixed.py": "def count_occurrences(text, sub):\n    \"\"\"Return how many non-overlapping times sub appears in text.\"\"\"\n    return text.count(sub)\n"
  },
  "ends_with_any": {
    "buggy.py": "def ends_with_any(text, suffixes):\n    \"\"\"Return True when text ends with any suffix.\"\"\"\n    return text.endswith(suffixes[0])\n",
    "test_buggy.py": "from buggy import ends_with_any\n\n\ndef test_first_suffix():\n    assert ends_with_any(\"report.txt\", [\".txt\", \".md\"]) is True\n\n\ndef test_second_suffix():\n    assert ends_with_any(\"report.md\", [\".txt\", \".md\"]) is True\n\n\ndef test_no_suffix():\n    assert ends_with_any(\"report.csv\", [\".txt\", \".md\"]) is False\n",
    "fixed.py": "def ends_with_any(text, suffixes):\n    \"\"\"Return True when text ends with any suffix.\"\"\"\n    return any(text.endswith(suffix) for suffix in suffixes)\n"
  },
  "even_indices": {
    "buggy.py": "def even_indices(items):\n    \"\"\"Return the items at even indices.\"\"\"\n    return items[1::2]\n",
    "test_buggy.py": "from buggy import even_indices\n\n\ndef test_numbers():\n    assert even_indices([10, 20, 30, 40, 50]) == [10, 30, 50]\n\n\ndef test_letters():\n    assert even_indices([\"a\", \"b\", \"c\", \"d\"]) == [\"a\", \"c\"]\n\n\ndef test_empty():\n    assert even_indices([]) == []\n",
    "fixed.py": "def even_indices(items):\n    \"\"\"Return the items at even indices.\"\"\"\n    return items[0::2]\n"
  },
  "first_nonempty": {
    "buggy.py": "def first_nonempty(strings):\n    \"\"\"Return the first non-empty string, or an empty string.\"\"\"\n    return strings[0]\n",
    "test_buggy.py": "from buggy import first_nonempty\n\n\ndef test_skips_empty():\n    assert first_nonempty([\"\", \"x\", \"y\"]) == \"x\"\n\n\ndef test_single():\n    assert first_nonempty([\"a\"]) == \"a\"\n\n\ndef test_all_empty():\n    assert first_nonempty([\"\", \"\"]) == \"\"\n",
    "fixed.py": "def first_nonempty(strings):\n    \"\"\"Return the first non-empty string, or an empty string.\"\"\"\n    return next((value for value in strings if value), \"\")\n"
  },
  "grid_sum": {
    "buggy.py": "def grid_sum(grid):\n    \"\"\"Return the sum of every number in a rectangular grid.\"\"\"\n    return sum(row[0] for row in grid)\n",
    "test_buggy.py": "from buggy import grid_sum\n\n\ndef test_two_rows():\n    assert grid_sum([[1, 2], [3, 4]]) == 10\n\n\ndef test_empty():\n    assert grid_sum([]) == 0\n\n\ndef test_single():\n    assert grid_sum([[5]]) == 5\n",
    "fixed.py": "def grid_sum(grid):\n    \"\"\"Return the sum of every number in a rectangular grid.\"\"\"\n    return sum(sum(row) for row in grid)\n"
  },
  "initials": {
    "buggy.py": "def initials(name):\n    \"\"\"Return uppercase dot-separated initials with a trailing dot.\"\"\"\n    return \"\".join(word[0] for word in name.split())\n",
    "test_buggy.py": "from buggy import initials\n\n\ndef test_two_words():\n    assert initials(\"ada lovelace\") == \"A.L.\"\n\n\ndef test_three_words():\n    assert initials(\"grace brewster hopper\") == \"G.B.H.\"\n\n\ndef test_empty():\n    assert initials(\"\") == \"\"\n",
    "fixed.py": "def initials(name):\n    \"\"\"Return uppercase dot-separated initials with a trailing dot.\"\"\"\n    return \"\".join(word[0].upper() + \".\" for word in name.split())\n"
  },
  "is_sorted": {
    "buggy.py": "def is_sorted(items):\n    \"\"\"Return True when items are in non-decreasing order.\"\"\"\n    return items == sorted(items, reverse=True)\n",
    "test_buggy.py": "from buggy import is_sorted\n\n\ndef test_sorted():\n    assert is_sorted([1, 2, 2, 3]) is True\n\n\ndef test_descending():\n    assert is_sorted([3, 2]) is False\n\n\ndef test_empty():\n    assert is_sorted([]) is True\n",
    "fixed.py": "def is_sorted(items):\n    \"\"\"Return True when items are in non-decreasing order.\"\"\"\n    return items == sorted(items)\n"
  },
  "keep_positive": {
    "buggy.py": "def keep_positive(values):\n    \"\"\"Return only the values strictly greater than zero.\"\"\"\n    return [value for value in values if value >= 0]\n",
    "test_buggy.py": "from buggy import keep_positive\n\n\ndef test_mixed():\n    assert keep_positive([-1, 0, 2]) == [2]\n\n\ndef test_zero_only():\n    assert keep_positive([0]) == []\n\n\ndef test_positive_only():\n    assert keep_positive([1, 2]) == [1, 2]\n",
    "fixed.py": "def keep_positive(values):\n    \"\"\"Return only the values strictly greater than zero.\"\"\"\n    return [value for value in values if value > 0]\n"
  },
  "last_word": {
    "buggy.py": "def last_word(text):\n    \"\"\"Return the last whitespace-separated word.\"\"\"\n    return text.split()[0]\n",
    "test_buggy.py": "from buggy import last_word\n\n\ndef test_three_words():\n    assert last_word(\"alpha beta gamma\") == \"gamma\"\n\n\ndef test_single():\n    assert last_word(\"solo\") == \"solo\"\n\n\ndef test_extra_spaces():\n    assert last_word(\"  a  b  \") == \"b\"\n",
    "fixed.py": "def last_word(text):\n    \"\"\"Return the last whitespace-separated word.\"\"\"\n    return text.split()[-1]\n"
  },
  "mask_email": {
    "buggy.py": "def mask_email(email):\n    \"\"\"Mask the local part of an email, keeping the domain.\"\"\"\n    return email\n",
    "test_buggy.py": "from buggy import mask_email\n\n\ndef test_example():\n    assert mask_email(\"alice@example.com\") == \"a***@example.com\"\n\n\ndef test_short():\n    assert mask_email(\"bob@test.io\") == \"b***@test.io\"\n\n\ndef test_one_letter():\n    assert mask_email(\"a@x.y\") == \"a***@x.y\"\n",
    "fixed.py": "def mask_email(email):\n    \"\"\"Mask the local part of an email, keeping the domain.\"\"\"\n    local, domain = email.split(\"@\")\n    return local[0] + \"***@\" + domain\n"
  },
  "pairwise_diff": {
    "buggy.py": "def pairwise_diff(values):\n    \"\"\"Return b - a for each adjacent pair (a, b).\"\"\"\n    return [a - b for a, b in zip(values, values[1:])]\n",
    "test_buggy.py": "from buggy import pairwise_diff\n\n\ndef test_rising():\n    assert pairwise_diff([1, 4, 9]) == [3, 5]\n\n\ndef test_falling():\n    assert pairwise_diff([5, 3, 1]) == [-2, -2]\n\n\ndef test_single():\n    assert pairwise_diff([7]) == []\n",
    "fixed.py": "def pairwise_diff(values):\n    \"\"\"Return b - a for each adjacent pair (a, b).\"\"\"\n    return [b - a for a, b in zip(values, values[1:])]\n"
  },
  "repeat_chars": {
    "buggy.py": "def repeat_chars(text, times):\n    \"\"\"Repeat each character times times.\"\"\"\n    return \"\".join(char * (times + 1) for char in text)\n",
    "test_buggy.py": "from buggy import repeat_chars\n\n\ndef test_twice():\n    assert repeat_chars(\"ab\", 2) == \"aabb\"\n\n\ndef test_zero():\n    assert repeat_chars(\"x\", 0) == \"\"\n\n\ndef test_once():\n    assert repeat_chars(\"hi\", 1) == \"hi\"\n",
    "fixed.py": "def repeat_chars(text, times):\n    \"\"\"Repeat each character times times.\"\"\"\n    return \"\".join(char * times for char in text)\n"
  },
  "running_max": {
    "buggy.py": "def running_max(values):\n    \"\"\"Return the cumulative maximum after each value.\"\"\"\n    return [max(values)] * len(values)\n",
    "test_buggy.py": "from buggy import running_max\n\n\ndef test_peak():\n    assert running_max([1, 3, 2]) == [1, 3, 3]\n\n\ndef test_descending():\n    assert running_max([5, 4]) == [5, 5]\n\n\ndef test_empty():\n    assert running_max([]) == []\n",
    "fixed.py": "def running_max(values):\n    \"\"\"Return the cumulative maximum after each value.\"\"\"\n    result = []\n    current = None\n    for value in values:\n        current = value if current is None else max(current, value)\n        result.append(current)\n    return result\n"
  },
  "safe_int": {
    "buggy.py": "def safe_int(text, default=0):\n    \"\"\"Parse an integer, returning default on failure.\"\"\"\n    return int(text)\n",
    "test_buggy.py": "from buggy import safe_int\n\n\ndef test_number():\n    assert safe_int(\"42\") == 42\n\n\ndef test_default():\n    assert safe_int(\"nope\") == 0\n\n\ndef test_custom_default():\n    assert safe_int(\"nope\", -1) == -1\n",
    "fixed.py": "def safe_int(text, default=0):\n    \"\"\"Parse an integer, returning default on failure.\"\"\"\n    try:\n        return int(text)\n    except (TypeError, ValueError):\n        return default\n"
  },
  "sum_even": {
    "buggy.py": "def sum_even(values):\n    \"\"\"Return the sum of the even values.\"\"\"\n    return sum(value for value in values if value % 2)\n",
    "test_buggy.py": "from buggy import sum_even\n\n\ndef test_mixed():\n    assert sum_even([1, 2, 3, 4]) == 6\n\n\ndef test_odd_only():\n    assert sum_even([1, 3]) == 0\n\n\ndef test_empty():\n    assert sum_even([]) == 0\n",
    "fixed.py": "def sum_even(values):\n    \"\"\"Return the sum of the even values.\"\"\"\n    return sum(value for value in values if value % 2 == 0)\n"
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
