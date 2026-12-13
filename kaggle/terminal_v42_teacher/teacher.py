"""Kaggle T4 teacher run for the frozen v42 multi-line terminal tasks.

Twelve fresh code-repair tasks need a loop, conditional, recursion or
accumulator rewrite rather than a one-line literal swap. Primary teacher:
Qwen/Qwen2.5-Coder-14B-Instruct-AWQ in 4-bit AWQ. Fallback:
Qwen/Qwen2.5-Coder-7B-Instruct in 4-bit nf4. The v38 forced-inspection harness
is preserved: ``cat buggy.py`` plus ``cat test_buggy.py`` are executed as setup
observations, every turn is exactly one fenced bash command, commands run with
a 30 second timeout, at most 8 turns are allowed, and a hidden pytest run after
every turn records success. Every trajectory, including failures, is kept. The
kernel needs no dataset.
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
REQUESTED_MODEL = "Qwen/Qwen2.5-Coder-14B-Instruct-AWQ"
FALLBACK_MODEL = "Qwen/Qwen2.5-Coder-7B-Instruct"

TASKS = {
  "balanced_brackets": {
    "buggy.py": "def balanced_brackets(text):\n    \"\"\"Return True when every bracket is balanced and properly nested.\"\"\"\n    return text.count(\"(\") == text.count(\")\")\n",
    "test_buggy.py": "from buggy import balanced_brackets\n\n\ndef test_all_pairs():\n    assert balanced_brackets(\"()[]{}\") is True\n\n\ndef test_unmatched():\n    assert balanced_brackets(\"(]\") is False\n\n\ndef test_wrong_order():\n    assert balanced_brackets(\"([)]\") is False\n\n\ndef test_no_brackets():\n    assert balanced_brackets(\"plain text\") is True\n",
    "fixed.py": "def balanced_brackets(text):\n    \"\"\"Return True when every bracket is balanced and properly nested.\"\"\"\n    pairs = {\")\": \"(\", \"]\": \"[\", \"}\": \"{\"}\n    stack = []\n    for char in text:\n        if char in \"([{\":\n            stack.append(char)\n        elif char in pairs:\n            if not stack or stack.pop() != pairs[char]:\n                return False\n    return not stack\n"
  },
  "binary_search_index": {
    "buggy.py": "def binary_search_index(values, target):\n    \"\"\"Return the index of target in a sorted list, or -1 when absent.\"\"\"\n    return 0 if target in values else -1\n",
    "test_buggy.py": "from buggy import binary_search_index\n\n\ndef test_middle():\n    assert binary_search_index([1, 3, 5, 7], 5) == 2\n\n\ndef test_first():\n    assert binary_search_index([1, 3, 5, 7], 1) == 0\n\n\ndef test_absent():\n    assert binary_search_index([1, 3, 5, 7], 4) == -1\n\n\ndef test_empty():\n    assert binary_search_index([], 9) == -1\n",
    "fixed.py": "def binary_search_index(values, target):\n    \"\"\"Return the index of target in a sorted list, or -1 when absent.\"\"\"\n    low = 0\n    high = len(values) - 1\n    while low <= high:\n        middle = (low + high) // 2\n        if values[middle] == target:\n            return middle\n        if values[middle] < target:\n            low = middle + 1\n        else:\n            high = middle - 1\n    return -1\n"
  },
  "chunk_by_size": {
    "buggy.py": "def chunk_by_size(values, size):\n    \"\"\"Split values into consecutive chunks of at most size items.\"\"\"\n    return [values]\n",
    "test_buggy.py": "from buggy import chunk_by_size\n\n\ndef test_remainder():\n    assert chunk_by_size([1, 2, 3, 4, 5], 2) == [[1, 2], [3, 4], [5]]\n\n\ndef test_empty():\n    assert chunk_by_size([], 2) == []\n\n\ndef test_large_chunk():\n    assert chunk_by_size([1, 2], 5) == [[1, 2]]\n",
    "fixed.py": "def chunk_by_size(values, size):\n    \"\"\"Split values into consecutive chunks of at most size items.\"\"\"\n    chunks = []\n    for start in range(0, len(values), size):\n        chunks.append(values[start:start + size])\n    return chunks\n"
  },
  "compress_ranges": {
    "buggy.py": "def compress_ranges(numbers):\n    \"\"\"Compress sorted integers into inclusive ranges like \"1-3\".\"\"\"\n    return [str(number) for number in numbers]\n",
    "test_buggy.py": "from buggy import compress_ranges\n\n\ndef test_mixed_runs():\n    assert compress_ranges([1, 2, 3, 5]) == [\"1-3\", \"5\"]\n\n\ndef test_singletons():\n    assert compress_ranges([1, 3, 5]) == [\"1\", \"3\", \"5\"]\n\n\ndef test_empty():\n    assert compress_ranges([]) == []\n\n\ndef test_pair():\n    assert compress_ranges([4, 5]) == [\"4-5\"]\n",
    "fixed.py": "def compress_ranges(numbers):\n    \"\"\"Compress sorted integers into inclusive ranges like \"1-3\".\"\"\"\n    if not numbers:\n        return []\n    ranges = []\n    start = previous = numbers[0]\n    for number in numbers[1:]:\n        if number == previous + 1:\n            previous = number\n            continue\n        ranges.append(str(start) if start == previous\n                      else f\"{start}-{previous}\")\n        start = previous = number\n    ranges.append(str(start) if start == previous\n                  else f\"{start}-{previous}\")\n    return ranges\n"
  },
  "dedupe_adjacent": {
    "buggy.py": "def dedupe_adjacent(values):\n    \"\"\"Remove consecutive duplicate values, keeping order.\"\"\"\n    return list(set(values))\n",
    "test_buggy.py": "from buggy import dedupe_adjacent\n\n\ndef test_runs():\n    assert dedupe_adjacent([1, 1, 2, 2, 1]) == [1, 2, 1]\n\n\ndef test_repeated_later():\n    assert dedupe_adjacent([1, 2, 1]) == [1, 2, 1]\n\n\ndef test_empty():\n    assert dedupe_adjacent([]) == []\n",
    "fixed.py": "def dedupe_adjacent(values):\n    \"\"\"Remove consecutive duplicate values, keeping order.\"\"\"\n    result = []\n    for value in values:\n        if not result or result[-1] != value:\n            result.append(value)\n    return result\n"
  },
  "factorize": {
    "buggy.py": "def factorize(number):\n    \"\"\"Return the prime factors of number in ascending order.\"\"\"\n    return [number]\n",
    "test_buggy.py": "from buggy import factorize\n\n\ndef test_composite():\n    assert factorize(12) == [2, 2, 3]\n\n\ndef test_prime():\n    assert factorize(13) == [13]\n\n\ndef test_one():\n    assert factorize(1) == []\n",
    "fixed.py": "def factorize(number):\n    \"\"\"Return the prime factors of number in ascending order.\"\"\"\n    factors = []\n    divisor = 2\n    while divisor * divisor <= number:\n        while number % divisor == 0:\n            factors.append(divisor)\n            number //= divisor\n        divisor += 1\n    if number > 1:\n        factors.append(number)\n    return factors\n"
  },
  "flatten_nested": {
    "buggy.py": "def flatten_nested(values):\n    \"\"\"Flatten arbitrarily nested lists into one list.\"\"\"\n    return list(values)\n",
    "test_buggy.py": "from buggy import flatten_nested\n\n\ndef test_deep():\n    assert flatten_nested([1, [2, [3]], 4]) == [1, 2, 3, 4]\n\n\ndef test_empty():\n    assert flatten_nested([]) == []\n\n\ndef test_shallow():\n    assert flatten_nested([[1, 2], [3]]) == [1, 2, 3]\n",
    "fixed.py": "def flatten_nested(values):\n    \"\"\"Flatten arbitrarily nested lists into one list.\"\"\"\n    result = []\n    for value in values:\n        if isinstance(value, list):\n            result.extend(flatten_nested(value))\n        else:\n            result.append(value)\n    return result\n"
  },
  "group_by_parity": {
    "buggy.py": "def group_by_parity(values):\n    \"\"\"Group values into even and odd lists, preserving order.\"\"\"\n    return {\"even\": values, \"odd\": []}\n",
    "test_buggy.py": "from buggy import group_by_parity\n\n\ndef test_mixed():\n    assert group_by_parity([1, 2, 3, 4]) == {\"even\": [2, 4],\n                                             \"odd\": [1, 3]}\n\n\ndef test_empty():\n    assert group_by_parity([]) == {\"even\": [], \"odd\": []}\n\n\ndef test_single():\n    assert group_by_parity([2]) == {\"even\": [2], \"odd\": []}\n",
    "fixed.py": "def group_by_parity(values):\n    \"\"\"Group values into even and odd lists, preserving order.\"\"\"\n    groups = {\"even\": [], \"odd\": []}\n    for value in values:\n        key = \"even\" if value % 2 == 0 else \"odd\"\n        groups[key].append(value)\n    return groups\n"
  },
  "insert_sorted": {
    "buggy.py": "def insert_sorted(values, value):\n    \"\"\"Insert value into an already sorted list and return a new list.\"\"\"\n    return values + [value]\n",
    "test_buggy.py": "from buggy import insert_sorted\n\n\ndef test_middle():\n    assert insert_sorted([1, 3, 5], 4) == [1, 3, 4, 5]\n\n\ndef test_empty():\n    assert insert_sorted([], 2) == [2]\n\n\ndef test_end():\n    assert insert_sorted([1, 2], 3) == [1, 2, 3]\n",
    "fixed.py": "def insert_sorted(values, value):\n    \"\"\"Insert value into an already sorted list and return a new list.\"\"\"\n    result = list(values)\n    index = 0\n    while index < len(result) and result[index] <= value:\n        index += 1\n    result.insert(index, value)\n    return result\n"
  },
  "longest_run": {
    "buggy.py": "def longest_run(values):\n    \"\"\"Return the length of the longest run of equal values.\"\"\"\n    return len(values)\n",
    "test_buggy.py": "from buggy import longest_run\n\n\ndef test_mixed():\n    assert longest_run([1, 1, 2, 2, 2, 3]) == 3\n\n\ndef test_all_distinct():\n    assert longest_run([1, 2, 3]) == 1\n\n\ndef test_empty():\n    assert longest_run([]) == 0\n",
    "fixed.py": "def longest_run(values):\n    \"\"\"Return the length of the longest run of equal values.\"\"\"\n    best = 0\n    current = 0\n    previous = None\n    for value in values:\n        if value == previous:\n            current += 1\n        else:\n            current = 1\n            previous = value\n        best = max(best, current)\n    return best\n"
  },
  "merge_sorted": {
    "buggy.py": "def merge_sorted(left, right):\n    \"\"\"Merge two ascending lists into one ascending list.\"\"\"\n    return left + right\n",
    "test_buggy.py": "from buggy import merge_sorted\n\n\ndef test_interleaved():\n    assert merge_sorted([1, 4], [2, 3]) == [1, 2, 3, 4]\n\n\ndef test_empty_left():\n    assert merge_sorted([], [1]) == [1]\n\n\ndef test_empty_right():\n    assert merge_sorted([1, 2], []) == [1, 2]\n",
    "fixed.py": "def merge_sorted(left, right):\n    \"\"\"Merge two ascending lists into one ascending list.\"\"\"\n    merged = []\n    i = j = 0\n    while i < len(left) and j < len(right):\n        if left[i] <= right[j]:\n            merged.append(left[i])\n            i += 1\n        else:\n            merged.append(right[j])\n            j += 1\n    merged.extend(left[i:])\n    merged.extend(right[j:])\n    return merged\n"
  },
  "run_length_encode": {
    "buggy.py": "def run_length_encode(text):\n    \"\"\"Encode runs as character/count pairs.\"\"\"\n    return [(char, 1) for char in text]\n",
    "test_buggy.py": "from buggy import run_length_encode\n\n\ndef test_runs():\n    assert run_length_encode(\"aab\") == [(\"a\", 2), (\"b\", 1)]\n\n\ndef test_singletons():\n    assert run_length_encode(\"abc\") == [(\"a\", 1), (\"b\", 1), (\"c\", 1)]\n\n\ndef test_empty():\n    assert run_length_encode(\"\") == []\n",
    "fixed.py": "def run_length_encode(text):\n    \"\"\"Encode runs as character/count pairs.\"\"\"\n    if not text:\n        return []\n    encoded = []\n    current = text[0]\n    count = 1\n    for char in text[1:]:\n        if char == current:\n            count += 1\n            continue\n        encoded.append((current, count))\n        current = char\n        count = 1\n    encoded.append((current, count))\n    return encoded\n"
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
        "quantization": None,
        "load_backend": None,
    }
    errors = []

    def awq_ready() -> bool:
        try:
            import gptqmodel  # noqa: F401
            return True
        except Exception:
            return False

    def install_awq() -> bool:
        if awq_ready():
            return True
        try:
            print("gptqmodel missing; attempting pip install", flush=True)
            subprocess.check_call([
                sys.executable, "-m", "pip", "install", "-q",
                "gptqmodel",
            ], timeout=900)
        except Exception as exc:
            errors.append(f"gptqmodel install: {type(exc).__name__}: {exc}"
                          [:1500])
            print("gptqmodel install failed:", exc, flush=True)
            return False
        return awq_ready()

    if install_awq():
        try:
            print(f"loading {REQUESTED_MODEL} (4-bit AWQ)", flush=True)
            tokenizer = AutoTokenizer.from_pretrained(
                REQUESTED_MODEL, trust_remote_code=True)
            model = AutoModelForCausalLM.from_pretrained(
                REQUESTED_MODEL, device_map="auto",
                torch_dtype=torch.float16, trust_remote_code=True,
                low_cpu_mem_usage=True)
            model.eval()
            info.update({
                "model": REQUESTED_MODEL,
                "quantization": "4-bit AWQ (int4, fp16 compute)",
                "load_backend": "gptqmodel",
            })
            print(f"loaded {REQUESTED_MODEL}", flush=True)
            return tokenizer, model, info
        except Exception as exc:
            message = f"{REQUESTED_MODEL}: {type(exc).__name__}: {exc}"
            errors.append(message[:1500])
            print("AWQ load failed:", message, flush=True)
            gc.collect()
            try:
                torch.cuda.empty_cache()
            except Exception:
                pass
    else:
        errors.append("gptqmodel unavailable; skipped 14B-AWQ")

    try:
        print(f"loading {FALLBACK_MODEL} (4-bit nf4)", flush=True)
        tokenizer = AutoTokenizer.from_pretrained(FALLBACK_MODEL)
        quantization = BitsAndBytesConfig(
            load_in_4bit=True, bnb_4bit_quant_type="nf4",
            bnb_4bit_compute_dtype=torch.float16,
            bnb_4bit_use_double_quant=True)
        model = AutoModelForCausalLM.from_pretrained(
            FALLBACK_MODEL, quantization_config=quantization,
            device_map="auto", low_cpu_mem_usage=True)
        model.eval()
        info.update({
            "model": FALLBACK_MODEL,
            "fallback_used": True,
            "fallback_reason": " | ".join(errors)[:2000],
            "quantization": "4-bit nf4 (double quant, float16 compute)",
            "load_backend": "bitsandbytes-nf4",
        })
        print(f"loaded {FALLBACK_MODEL}", flush=True)
        return tokenizer, model, info
    except Exception as exc:
        message = f"{FALLBACK_MODEL}: {type(exc).__name__}: {exc}"
        errors.append(message[:1500])
        print("fallback load failed:", message, flush=True)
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
            "quantization": load_info.get("quantization"),
            "load_backend": load_info.get("load_backend"),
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
        "quantization": load_info.get("quantization"),
        "load_backend": load_info.get("load_backend"),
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
        "quantization": None,
        "load_backend": None,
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
