"""Deterministic candidate finder for error-path atomicity defects.

Scans a source tree for methods that call ``self._save()`` without wrapping the
call in a ``try`` whose ``except`` handler reloads state from disk via
``self._reload()``. If the save raises after an in-memory mutation, the object
keeps the mutation even though the file on disk still has the old data.

This is a *candidate* generator, not a verdict: every candidate still needs
human review, a pre-registered gate and hidden tests before any product change.

Usage:
    python research/atomicity_finder.py src/atomzero --limit 20
"""
from __future__ import annotations

import argparse
import ast
import json
from dataclasses import dataclass, asdict
from pathlib import Path


PATTERN = "save-without-rollback"
REASON = "mutates state then calls self._save() without reload-on-error"

_TRY_NODES = ((ast.Try, ast.TryStar) if hasattr(ast, "TryStar")
              else (ast.Try,))


@dataclass(frozen=True)
class Candidate:
    path: str
    line: int
    class_name: str
    function: str
    pattern: str
    reason: str


def _is_self_save_call(node: ast.Call) -> bool:
    func = node.func
    return (isinstance(func, ast.Attribute)
            and func.attr == "_save"
            and isinstance(func.value, ast.Name)
            and func.value.id == "self")


def _calls_reload(node: ast.AST) -> bool:
    for child in ast.walk(node):
        if not isinstance(child, ast.Call):
            continue
        func = child.func
        if (isinstance(func, ast.Attribute)
                and func.attr == "_reload"
                and isinstance(func.value, ast.Name)):
            return True
    return False


def _handler_reloads(handler: ast.ExceptHandler) -> bool:
    return any(_calls_reload(stmt) for stmt in handler.body)


def _scan_function(path: str, class_name: str,
                   function: ast.FunctionDef | ast.AsyncFunctionDef
                   ) -> list[Candidate]:
    if function.name == "_save":
        return []
    found: list[Candidate] = []

    def walk(node: ast.AST, guarded: bool) -> None:
        if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef,
                             ast.ClassDef)):
            return
        if isinstance(node, _TRY_NODES):
            body_guarded = guarded or (
                bool(node.handlers)
                and all(_handler_reloads(handler) for handler in node.handlers))
            for stmt in node.body:
                walk(stmt, body_guarded)
            for handler in node.handlers:
                for stmt in handler.body:
                    walk(stmt, guarded)
            for stmt in node.orelse:
                walk(stmt, guarded)
            for stmt in node.finalbody:
                walk(stmt, guarded)
            return
        if isinstance(node, ast.Call) and _is_self_save_call(node):
            if not guarded:
                found.append(Candidate(
                    path=path, line=node.lineno, class_name=class_name,
                    function=function.name, pattern=PATTERN, reason=REASON))
        for child in ast.iter_child_nodes(node):
            walk(child, guarded)

    for stmt in function.body:
        walk(stmt, False)
    return sorted(found, key=lambda item: (item.line, item.function))


def scan_text(path: str, text: str) -> list[Candidate]:
    tree = ast.parse(text)
    found: list[Candidate] = []
    for node in tree.body:
        if isinstance(node, ast.ClassDef):
            for child in node.body:
                if isinstance(child, (ast.FunctionDef, ast.AsyncFunctionDef)):
                    found.extend(_scan_function(path, node.name, child))
        elif isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
            found.extend(_scan_function(path, "", node))
    found.sort(key=lambda item: (item.line, item.function))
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
