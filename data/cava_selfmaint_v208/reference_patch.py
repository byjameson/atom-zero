"""Reference fix for defect_scan.duplicate_dict_keys unary-plus/tuple keys.

Target: src/atomzero/defect_scan.py:duplicate_dict_keys (top-level function),
whole function lines 43:85 at HEAD 9d1c8dbb (--replace or --replace-region).

``duplicate_dict_keys`` only recognizes a bare ``ast.Constant`` or a unary
minus on an int/float constant.  Python dict literals also treat unary-plus
numeric keys (``{+1: 'a', 1: 'b'}``) and constant tuple keys (``{(1, 2): 'a',
(1, 2): 'b'}``, including nested/negative tuple elements) as equal literal
keys, so duplicate literals using those forms are silently missed.  Normalize
literal keys with ``ast.literal_eval`` (requiring them to be hashable) while
still ignoring computed/non-constant and unhashable keys.
"""
from __future__ import annotations

import argparse
from pathlib import Path

OLD_FUNCTION = '''def duplicate_dict_keys(source: str) -> list[dict]:
    """Return duplicate constant keys inside dict literals."""
    tree = ast.parse(source)
    findings = []
    missing = object()

    def key_value(node):
        if isinstance(node, ast.UnaryOp) and isinstance(node.op, ast.USub):
            operand = node.operand
            if (isinstance(operand, ast.Constant)
                    and isinstance(operand.value, (int, float))
                    and not isinstance(operand.value, bool)):
                value = -operand.value
            else:
                return missing
        elif isinstance(node, ast.Constant):
            value = node.value
        else:
            return missing
        try:
            hash(value)
        except TypeError:
            return missing
        return value

    for node in ast.walk(tree):
        if not isinstance(node, ast.Dict):
            continue
        seen = set()
        for key in node.keys:
            if key is None:
                continue
            value = key_value(key)
            if value is missing:
                continue
            if value in seen:
                findings.append({
                    "kind": "duplicate_dict_key",
                    "line": node.lineno,
                    "key": value,
                })
            seen.add(value)
    return findings
'''

NEW_FUNCTION = '''def duplicate_dict_keys(source: str) -> list[dict]:
    """Return duplicate constant keys inside dict literals."""
    tree = ast.parse(source)
    findings = []
    missing = object()

    def key_value(node):
        try:
            value = ast.literal_eval(node)
        except (ValueError, TypeError, SyntaxError, MemoryError,
                RecursionError):
            return missing
        try:
            hash(value)
        except TypeError:
            return missing
        return value

    for node in ast.walk(tree):
        if not isinstance(node, ast.Dict):
            continue
        seen = set()
        for key in node.keys:
            if key is None:
                continue
            value = key_value(key)
            if value is missing:
                continue
            if value in seen:
                findings.append({
                    "kind": "duplicate_dict_key",
                    "line": node.lineno,
                    "key": value,
                })
            seen.add(value)
    return findings
'''


def apply(repo: Path) -> None:
    path = repo / "src/atomzero/defect_scan.py"
    text = path.read_text(encoding="utf-8")
    if OLD_FUNCTION not in text:
        raise SystemExit("anchor not found: duplicate_dict_keys")
    if text.count(OLD_FUNCTION) != 1:
        raise SystemExit("anchor not unique: duplicate_dict_keys")
    path.write_text(text.replace(OLD_FUNCTION, NEW_FUNCTION, 1),
                    encoding="utf-8")


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--repo", required=True)
    args = parser.parse_args()
    apply(Path(args.repo).resolve())
    print("defect_scan duplicate_dict_keys literal key fix applied")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
