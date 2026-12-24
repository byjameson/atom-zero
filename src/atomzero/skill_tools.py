"""Deterministic tools for the v25 exact-skill branch.

The v25 pre-registration routes a frozen set of arithmetic/date prompt families
to these functions instead of model weights. The contract is deliberately
small and auditable:

- integer expressions use ``+ - * // %`` and parentheses only;
- dates use ``datetime.date`` and stay in 1900-2100;
- an unrecognised, malformed, out-of-range or ambiguous prompt returns ``None``;
- no names, calls, attributes, model, network or filesystem access.
"""
from __future__ import annotations

import ast
import re
from datetime import date, timedelta

MAX_ABS = 10**12
MIN_DATE = date(1900, 1, 1)
MAX_DATE = date(2100, 12, 31)


class SkillToolError(ValueError):
    """Raised when a tool input is malformed or outside the contract."""


_BIN_OPS = {
    ast.Add: lambda a, b: a + b,
    ast.Sub: lambda a, b: a - b,
    ast.Mult: lambda a, b: a * b,
    ast.FloorDiv: lambda a, b: a // b,
    ast.Mod: lambda a, b: a % b,
}
_UNARY_OPS = {ast.UAdd: lambda a: +a, ast.USub: lambda a: -a}


def _eval_int(node):
    if isinstance(node, ast.Expression):
        return _eval_int(node.body)
    if isinstance(node, ast.Constant):
        if isinstance(node.value, bool) or not isinstance(node.value, int):
            raise SkillToolError("only integer constants are allowed")
        return int(node.value)
    if isinstance(node, ast.UnaryOp) and type(node.op) in _UNARY_OPS:
        return _UNARY_OPS[type(node.op)](_eval_int(node.operand))
    if isinstance(node, ast.BinOp) and type(node.op) in _BIN_OPS:
        left = _eval_int(node.left)
        right = _eval_int(node.right)
        try:
            return _BIN_OPS[type(node.op)](left, right)
        except ZeroDivisionError as exc:
            raise SkillToolError("division by zero") from exc
    raise SkillToolError("unsupported expression")


def safe_eval_int(expression: str) -> int:
    """Evaluate an integer-only expression; reject everything else."""
    if not isinstance(expression, str) or not expression.strip():
        raise SkillToolError("empty expression")
    if len(expression) > 200:
        raise SkillToolError("expression too long")
    try:
        tree = ast.parse(expression.strip(), mode="eval")
    except SyntaxError as exc:
        raise SkillToolError(f"invalid expression: {exc}") from exc
    value = _eval_int(tree)
    if abs(value) > MAX_ABS:
        raise SkillToolError("result out of range")
    return value


def date_offset(base_iso: str, *, days: int = 0, weeks: int = 0) -> str:
    """Return the ISO date ``base_iso`` shifted by days/weeks."""
    for value in (days, weeks):
        if isinstance(value, bool) or not isinstance(value, int):
            raise SkillToolError("days/weeks must be integers")
    try:
        base = date.fromisoformat(str(base_iso))
    except ValueError as exc:
        raise SkillToolError(f"invalid ISO date: {base_iso}") from exc
    try:
        result = base + timedelta(days=max(-100000, min(100000, days + 7 * weeks)))
    except OverflowError as exc:
        raise SkillToolError("date out of range") from exc
    if not (MIN_DATE <= result <= MAX_DATE):
        raise SkillToolError("date out of range")
    return result.isoformat()


_ARITH_MARKER = re.compile(
    r"\s*End with 'Answer: <integer>'\.?\s*$", re.IGNORECASE)
_DATE_MARKER = re.compile(
    r"\s*End with 'Answer: YYYY-MM-DD'\.?\s*$", re.IGNORECASE)

