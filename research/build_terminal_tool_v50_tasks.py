"""Build and verify the twelve v50 final held-out code-repair tasks.

This is the final one-shot generalization holdout for the DAgger-trained 1.5B
terminal policy: it is never trained on. Each buggy body is a short wrong
algorithm, and every fixed body needs a real control-flow change (loop,
conditional, recursion, accumulator or index rewrite) adding 5-25 lines --
never a single literal or operator swap. Concepts are disjoint from both v45
(spiral, RPN, run-length, word wrap, anagrams, CSV, paths, ledger,
next-greater, column sums, simplify path, index words) and v46 (deep merge, bin
packing, base conversion, rain water, LIS, coin change, inversions, topo sort,
Hanoi, majority, pair sums, primes).

The builder rejects names already used by v33-v49, runs local pytest checks for
both variants, records the exact output tails, and refuses any fix outside the
5-25 added-line window.

Local only: no GPU, no Colab/Kaggle job, no training, no commit, and no
Terminal-Bench data is read.
"""
from __future__ import annotations

import difflib
import hashlib
import json
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
V50 = ROOT / "data" / "terminal_tool_v50"
TASKS_ROOT = V50 / "tasks"
PRIOR_VERSIONS = tuple(f"v{number}" for number in range(33, 50))

TASKS = {
    "morse_decode": {
        "buggy": '''def morse_decode(text):
    """Decode Morse code; letters are space separated and words use " / "."""
    return text.replace(" ", "").replace("/", "")
''',
        "fixed": '''def morse_decode(text):
    """Decode Morse code; letters are space separated and words use " / "."""
    table = {
        ".-": "A", "-...": "B", "-.-.": "C", "-..": "D", ".": "E",
        "..-.": "F", "--.": "G", "....": "H", "..": "I", ".---": "J",
        "-.-": "K", ".-..": "L", "--": "M", "-.": "N", "---": "O",
        ".--.": "P", "--.-": "Q", ".-.": "R", "...": "S", "-": "T",
        "..-": "U", "...-": "V", ".--": "W", "-..-": "X", "-.--": "Y",
        "--..": "Z",
    }
    words = []
    for word in text.split(" / "):
        letters = []
        for code in word.split():
            if code not in table:
                raise ValueError("unknown code: " + code)
            letters.append(table[code])
        words.append("".join(letters))
    return " ".join(words)
''',
        "tests": '''import pytest

from buggy import morse_decode


def test_sos():
    assert morse_decode("... --- ...") == "SOS"


def test_two_words():
    text = ".... . .-.. .-.. --- / .-- --- .-. .-.. -.."
    assert morse_decode(text) == "HELLO WORLD"


def test_empty_text():
    assert morse_decode("") == ""


def test_short_words():
    assert morse_decode(".- / -...") == "A B"


def test_unknown_code_rejected():
    with pytest.raises(ValueError):
        morse_decode(".--.-")
''',
    },
    "template_render": {
        "buggy": '''def template_render(template, values):
    """Replace {key} placeholders with values, raising KeyError when missing."""
    for key, value in values.items():
        template = template.replace("{" + key + "}", str(value), 1)
    return template
''',
        "fixed": '''def template_render(template, values):
    """Replace {key} placeholders with values, raising KeyError when missing."""
    result = []
    index = 0
    while index < len(template):
        char = template[index]
        if char == "{":
            end = template.find("}", index + 1)
            if end == -1:
                raise ValueError("unclosed placeholder")
            key = template[index + 1:end]
            if key not in values:
                raise KeyError(key)
            result.append(str(values[key]))
            index = end + 1
        else:
            result.append(char)
            index += 1
    return "".join(result)
''',
        "tests": '''import pytest

from buggy import template_render


def test_single_placeholder():
    assert template_render("Hi {name}!", {"name": "Ada"}) == "Hi Ada!"


def test_repeated_placeholder():
    assert template_render("{x} + {x} = {y}", {"x": 2, "y": 4}) == "2 + 2 = 4"


def test_no_placeholders():
    assert template_render("no slots", {}) == "no slots"


def test_missing_key_rejected():
    with pytest.raises(KeyError):
        template_render("Hi {name}", {})


def test_unclosed_placeholder_rejected():
    with pytest.raises(ValueError):
        template_render("{oops", {})
''',
    },
    "scrabble_score": {
        "buggy": '''def scrabble_score(word):
    """Return the Scrabble score of a word, ignoring non-letters."""
    return len(word)
''',
        "fixed": '''def scrabble_score(word):
    """Return the Scrabble score of a word, ignoring non-letters."""
    values = {
        "A": 1, "E": 1, "I": 1, "O": 1, "U": 1, "L": 1, "N": 1,
        "S": 1, "T": 1, "R": 1, "D": 2, "G": 2, "B": 3, "C": 3,
        "M": 3, "P": 3, "F": 4, "H": 4, "V": 4, "W": 4, "Y": 4,
        "K": 5, "J": 8, "X": 8, "Q": 10, "Z": 10,
    }
    total = 0
    for char in word.upper():
        if char in values:
            total += values[char]
    return total
''',
        "tests": '''from buggy import scrabble_score


def test_cabbage():
    assert scrabble_score("cabbage") == 14


def test_mixed_case_q():
    assert scrabble_score("Quiz") == 22


def test_empty_word():
    assert scrabble_score("") == 0


def test_ignores_punctuation():
    assert scrabble_score("!!!") == 0


def test_phrase_with_punctuation():
    assert scrabble_score("Hello, World!") == 17
''',
    },
    "luhn_check": {
        "buggy": '''def luhn_check(number):
    """Return True when the digit string passes the Luhn checksum."""
    return sum(int(digit) for digit in number) % 10 == 0
''',
        "fixed": '''def luhn_check(number):
    """Return True when the digit string passes the Luhn checksum."""
    if not number or not number.isdigit():
        return False
    total = 0
    double = False
    for char in reversed(number):
        digit = int(char)
        if double:
            digit *= 2
            if digit > 9:
                digit -= 9
        total += digit
        double = not double
    return total % 10 == 0
''',
        "tests": '''from buggy import luhn_check


def test_known_valid_card():
    assert luhn_check("79927398713") is True


def test_known_invalid_card():
    assert luhn_check("79927398710") is False


def test_zero_is_valid():
    assert luhn_check("0") is True


def test_long_valid_number():
    assert luhn_check("1234567812345670") is True


def test_letters_are_rejected():
    assert luhn_check("abc") is False


def test_empty_is_rejected():
    assert luhn_check("") is False
''',
    },
    "clock_angle": {
        "buggy": '''def clock_angle(hour, minute):
    """Return the smaller angle in degrees between the clock hands."""
    return abs(hour * 30 - minute * 6)
''',
        "fixed": '''def clock_angle(hour, minute):
    """Return the smaller angle in degrees between the clock hands."""
    if not 0 <= hour < 24 or not 0 <= minute < 60:
        raise ValueError("invalid time")
    hour_angle = (hour % 12) * 30 + minute * 0.5
    minute_angle = minute * 6
    difference = abs(hour_angle - minute_angle)
    return min(difference, 360 - difference)
''',
        "tests": '''import pytest

from buggy import clock_angle


def test_three_oclock():
    assert clock_angle(3, 0) == 90


def test_half_past_twelve():
    assert clock_angle(12, 30) == 165


def test_six_oclock():
    assert clock_angle(6, 0) == 180


def test_quarter_to_one():
    assert clock_angle(0, 45) == 112.5


def test_last_minute():
    assert clock_angle(23, 59) == 5.5


def test_bad_minute_rejected():
    with pytest.raises(ValueError):
        clock_angle(9, 60)
''',
    },
    "pascal_row": {
        "buggy": '''def pascal_row(row):
    """Return row number row of Pascal's triangle, counting from 0."""
    return [1] * (row + 1)
''',
        "fixed": '''def pascal_row(row):
    """Return row number row of Pascal's triangle, counting from 0."""
    if row < 0:
        raise ValueError("negative row")
    values = [1]
    for _ in range(row):
        next_row = [1]
        for index in range(len(values) - 1):
            next_row.append(values[index] + values[index + 1])
        next_row.append(1)
        values = next_row
    return values
''',
        "tests": '''import pytest

from buggy import pascal_row


def test_row_zero():
    assert pascal_row(0) == [1]


def test_row_four():
    assert pascal_row(4) == [1, 4, 6, 4, 1]


def test_row_six():
    assert pascal_row(6) == [1, 6, 15, 20, 15, 6, 1]


def test_negative_row_rejected():
    with pytest.raises(ValueError):
        pascal_row(-1)
''',
    },
    "gray_code": {
        "buggy": '''def gray_code(bits):
    """Return the reflected Gray code sequence for the given bit width."""
    return list(range(1 << bits))
''',
        "fixed": '''def gray_code(bits):
    """Return the reflected Gray code sequence for the given bit width."""
    if bits < 0:
        raise ValueError("negative width")
    if bits == 0:
        return [0]
    previous = gray_code(bits - 1)
    return previous + [value | (1 << (bits - 1))
                       for value in reversed(previous)]
''',
        "tests": '''import pytest

from buggy import gray_code


def test_zero_bits():
    assert gray_code(0) == [0]


def test_two_bits():
    assert gray_code(2) == [0, 1, 3, 2]


def test_three_bits():
    assert gray_code(3) == [0, 1, 3, 2, 6, 7, 5, 4]


def test_negative_width_rejected():
    with pytest.raises(ValueError):
        gray_code(-1)


def test_five_bit_length():
    assert len(gray_code(5)) == 32
''',
    },
    "collatz_steps": {
        "buggy": '''def collatz_steps(number):
    """Return how many Collatz steps are needed to reach 1."""
    return number // 2
''',
        "fixed": '''def collatz_steps(number):
    """Return how many Collatz steps are needed to reach 1."""
    if number < 1:
        raise ValueError("number must be positive")
    steps = 0
    while number != 1:
        if number % 2 == 0:
            number //= 2
        else:
            number = 3 * number + 1
        steps += 1
    return steps
''',
        "tests": '''import pytest

from buggy import collatz_steps


def test_one_takes_no_steps():
    assert collatz_steps(1) == 0


def test_six():
    assert collatz_steps(6) == 8


def test_twenty_seven():
    assert collatz_steps(27) == 111


def test_two():
    assert collatz_steps(2) == 1


def test_zero_rejected():
    with pytest.raises(ValueError):
        collatz_steps(0)
''',
    },
    "next_permutation": {
        "buggy": '''def next_permutation(values):
    """Advance values to the next permutation in place, returning success."""
    if len(values) < 2:
        return False
    values[-1], values[-2] = values[-2], values[-1]
    return True
''',
        "fixed": '''def next_permutation(values):
    """Advance values to the next permutation in place, returning success."""
    pivot = len(values) - 2
    while pivot >= 0 and values[pivot] >= values[pivot + 1]:
        pivot -= 1
    if pivot < 0:
        values.reverse()
        return False
    successor = len(values) - 1
    while values[successor] <= values[pivot]:
        successor -= 1
    values[pivot], values[successor] = values[successor], values[pivot]
    values[pivot + 1:] = reversed(values[pivot + 1:])
    return True
''',
        "tests": '''from buggy import next_permutation


def test_ascending():
    values = [1, 2, 3]
    assert next_permutation(values) is True
    assert values == [1, 3, 2]


def test_descending_wraps_around():
    values = [3, 2, 1]
    assert next_permutation(values) is False
    assert values == [1, 2, 3]


def test_duplicates():
    values = [1, 1, 3]
    assert next_permutation(values) is True
    assert values == [1, 3, 1]


def test_pivot_in_middle():
    values = [1, 3, 2]
    assert next_permutation(values) is True
    assert values == [2, 1, 3]


def test_repeated_tail():
    values = [2, 1, 2]
    assert next_permutation(values) is True
    assert values == [2, 2, 1]


def test_close_values():
    values = [1, 5, 1]
    assert next_permutation(values) is True
    assert values == [5, 1, 1]


def test_empty():
    values = []
    assert next_permutation(values) is False
    assert values == []


def test_single_value():
    values = [1]
    assert next_permutation(values) is False
    assert values == [1]
''',
    },
    "dutch_flag": {
        "buggy": '''def dutch_flag(values, pivot):
    """Partition values in place into < pivot, == pivot, > pivot."""
    left = 0
    for index in range(len(values)):
        if values[index] < pivot:
            values[left], values[index] = values[index], values[left]
            left += 1
    return left, len(values) - left
''',
        "fixed": '''def dutch_flag(values, pivot):
    """Partition values in place into < pivot, == pivot, > pivot."""
    low = 0
    index = 0
    high = len(values) - 1
    while index <= high:
        value = values[index]
        if value < pivot:
            values[low], values[index] = values[index], values[low]
            low += 1
            index += 1
        elif value > pivot:
            values[index], values[high] = values[high], values[index]
            high -= 1
        else:
            index += 1
    return low, index - low
''',
        "tests": '''from buggy import dutch_flag


def test_mixed_values():
    values = [2, 0, 2, 1, 1, 0]
    assert dutch_flag(values, 1) == (2, 2)
    assert values == [0, 0, 1, 1, 2, 2]


def test_three_distinct():
    values = [3, 1, 2]
    assert dutch_flag(values, 2) == (1, 1)
    assert values == [1, 2, 3]


def test_all_equal():
    values = [4, 4]
    assert dutch_flag(values, 4) == (0, 2)
    assert values == [4, 4]


def test_all_less():
    values = [1, 2]
    assert dutch_flag(values, 5) == (2, 0)
    assert values == [1, 2]


def test_empty():
    values = []
    assert dutch_flag(values, 3) == (0, 0)
    assert values == []


def test_reverse_sorted():
    values = [5, 4, 3]
    assert dutch_flag(values, 4) == (1, 1)
    assert values == [3, 4, 5]
''',
    },
    "stock_profit": {
        "buggy": '''def stock_profit(prices):
    """Return the best profit from one buy followed by one later sell."""
    return max(prices, default=0) - min(prices, default=0)
''',
        "fixed": '''def stock_profit(prices):
    """Return the best profit from one buy followed by one later sell."""
    if not prices:
        return 0
    lowest = prices[0]
    best = 0
    for price in prices[1:]:
        if price < lowest:
            lowest = price
        elif price - lowest > best:
            best = price - lowest
    return best
''',
        "tests": '''from buggy import stock_profit


def test_classic_dip():
    assert stock_profit([7, 1, 5, 3, 6, 4]) == 5


def test_falling_market():
    assert stock_profit([7, 6, 4, 3, 1]) == 0


def test_rising_market():
    assert stock_profit([1, 2, 3, 4, 5]) == 4


def test_sell_before_buy_is_ignored():
    assert stock_profit([2, 4, 1]) == 2


def test_monotone_fall():
    assert stock_profit([5, 4, 3, 2, 1]) == 0


def test_empty_prices():
    assert stock_profit([]) == 0
''',
    },
    "tic_tac_toe_winner": {
        "buggy": '''def tic_tac_toe_winner(board):
    """Return "X", "O", "DRAW" or None for a 3x3 tic-tac-toe board."""
    for row in board:
        if row[0] != "" and row.count(row[0]) == 3:
            return row[0]
    return None
''',
        "fixed": '''def tic_tac_toe_winner(board):
    """Return "X", "O", "DRAW" or None for a 3x3 tic-tac-toe board."""
    lines = []
    lines.extend(board)
    for column in range(3):
        lines.append([board[row][column] for row in range(3)])
    lines.append([board[index][index] for index in range(3)])
    lines.append([board[index][2 - index] for index in range(3)])
    for line in lines:
        if line[0] != "" and line.count(line[0]) == 3:
            return line[0]
    if all(cell != "" for row in board for cell in row):
        return "DRAW"
    return None
''',
        "tests": '''from buggy import tic_tac_toe_winner


def test_row_win():
    board = [["X", "X", "X"], ["", "O", ""], ["O", "", ""]]
    assert tic_tac_toe_winner(board) == "X"


def test_column_win():
    board = [["O", "X", ""], ["O", "X", ""], ["O", "", "X"]]
    assert tic_tac_toe_winner(board) == "O"


def test_diagonal_win():
    board = [["X", "O", ""], ["", "X", "O"], ["", "", "X"]]
    assert tic_tac_toe_winner(board) == "X"


def test_anti_diagonal_win():
    board = [["", "O", "X"], ["", "X", "O"], ["X", "", ""]]
    assert tic_tac_toe_winner(board) == "X"


def test_draw():
    board = [["X", "O", "X"], ["X", "O", "O"], ["O", "X", "X"]]
    assert tic_tac_toe_winner(board) == "DRAW"


def test_in_progress():
    board = [["X", "", ""], ["", "O", ""], ["", "", ""]]
    assert tic_tac_toe_winner(board) is None
''',
    },
}


