"""Reference fix for negative and None duplicate dict keys."""
from __future__ import annotations

import argparse
from pathlib import Path

OLD_FUNCTION = '''def duplicate_dict_keys(source: str) -> list[dict]:
    """Return duplicate constant keys inside dict literals."""
    tree = ast.parse(source)
    findings = []
    for node in ast.walk(tree):
        if not isinstance(node, ast.Dict):
            continue
        seen = set()
        for key in node.keys:
            value = _dict_key_value(key) if key is not None else None
            if value is None:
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
    print("defect_scan_negative_none_keys reference fix applied")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
