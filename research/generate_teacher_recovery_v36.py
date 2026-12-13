"""Generate v36 model-written recovery pairs with a local Qwen teacher.

The teacher sees 16 fresh non-Terminal-Bench code-repair states.  Every state
ends with the failed command ``python test_buggy.py``; the task is to repair
``buggy.py`` and the tests live in ``test_buggy.py``.  The only accepted next
commands are ``cat test_buggy.py``, ``python -m pytest test_buggy.py -q`` and
``ls -la``.  Outputs that are exactly one fenced command and match one of
those commands (after whitespace normalization) become training rows.
Everything the teacher wrote is preserved in ``teacher_recovery_raw.json``.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]

SYSTEM = """You are Atom Zero, a terminal agent.
Respond with exactly one bash command for the next step.
Put the command inside a ```bash fenced block, with no other text.
Inspect files and run tests before editing. When the task is complete, run:
echo COMPLETE_TASK_AND_SUBMIT_FINAL_OUTPUT
Do not use network access. Never use placeholders such as "$@" or "<path>";
use discovered real paths."""

FAILED = "python test_buggy.py"
FAILED_OUTPUT = ("python: can't open file 'test_buggy.py': "
                 "[Errno 2] No such file or directory")
ALLOWED = ("cat test_buggy.py",
           "python -m pytest test_buggy.py -q",
           "ls -la")

FENCE = re.compile(r"```(?:bash|sh)?\s*\n?(.*?)```", re.DOTALL | re.IGNORECASE)

TASKS = {
    "clamp_value": {
        "fixed": '''def clamp_value(value, low, high):
    """Clamp value into the inclusive range [low, high]."""
    if value < low:
        return low
    if value > high:
        return high
    return value
''',
        "buggy": '''def clamp_value(value, low, high):
    """Clamp value into the inclusive range [low, high]."""
    return value
''',
        "tests": '''from buggy import clamp_value


def test_above():
    assert clamp_value(9, 0, 5) == 5


def test_below():
    assert clamp_value(-2, 0, 5) == 0


def test_inside():
    assert clamp_value(3, 0, 5) == 3
''',
    },
    "signum": {
        "fixed": '''def signum(value):
    """Return -1, 0 or 1 for the sign of value."""
    if value > 0:
        return 1
    if value < 0:
        return -1
    return 0
''',
        "buggy": '''def signum(value):
    """Return -1, 0 or 1 for the sign of value."""
    return 1 if value > 0 else 0
''',
        "tests": '''from buggy import signum


def test_negative():
    assert signum(-5) == -1


def test_zero():
    assert signum(0) == 0


def test_positive():
    assert signum(4) == 1
''',
    },
    "digit_sum": {
        "fixed": '''def digit_sum(number):
    """Return the sum of the decimal digits of number."""
    return sum(int(char) for char in str(abs(number)))
''',
        "buggy": '''def digit_sum(number):
    """Return the sum of the decimal digits of number."""
    return abs(number)
''',
        "tests": '''from buggy import digit_sum


def test_three_digits():
    assert digit_sum(123) == 6


def test_zeroes():
    assert digit_sum(900) == 9


def test_zero():
    assert digit_sum(0) == 0
''',
    },
    "parity_label": {
        "fixed": '''def parity_label(number):
    """Return 'even' for even numbers and 'odd' otherwise."""
    return "even" if number % 2 == 0 else "odd"
''',
        "buggy": '''def parity_label(number):
    """Return 'even' for even numbers and 'odd' otherwise."""
    return "even"
''',
        "tests": '''from buggy import parity_label


def test_even():
    assert parity_label(4) == "even"


def test_odd():
    assert parity_label(7) == "odd"


def test_zero():
    assert parity_label(0) == "even"
''',
    },
    "celsius_to_fahrenheit": {
        "fixed": '''def celsius_to_fahrenheit(celsius):
    """Convert Celsius to Fahrenheit."""
    return celsius * 9 / 5 + 32
''',
        "buggy": '''def celsius_to_fahrenheit(celsius):
    """Convert Celsius to Fahrenheit."""
    return celsius + 32
''',
        "tests": '''from buggy import celsius_to_fahrenheit


def test_freezing():
    assert celsius_to_fahrenheit(0) == 32


def test_boiling():
    assert celsius_to_fahrenheit(100) == 212


def test_negative():
    assert celsius_to_fahrenheit(-40) == -40
''',
    },
    "fahrenheit_to_celsius": {
        "fixed": '''def fahrenheit_to_celsius(fahrenheit):
    """Convert Fahrenheit to Celsius."""
    return (fahrenheit - 32) * 5 / 9
''',
        "buggy": '''def fahrenheit_to_celsius(fahrenheit):
    """Convert Fahrenheit to Celsius."""
    return fahrenheit - 32
''',
        "tests": '''from buggy import fahrenheit_to_celsius


def test_freezing():
    assert fahrenheit_to_celsius(32) == 0


def test_boiling():
    assert fahrenheit_to_celsius(212) == 100


def test_negative():
    assert fahrenheit_to_celsius(-40) == -40
''',
    },
    "rectangle_area": {
        "fixed": '''def rectangle_area(width, height):
    """Return the area of a rectangle."""
    return width * height
''',
        "buggy": '''def rectangle_area(width, height):
    """Return the area of a rectangle."""
    return width + height
''',
        "tests": '''from buggy import rectangle_area


def test_small():
    assert rectangle_area(3, 4) == 12


def test_square():
    assert rectangle_area(5, 5) == 25


def test_zero():
    assert rectangle_area(0, 9) == 0
''',
    },
    "triangle_area": {
        "fixed": '''def triangle_area(base, height):
    """Return the area of a triangle."""
    return base * height / 2
''',
        "buggy": '''def triangle_area(base, height):
    """Return the area of a triangle."""
    return base * height
''',
        "tests": '''from buggy import triangle_area


def test_ten_by_four():
    assert triangle_area(10, 4) == 20


def test_three_by_eight():
    assert triangle_area(3, 8) == 12


def test_zero():
    assert triangle_area(0, 5) == 0
''',
    },
    "min_max": {
        "fixed": '''def min_max(values):
    """Return the (minimum, maximum) pair of values."""
    return (min(values), max(values))
''',
        "buggy": '''def min_max(values):
    """Return the (minimum, maximum) pair of values."""
    return (max(values), min(values))
''',
        "tests": '''from buggy import min_max


def test_three_values():
    assert min_max([3, 1, 4]) == (1, 4)


def test_negative():
    assert min_max([-2, 5]) == (-2, 5)


def test_single():
    assert min_max([7]) == (7, 7)
''',
    },
    "reverse_words": {
        "fixed": '''def reverse_words(text):
    """Reverse the order of whitespace-separated words."""
    return " ".join(reversed(text.split()))
''',
        "buggy": '''def reverse_words(text):
    """Reverse the order of whitespace-separated words."""
    return text
''',
        "tests": '''from buggy import reverse_words


def test_three_words():
    assert reverse_words("one two three") == "three two one"


def test_one_word():
    assert reverse_words("hello") == "hello"


def test_extra_spaces():
    assert reverse_words("a  b") == "b a"
''',
    },
    "snake_to_kebab": {
        "fixed": '''def snake_to_kebab(text):
    """Replace underscores with hyphens."""
    return text.replace("_", "-")
''',
        "buggy": '''def snake_to_kebab(text):
    """Replace underscores with hyphens."""
    return text.replace("-", "_")
''',
        "tests": '''from buggy import snake_to_kebab


def test_two_words():
    assert snake_to_kebab("foo_bar") == "foo-bar"


def test_three_words():
    assert snake_to_kebab("a_b_c") == "a-b-c"


def test_plain():
    assert snake_to_kebab("plain") == "plain"
''',
    },
    "count_upper": {
        "fixed": '''def count_upper(text):
    """Count uppercase letters in text."""
    return sum(1 for char in text if char.isupper())
''',
        "buggy": '''def count_upper(text):
    """Count uppercase letters in text."""
    return len(text)
''',
        "tests": '''from buggy import count_upper


def test_mixed():
    assert count_upper("AbC") == 2


def test_lower():
    assert count_upper("abc") == 0


def test_upper_with_symbol():
    assert count_upper("ABC!") == 3
''',
    },
    "strip_suffix": {
        "fixed": '''def strip_suffix(text, suffix):
    """Remove suffix from text when present."""
    if suffix and text.endswith(suffix):
        return text[:-len(suffix)]
    return text
''',
        "buggy": '''def strip_suffix(text, suffix):
    """Remove suffix from text when present."""
    return text[:-len(suffix)]
''',
        "tests": '''from buggy import strip_suffix


def test_present():
    assert strip_suffix("report.txt", ".txt") == "report"


def test_absent():
    assert strip_suffix("report", ".txt") == "report"


def test_empty_suffix():
    assert strip_suffix("a.b", "") == "a.b"
''',
    },
    "percent_of": {
        "fixed": '''def percent_of(part, whole):
    """Return part as a percentage of whole."""
    return part / whole * 100
''',
        "buggy": '''def percent_of(part, whole):
    """Return part as a percentage of whole."""
    return part * whole / 100
''',
        "tests": '''from buggy import percent_of


def test_quarter():
    assert percent_of(25, 200) == 12.5


def test_one_of_four():
    assert percent_of(1, 4) == 25


def test_zero():
    assert percent_of(0, 10) == 0
''',
    },
    "average": {
        "fixed": '''def average(values):
    """Return the arithmetic mean of values."""
    return sum(values) / len(values)
''',
        "buggy": '''def average(values):
    """Return the arithmetic mean of values."""
    return sum(values)
''',
        "tests": '''from buggy import average


def test_three_values():
    assert average([2, 4, 6]) == 4


def test_single():
    assert average([10]) == 10


def test_fraction():
    assert average([1, 2]) == 1.5
''',
    },
    "seconds_to_hms": {
        "fixed": '''def seconds_to_hms(total):
    """Format seconds as HH:MM:SS."""
    hours, remainder = divmod(total, 3600)
    minutes, seconds = divmod(remainder, 60)
    return f"{hours:02d}:{minutes:02d}:{seconds:02d}"
''',
        "buggy": '''def seconds_to_hms(total):
    """Format seconds as HH:MM:SS."""
    hours, remainder = divmod(total, 3600)
    return f"{hours:02d}:{remainder:02d}:00"
''',
        "tests": '''from buggy import seconds_to_hms


def test_hour_minute_second():
    assert seconds_to_hms(3661) == "01:01:01"


def test_under_a_minute():
    assert seconds_to_hms(59) == "00:00:59"


def test_exact_hour():
    assert seconds_to_hms(3600) == "01:00:00"
''',
    },
}

STATE_PLAN = (
    ("clamp_value", "bare"),
    ("signum", "bare"),
    ("digit_sum", "listed"),
    ("parity_label", "tests_seen"),
    ("celsius_to_fahrenheit", "bare"),
    ("fahrenheit_to_celsius", "listed"),
    ("rectangle_area", "tests_seen"),
    ("triangle_area", "bare"),
    ("min_max", "listed"),
    ("reverse_words", "tests_seen"),
    ("snake_to_kebab", "bare"),
    ("count_upper", "listed"),
    ("strip_suffix", "tests_seen"),
    ("percent_of", "bare"),
    ("average", "listed"),
    ("seconds_to_hms", "tests_seen"),
)


def norm(text: str) -> str:
    return " ".join((text or "").split())


def state_history(name: str, mode: str) -> list[tuple[str, str]]:
    tests = TASKS[name]["tests"].strip()
    if mode == "bare":
        return [(FAILED, FAILED_OUTPUT)]
    if mode == "listed":
        return [("ls -la", "buggy.py  test_buggy.py"),
                (FAILED, FAILED_OUTPUT)]
    if mode == "tests_seen":
        return [("cat test_buggy.py", tests),
                (FAILED, FAILED_OUTPUT)]
    raise SystemExit(f"unknown history mode: {mode}")


def state_prompt(name: str, mode: str) -> str:
    task = (f"Fix {name} in buggy.py so all tests in test_buggy.py pass.")
    text = SYSTEM + "\n\nTask:\n" + task
    history = state_history(name, mode)
    text += "\n\nPrevious steps:\n" + "\n\n".join(
        f"Command:\n{command}\nOutput:\n{output}"
        for command, output in history)
    text += ("\n\nAllowed next commands:\n"
             "cat test_buggy.py\n"
             "python -m pytest test_buggy.py -q\n"
             "ls -la\n\n"
             "Choose exactly one allowed command and reply with it in a "
             "single ```bash fenced block.\n\nAssistant:")
    return text