def write_text(path: Path, text: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding="utf-8", newline="\n")


def sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def rel(path: Path) -> str:
    return path.resolve().relative_to(ROOT).as_posix()


def bundle_sha(paths: list[Path]) -> str:
    digest = hashlib.sha256()
    for path in sorted(paths, key=rel):
        digest.update(rel(path).encode("utf-8"))
        digest.update(b"\0")
        digest.update(path.read_bytes())
        digest.update(b"\0")
    return digest.hexdigest()


def added_lines(buggy: str, fixed: str) -> int:
    diff = difflib.unified_diff(buggy.splitlines(), fixed.splitlines(),
                                lineterm="")
    return sum(1 for line in diff
               if line.startswith("+") and not line.startswith("+++"))


def run_pytest(code: str, tests: str) -> dict:
    work = Path(tempfile.mkdtemp(prefix="v50_task_"))
    try:
        write_text(work / "buggy.py", code)
        write_text(work / "test_buggy.py", tests)
        proc = subprocess.run(
            [sys.executable, "-m", "pytest", "test_buggy.py", "-q",
             "-p", "no:cacheprovider"],
            cwd=work, capture_output=True, text=True, encoding="utf-8",
            errors="replace", timeout=90)
        tail = ((proc.stdout or "") + (proc.stderr or "")).strip().splitlines()
        return {"exit_code": proc.returncode,
                "tail": tail[-1] if tail else ""}
    finally:
        shutil.rmtree(work, ignore_errors=True)


