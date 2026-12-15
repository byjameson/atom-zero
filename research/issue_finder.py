"""Deterministic candidate finder for real maintenance issues.

Scans a source tree for common aliasing / shallow-copy shapes that have
produced real issues in this repository (v22-v34). It is a *candidate* list,
not a verdict: every suggestion still needs a pre-registered gate with hidden
tests before any product change.

Usage:
    python research/issue_finder.py src/atomzero --limit 20
"""
from __future__ import annotations

import argparse
import ast
import json
from dataclasses import dataclass, asdict
from pathlib import Path


@dataclass(frozen=True)
class Candidate:
    path: str
    line: int
    class_name: str
    function: str
    pattern: str
    reason: str


def _self_attr(node: ast.AST) -> bool:
    return isinstance(node, ast.Attribute) and isinstance(
        node.value, ast.Name) and node.value.id == "self"


def _iterates_self(node: ast.AST) -> bool:
    return any(_self_attr(child) for child in ast.walk(node))


def _loop_vars(function: ast.AST) -> set[str]:
    names: set[str] = set()
    for node in ast.walk(function):
        if not isinstance(node, ast.For):
            continue
        if not _iterates_self(node.iter):
            continue
        for child in ast.walk(node.target):
            if isinstance(child, ast.Name):
                names.add(child.id)
    return names


def _scan_function(path: str, class_name: str,
                   function: ast.FunctionDef) -> list[Candidate]:
    found: list[Candidate] = []
    loop_vars = _loop_vars(function)
    for node in ast.walk(function):
        if not isinstance(node, ast.Return) or node.value is None:
            continue
        value = node.value
        pattern = ""
        reason = ""
        if isinstance(value, ast.ListComp):
            targets = {child.id for gen in value.generators
                       for child in ast.walk(gen.target)
                       if isinstance(child, ast.Name)}
            over_self = any(_iterates_self(gen.iter)
                            for gen in value.generators)
            if isinstance(value.elt, ast.DictComp) and over_self:
                pattern = "dict-comprehension"
                reason = ("builds fresh keys but shares nested values with "
                          "self.* entries")
            elif (isinstance(value.elt, ast.Name) and over_self
                  and value.elt.id in targets):
                pattern = "list-comprehension"
                reason = "returns the loop variable by reference"
        elif isinstance(value, ast.DictComp) and any(
                _iterates_self(gen.iter) for gen in value.generators):
            pattern = "dict-comprehension"
            reason = ("builds fresh keys but shares nested values with "
                      "self.* entries")
        elif isinstance(value, ast.Call) and isinstance(
                value.func, ast.Name) and value.func.id == "dict" \
                and len(value.args) == 1 and isinstance(
                    value.args[0], ast.Name):
            pattern = "shallow-dict-copy"
            reason = "dict() copy shares nested mutable values"
        elif isinstance(value, ast.Name) and value.id in loop_vars:
            pattern = "direct-entry-return"
            reason = "returns an entry taken from self.* by reference"
        if pattern:
            found.append(Candidate(
                path=path, line=node.lineno, class_name=class_name,
                function=function.name, pattern=pattern, reason=reason))
    return found


def scan_text(path: str, text: str) -> list[Candidate]:
    tree = ast.parse(text)
    found: list[Candidate] = []
    for node in ast.walk(tree):
        if not isinstance(node, ast.ClassDef):
            continue
        for child in node.body:
            if isinstance(child, (ast.FunctionDef, ast.AsyncFunctionDef)):
                found.extend(_scan_function(path, node.name, child))
    return found


def scan_tree(root: str | Path, limit: int = 20) -> list[Candidate]:
    folder = Path(root)
    candidates: list[Candidate] = []
    for path in sorted(folder.rglob("*.py")):
        try:
            text = path.read_text(encoding="utf-8-sig")
            parsed = scan_text(str(path), text)
        except (OSError, SyntaxError, UnicodeDecodeError):
            continue
        candidates.extend(parsed)
    candidates.sort(key=lambda item: (item.path, item.line))
    return candidates[:limit]


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("root", nargs="?", default="src/atomzero")
    parser.add_argument("--limit", type=int, default=20)
    parser.add_argument("--json", action="store_true")
    args = parser.parse_args(argv)
    rows = [asdict(item) for item in scan_tree(args.root, args.limit)]
    if args.json:
        print(json.dumps(rows, indent=2, ensure_ascii=False))
        return 0
    if not rows:
        print("no candidates")
        return 0
    for row in rows:
        print(f"{row['path']}:{row['line']} "
              f"{row['class_name']}.{row['function']} "
              f"[{row['pattern']}] {row['reason']}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
