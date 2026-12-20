"""Reference fix: calculate must validate its evaluated result before returning.

Target: src/atomzero/agent_runtime.py:calculate (top-level function, --replace)
"""
from __future__ import annotations

import argparse
from pathlib import Path

OLD_FUNCTION = '''def calculate(expression: str) -> str:
    """Evaluate a small arithmetic expression without eval()."""
    expr = expression.strip().rstrip("=?").strip()
    if not expr or len(expr) > 80:
        raise ValueError("invalid expression")
    if not _MATH_CHARS.fullmatch(expr):
        raise ValueError("only numbers and + - * / % ** are allowed")
    value = _eval_math(ast.parse(expr, mode="eval"))
    if isinstance(value, float) and value.is_integer():
        value = int(value)
    return str(value)
'''

NEW_FUNCTION = '''def calculate(expression: str) -> str:
    """Evaluate a small arithmetic expression without eval()."""
    expr = expression.strip().rstrip("=?").strip()
    if not expr or len(expr) > 80:
        raise ValueError("invalid expression")
    if not _MATH_CHARS.fullmatch(expr):
        raise ValueError("only numbers and + - * / % ** are allowed")
    value = _eval_math(ast.parse(expr, mode="eval"))
    if not isinstance(value, (int, float)) or isinstance(value, bool):
        raise ValueError("result is not a real number")
    if abs(value) > 10**12:
        raise ValueError("result is too large")
    if isinstance(value, float) and value.is_integer():
        value = int(value)
    return str(value)
'''


def apply(repo: Path) -> None:
    path = repo / "src/atomzero/agent_runtime.py"
    text = path.read_text(encoding="utf-8")
    if OLD_FUNCTION not in text:
        raise SystemExit("anchor not found: calculate")
    if text.count(OLD_FUNCTION) != 1:
        raise SystemExit("anchor not unique: calculate")
    path.write_text(text.replace(OLD_FUNCTION, NEW_FUNCTION, 1),
                    encoding="utf-8")


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--repo", required=True)
    args = parser.parse_args()
    apply(Path(args.repo).resolve())
    print("agent_runtime calculate result-bound reference fix applied")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
