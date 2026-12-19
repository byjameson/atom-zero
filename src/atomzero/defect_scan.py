"""Deterministic static scans that propose defect candidates.

The scans only *locate* suspicious code. Each finding is a candidate for the
self-maintenance gate loop: a human or the loop must still write a failing
test and a reference fix. The scanner never edits files, never runs the model
and never claims a capability.

Two checks are implemented, both derived from real gate findings:

- ``duplicate_dict_keys``: a dict literal that assigns the same constant key
  twice, so the later value silently overwrites the earlier one
  (``version_diff.audit_document_diff``, v125).
- ``regex_group_overreads``: a ``for pattern in (...)`` loop whose body reads
  ``match.group(N)`` while one of the tuple entries has fewer than ``N``
  groups, so that entry raises ``IndexError`` when it matches
  (``instruction_verifier._arithmetic``, v124).

Usage::

    from atomzero.defect_scan import scan_paths
    report = scan_paths("src/atomzero")
    report["findings"]
"""
from __future__ import annotations

import ast
import json
import re
import sys
from pathlib import Path


def _dict_key_value(node: ast.AST):
    if not isinstance(node, ast.Constant):
        return None
    try:
        hash(node.value)
    except TypeError:
        return None
    return node.value


def duplicate_dict_keys(source: str) -> list[dict]:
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


def _group_reads(body: list[ast.stmt]) -> int:
    highest = 0
    for stmt in body:
        for node in ast.walk(stmt):
            if not isinstance(node, ast.Call):
                continue
            func = node.func
            if not isinstance(func, ast.Attribute) or func.attr != "group":
                continue
            args = node.args
            if len(args) != 1 or not isinstance(args[0], ast.Constant):
                continue
            index = args[0].value
            if isinstance(index, int) and index > highest:
                highest = index
    return highest


def _pattern_strings(node: ast.AST) -> list[ast.Constant]:
    if isinstance(node, (ast.Tuple, ast.List)):
        return [item for item in node.elts
                if isinstance(item, ast.Constant)
                and isinstance(item.value, str)]
    return []


def regex_group_overreads(source: str) -> list[dict]:
    """Return patterns that the loop reads more groups from than they have."""
    tree = ast.parse(source)
    findings = []
    for node in ast.walk(tree):
        if not isinstance(node, (ast.For, ast.AsyncFor)):
            continue
        patterns = _pattern_strings(node.iter)
        if not patterns:
            continue
        highest = _group_reads(node.body)
        if highest < 1:
            continue
        for item in patterns:
            try:
                groups = re.compile(item.value).groups
            except re.error:
                findings.append({
                    "kind": "regex_compile_error",
                    "line": item.lineno,
                    "pattern": item.value,
                })
                continue
            if groups < highest:
                findings.append({
                    "kind": "regex_group_overread",
                    "line": item.lineno,
                    "pattern": item.value,
                    "groups": groups,
                    "reads": highest,
                })
    return findings


CHECKS = (
    ("duplicate_dict_keys", duplicate_dict_keys),
    ("regex_group_overreads", regex_group_overreads),
)


def scan_source(source: str, path: str = "<memory>") -> list[dict]:
    """Run every check over one source string and tag each finding."""
    findings = []
    for name, check in CHECKS:
        for finding in check(source):
            findings.append({"path": path, "check": name, **finding})
    findings.sort(key=lambda item: (item["line"], item["kind"]))
    return findings


def scan_paths(root: str | Path) -> dict:
    """Scan every ``*.py`` file under ``root`` and collect the findings."""
    root = Path(root)
    files = [root] if root.is_file() else sorted(root.rglob("*.py"))
    findings = []
    skipped = []
    for path in files:
        try:
            text = path.read_text(encoding="utf-8", errors="replace")
            findings.extend(scan_source(text, str(path)))
        except SyntaxError as exc:
            skipped.append({"path": str(path), "error": str(exc)})
        except OSError as exc:
            skipped.append({"path": str(path), "error": str(exc)})
    return {
        "root": str(root),
        "scanned": len(files),
        "findings": findings,
        "skipped": skipped,
    }


def main(argv: list[str] | None = None) -> int:
    argv = list(sys.argv[1:] if argv is None else argv)
    root = argv[0] if argv else "src/atomzero"
    report = scan_paths(root)
    print(json.dumps(report, indent=2, ensure_ascii=True))
    return 1 if report["findings"] else 0


if __name__ == "__main__":
    raise SystemExit(main())