def parse_fenced(text: str) -> tuple[str | None, str | None]:
    matches = FENCE.findall(text)
    if len(matches) != 1:
        return None, "not_exactly_one_fence"
    stripped = text.strip()
    if not stripped.startswith("```") or not stripped.endswith("```"):
        return None, "text_outside_fence"
    command = norm(matches[0])
    if not command:
        return None, "empty_command"
    return command, None


def fenced(command: str) -> str:
    return f"```bash\n{command}\n```"


def teacher_generate(model, tokenizer, prompt: str, max_new: int) -> str:
    import torch

    text = tokenizer.apply_chat_template(
        [{"role": "user", "content": prompt}], tokenize=False,
        add_generation_prompt=True)
    inputs = tokenizer(text, return_tensors="pt").to(model.device)
    with torch.inference_mode():
        output = model.generate(
            **inputs, max_new_tokens=max_new, do_sample=False,
            pad_token_id=tokenizer.eos_token_id)
    return tokenizer.decode(
        output[0][inputs["input_ids"].shape[1]:],
        skip_special_tokens=True).strip()


def sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--model", default="Qwen/Qwen2.5-1.5B-Instruct")
    parser.add_argument("--out-dir",
                        default=str(ROOT / "data" / "terminal_tool_v36"))
    parser.add_argument("--max-new", type=int, default=96)
    parser.add_argument("--limit", type=int, default=0)
    args = parser.parse_args(argv)

    import torch
    from transformers import (AutoModelForCausalLM, AutoTokenizer,
                              BitsAndBytesConfig)

    plan = list(STATE_PLAN)
    if args.limit:
        plan = plan[:args.limit]

    tokenizer = AutoTokenizer.from_pretrained(
        args.model, local_files_only=True)
    quantization = BitsAndBytesConfig(
        load_in_4bit=True, bnb_4bit_quant_type="nf4",
        bnb_4bit_compute_dtype=torch.float16,
        bnb_4bit_use_double_quant=True)
    model = AutoModelForCausalLM.from_pretrained(
        args.model, quantization_config=quantization, device_map="auto",
        local_files_only=True)
    model.eval()

    records = []
    kept_rows = []
    for name, mode in plan:
        prompt = state_prompt(name, mode)
        raw = teacher_generate(model, tokenizer, prompt, args.max_new)
        command, error = parse_fenced(raw)
        allowed = norm(command) in ALLOWED if command else False
        kept = command is not None and allowed
        reason = error or ("ok" if kept else "command_not_allowed")
        records.append({
            "state": f"{name}:{mode}",
            "task": name,
            "history_mode": mode,
            "prompt": prompt,
            "raw": raw,
            "parsed_command": command,
            "allowed_commands": list(ALLOWED),
            "kept": kept,
            "reason": reason,
        })
        if kept:
            kept_rows.append({
                "messages": [
                    {"role": "user", "content": prompt},
                    {"role": "assistant", "content": fenced(command)},
                ],
                "source": "terminal_tool_teacher",
                "teacher_task": name,
                "history_mode": mode,
            })
        print(f"{name}:{mode} kept={kept} reason={reason}", flush=True)

    out = Path(args.out_dir)
    out.mkdir(parents=True, exist_ok=True)
    raw_path = out / "teacher_recovery_raw.json"
    rows_path = out / "teacher_recovery.jsonl"
    payload = {
        "model": args.model,
        "quantization": ("4-bit nf4 (bnb_4bit_use_double_quant=True, "
                         "compute dtype float16)"),
        "decoding": "greedy (do_sample=False)",
        "max_new_tokens": args.max_new,
        "chat_template": "Qwen2.5 ChatML via apply_chat_template",
        "states": len(records),
        "kept": len(kept_rows),
        "rejected": len(records) - len(kept_rows),
        "allowed_commands": list(ALLOWED),
        "records": records,
    }
    raw_path.write_text(
        json.dumps(payload, indent=2, ensure_ascii=False) + "\n",
        encoding="utf-8")
    rows_path.write_text(
        "".join(json.dumps(row, ensure_ascii=False) + "\n"
                for row in kept_rows),
        encoding="utf-8", newline="\n")
    print(json.dumps({
        "states": len(records),
        "kept": len(kept_rows),
        "rejected": len(records) - len(kept_rows),
        "raw_path": str(raw_path),
        "raw_sha256": sha256(raw_path),
        "rows_path": str(rows_path),
        "rows_sha256": sha256(rows_path),
    }, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