_ARITH = (
    ("t1", re.compile(
        r"A bakery packs (\d+) boxes of (\d+) rolls and sells (\d+)\. "
        r"How many rolls remain\?", re.IGNORECASE)),
    ("t2", re.compile(
        r"A workshop has (\d+) shelves with (\d+) cans each and receives "
        r"(\d+) more\. What is the total\?", re.IGNORECASE)),
    ("t3", re.compile(
        r"A printer makes (\d+) pages per minute for (\d+) minutes; "
        r"(\d+) pages jam\. How many pages print\?", re.IGNORECASE)),
    ("t4", re.compile(
        r"A farm collects (\d+) eggs and discards (\d+)\. How many eggs "
        r"remain\?", re.IGNORECASE)),
    ("t5", re.compile(
        r"A store has (\d+) crates and buys (\d+) more\. What is the "
        r"total\?", re.IGNORECASE)),
    ("t6", re.compile(
        r"A tank holds (\d+) litres; (\d+) cans of (\d+) litres are poured "
        r"in\. How many litres now\?", re.IGNORECASE)),
    ("t7", re.compile(
        r"A team fills (\d+) bags with (\d+) tools apiece, then takes out "
        r"(\d+)\. What is the remaining tool count\?", re.IGNORECASE)),
    ("t8", re.compile(
        r"A library has (\d+) boxes of (\d+) books and donates (\d+)\. "
        r"How many books remain\?", re.IGNORECASE)),
)

_DATE = (
    ("d1", re.compile(
        r"Starting from (\d{4}-\d{2}-\d{2}), advance (\d+) days\. "
        r"What date do you reach\?", re.IGNORECASE)),
    ("d2", re.compile(
        r"Starting from (\d{4}-\d{2}-\d{2}), go back (\d+) days\. "
        r"What date do you reach\?", re.IGNORECASE)),
    ("d3", re.compile(
        r"(\d{4}-\d{2}-\d{2}) plus (\d+) weeks lands on which date\?",
        re.IGNORECASE)),
    ("d4", re.compile(
        r"(\d{4}-\d{2}-\d{2}) minus (\d+) weeks lands on which date\?",
        re.IGNORECASE)),
    ("d5", re.compile(
        r"If the current date is (\d{4}-\d{2}-\d{2}), what date is (\d+) "
        r"days from now\?", re.IGNORECASE)),
    ("d6", re.compile(
        r"If the current date is (\d{4}-\d{2}-\d{2}), what date was (\d+) "
        r"weeks ago\?", re.IGNORECASE)),
)


def _clean(prompt: str) -> str:
    return " ".join(str(prompt or "").split())


def _arith_value(template: str, nums: list[int]) -> int:
    if template == "t4":
        return nums[0] - nums[1]
    if template == "t5":
        return nums[0] + nums[1]
    a, b, c = nums
    if template == "t1" or template == "t3":
        return a * b - c
    if template == "t2":
        return a * b + c
    if template == "t4":
        return a - c
    if template == "t5":
        return a + c
    if template == "t6":
        return a + b * c
    if template == "t7" or template == "t8":
        return a * b - c
    raise SkillToolError(f"unknown arithmetic template: {template}")


def parse_exact_skill(prompt: str) -> dict | None:
    """Parse one frozen v25 prompt family and return its final answer.

    Returns ``{"skill", "template", "final", "answer"}`` or ``None``. The
    answer is ``Answer: <final>``; the caller may use it directly.
    """
    text = _clean(prompt)
    if not text:
        return None

    if _ARITH_MARKER.search(text):
        core = _ARITH_MARKER.sub("", text).strip()
        for template, pattern in _ARITH:
            match = pattern.fullmatch(core)
            if not match:
                continue
            try:
                nums = [int(value) for value in match.groups()]
                value = _arith_value(template, nums)
            except (SkillToolError, ValueError, OverflowError):
                return None
            if value <= 0 or abs(value) > MAX_ABS:
                return None
            final = str(value)
            return {"skill": "arith", "template": template,
                    "final": final, "answer": f"Answer: {final}"}
        return None

    if _DATE_MARKER.search(text):
        core = _DATE_MARKER.sub("", text).strip()
        for template, pattern in _DATE:
            match = pattern.fullmatch(core)
            if not match:
                continue
            try:
                if template in ("d1", "d2", "d5"):
                    base, count = match.group(1), int(match.group(2))
                    days = count if template != "d2" else -count
                    final = date_offset(base, days=days)
                else:
                    base, count = match.group(1), int(match.group(2))
                    weeks = count if template == "d3" else -count
                    final = date_offset(base, weeks=weeks)
            except (SkillToolError, ValueError):
                return None
            return {"skill": "date", "template": template,
                    "final": final, "answer": f"Answer: {final}"}
        return None

    return None