def prior_names() -> set[str]:
    names: set[str] = set()
    for version in PRIOR_VERSIONS:
        root = ROOT / "data" / f"terminal_tool_{version}"
        if not root.is_dir():
            continue
        manifests = [root / "manifest.json"]
        attempts = root / "attempts"
        if attempts.is_dir():
            manifests.extend(attempts.glob("*/manifest.json"))
        for path in manifests:
            if not path.is_file():
                continue
            try:
                payload = json.loads(path.read_text(encoding="utf-8"))
            except Exception:
                continue
            tasks = payload.get("tasks")
            if isinstance(tasks, dict):
                for value in tasks.values():
                    if isinstance(value, list):
                        names.update(str(item) for item in value
                                     if isinstance(item, str))
            freshness = payload.get("freshness")
            if isinstance(freshness, dict):
                names.update(str(item) for item in
                             freshness.get("prior_task_names", []))
        tasks_root = root / "tasks"
        if tasks_root.is_dir():
            names.update(path.name for path in tasks_root.iterdir()
                         if path.is_dir())
        validation = root / "validation_tasks" / "validation.jsonl"
        if validation.is_file():
            names.update(row["task"] for row in
                         (json.loads(line) for line in
                          validation.read_text(encoding="utf-8").splitlines()
                          if line.strip()))
        holdout = root / "holdout"
        if holdout.is_dir():
            names.update(path.name for path in holdout.iterdir()
                         if path.is_dir())
    return names


def main() -> int:
    names = set(TASKS)
    if len(names) != len(TASKS):
        raise SystemExit("duplicate task name")
    clashes = sorted(names & prior_names())
    if clashes:
        raise SystemExit(f"task names already used: {clashes}")

    verification = {"all_ok": True, "split": "holdout", "code": []}
    per_task_hashes = {}
    for name, task in TASKS.items():
        task_dir = TASKS_ROOT / name
        for filename, key in (("buggy.py", "buggy"),
                              ("test_buggy.py", "tests"),
                              ("fixed.py", "fixed")):
            write_text(task_dir / filename, task[key])
        buggy = run_pytest(task["buggy"], task["tests"])
        fixed = run_pytest(task["fixed"], task["tests"])
        added = added_lines(task["buggy"], task["fixed"])
        ok = (buggy["exit_code"] != 0 and fixed["exit_code"] == 0
              and 5 <= added <= 25)
        verification["all_ok"] &= ok
        verification["code"].append({
            "task": name, "split": "holdout",
            "buggy": buggy, "fixed": fixed,
            "added_lines": added, "ok": ok,
        })
        per_task_hashes[name] = {
            "buggy.py": sha256(task_dir / "buggy.py"),
            "test_buggy.py": sha256(task_dir / "test_buggy.py"),
            "fixed.py": sha256(task_dir / "fixed.py"),
        }
        print(f"{name}: buggy={buggy['exit_code']} fixed={fixed['exit_code']} "
              f"added_lines={added} ok={ok}", flush=True)

    task_files = [path for path in TASKS_ROOT.rglob("*")
                  if path.is_file()
                  and "__pycache__" not in path.parts
                  and ".pytest_cache" not in path.parts
                  and path.suffix != ".pyc"]
    task_bundle = bundle_sha(task_files)
    verification["task_bundle_sha256"] = task_bundle
    write_text(V50 / "verification.json",
               json.dumps(verification, indent=2) + "\n")

    lines = [
        "# v50 final held-out code-repair bundle",
        "",
        "Status: tasks and local verification are frozen. No GPU, no",
        "Colab/Kaggle job, no training, no commit, and no Terminal-Bench data",
        "read or used. This is the final one-shot generalization holdout for",
        "the DAgger-trained 1.5B terminal policy; it must never be trained",
        "on.",
        "",
        "## Held-out tasks",
        "",
        f"- tasks: {len(TASKS)}",
        f"- task bundle SHA-256: `{task_bundle}`",
        f"- verification: `data/terminal_tool_v50/verification.json`, "
        f"all_ok={str(verification['all_ok']).lower()}",
        "- bundle hash rule: sha256 over `relpath + NUL + bytes + NUL` for",
        "  every task file, sorted by repo-relative path",
        "- each fix is a loop/conditional/recursion/accumulator rewrite in",
        "  the 5-25 added-line window; no literal or operator swaps",
        "- concept set disjoint from v45 (spiral, RPN, run-length, word wrap,",
        "  anagrams, CSV, grid paths, ledger, next greater, column sums,",
        "  simplify path, index words) and v46 (deep merge, bin packing, base",
        "  conversion, rain water, LIS, coin change, inversions, topo sort,",
        "  Hanoi, majority, pair sums, primes)",
        "",
        "| task | added lines | buggy pytest | fixed pytest |",
        "|---|---:|---|---|",
    ]
    for row in verification["code"]:
        lines.append(
            f"| `{row['task']}` | {row['added_lines']} | "
            f"`{row['buggy']['tail']}` (exit {row['buggy']['exit_code']}) | "
            f"`{row['fixed']['tail']}` (exit {row['fixed']['exit_code']}) |")
    lines += [
        "",
        "Every task ships `buggy.py`, `test_buggy.py` and `fixed.py`. Each",
        "buggy body is a short wrong algorithm; the fixed body needs real",
        "control flow, not a repaired constant.",
        "",
        "## File hashes (SHA-256)",
        "",
        "| task | buggy.py | test_buggy.py | fixed.py |",
        "|---|---|---|---|",
    ]
    for name, hashes in per_task_hashes.items():
        lines.append(f"| `{name}` | `{hashes['buggy.py']}` | "
                     f"`{hashes['test_buggy.py']}` | `{hashes['fixed.py']}` |")
    lines += [
        "",
        "## Use",
        "",
        "- run once against the frozen policy; do not train on it",
        "- record pass/fail per task before and after the repair attempt",
        "- keep the failed runs and exact tails",
        "",
    ]
    write_text(V50 / "PLAN.md", "\n".join(lines))

    print(json.dumps({
        "tasks": len(TASKS),
        "all_ok": verification["all_ok"],
        "task_bundle_sha256": task_bundle,
        "verification": rel(V50 / "verification.json"),
        "plan": rel(V50 / "PLAN.md"),
    }, indent=2))
    return 0 if verification["all_ok"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
