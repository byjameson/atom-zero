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


SESSION_KEYS = {"tasks", "open_tasks", "overdue_tasks", "due_soon_tasks",
                "events", "records", "clusters", "items"}
COLLECTION_KEYS = {"steps", "tasks", "outputs", "inputs", "env", "tags",
                   "triggers", "items", "records", "events", "clusters",
                   "args", "results", "runs", "tools"}
COPY_CALLS = {"deepcopy", "copy", "loads"}


def _has_copy(node: ast.AST) -> bool:
    for child in ast.walk(node):
        if isinstance(child, ast.Call):
            func = child.func
            name = func.id if isinstance(func, ast.Name) else (
                func.attr if isinstance(func, ast.Attribute) else "")
            if name in COPY_CALLS:
                return True
    return False


def _session_param(function: ast.FunctionDef) -> bool:
    args = [arg.arg for arg in function.args.args]
    return any(name in ("session_data", "session", "data")
               for name in args)


def _scan_function(path: str, class_name: str,
                   function: ast.FunctionDef) -> list[Candidate]:
    rows: dict[tuple[int, str], Candidate] = {}
    loop_vars = _loop_vars(function)
    alias_names: set[str] = set()
    assigned: set[str] = set()
    copied: set[str] = set()
    for node in ast.walk(function):
        if not isinstance(node, (ast.Assign, ast.AnnAssign)):
            continue
        targets = node.targets if isinstance(node, ast.Assign) else [
            node.target]
        names = {child.id for target in targets
                 for child in ast.walk(target)
                 if isinstance(child, ast.Name)
                 and not (isinstance(child.ctx, ast.Load))}
        value = node.value
        if value is None:
            continue
        if isinstance(value, ast.Name) and value.id in loop_vars:
            alias_names.update(names)
        if isinstance(value, (ast.DictComp, ast.ListComp)):
            if isinstance(value, ast.DictComp):
                lookup = False
                for other in ast.walk(function):
                    if not isinstance(other, ast.Compare):
                        continue
                    operands = [other.left, *other.comparators]
                    if not any(isinstance(child, ast.Name)
                               and child.id in names for child in operands):
                        continue
                    if any(isinstance(op, (ast.In, ast.NotIn))
                           for op in other.ops) and any(
                            isinstance(operand, (ast.Subscript,
                                                 ast.Attribute))
                            for operand in operands):
                        lookup = True
                        break
                shares = isinstance(
                    value.value, (ast.Name, ast.Attribute, ast.Subscript))
                if shares and not lookup:
                    pattern = "assignment-dict-comprehension"
                    reason = ("assignment builds fresh keys but shares "
                              "nested values")
                    rows[(node.lineno, pattern)] = Candidate(
                        path=path, line=node.lineno, class_name=class_name,
                        function=function.name, pattern=pattern,
                        reason=reason)
            if (isinstance(value, ast.ListComp)
                    and isinstance(value.elt, ast.Call)
                    and isinstance(value.elt.func, ast.Name)
                    and value.elt.func.id == "dict"):
                pattern = "assignment-list-copy"
                reason = "list of dict() copies still shares nested values"
                rows[(node.lineno, pattern)] = Candidate(
                    path=path, line=node.lineno, class_name=class_name,
                    function=function.name, pattern=pattern, reason=reason)
        if _has_copy(value):
            copied.update(names)
        else:
            assigned.update(names)
        if (class_name and function.name == "__init__"
                and isinstance(node, ast.Assign)
                and isinstance(value, ast.BoolOp)
                and isinstance(value.op, ast.Or)):
            target = node.targets[0]
            if (isinstance(target, ast.Attribute)
                    and isinstance(target.value, ast.Name)
                    and target.value.id == "self"):
                pattern = "constructor-alias"
                reason = ("constructor keeps the caller's list/param by "
                          "reference")
                rows[(node.lineno, pattern)] = Candidate(
                    path=path, line=node.lineno, class_name=class_name,
                    function=function.name, pattern=pattern, reason=reason)
    unproven = assigned - copied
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
            elif (isinstance(value.elt, ast.Call)
                  and isinstance(value.elt.func, ast.Name)
                  and value.elt.func.id == "dict"):
                pattern = "list-copy"
                reason = "returns a list of shallow dict() copies"
            elif isinstance(value.elt, ast.Dict):
                for key_node, item in zip(value.elt.keys, value.elt.values):
                    key = (key_node.value
                           if isinstance(key_node, ast.Constant) else None)
                    if (key in COLLECTION_KEYS
                            and isinstance(item, ast.Subscript)
                            and isinstance(item.value, ast.Name)
                            and item.value.id in targets):
                        pattern = "nested-reference"
                        reason = ("constructed entry shares a nested "
                                  "collection with the loop variable")
                        break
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
        elif isinstance(value, ast.Name) and (
                value.id in loop_vars or value.id in alias_names):
            pattern = "direct-entry-return"
            reason = "returns an entry taken from self.* by reference"
        elif (isinstance(value, ast.Dict) and _session_param(function)):
            for key_node, item in zip(value.keys, value.values):
                key = (key_node.value if isinstance(key_node, ast.Constant)
                       else None)
                if (key in SESSION_KEYS and isinstance(item, ast.Name)
                        and item.id in unproven):
                    pattern = "session-view-alias"
                    reason = ("view returns a local list built from session "
                              "data without copying")
                    break
        if pattern:
            rows[(node.lineno, pattern)] = Candidate(
                path=path, line=node.lineno, class_name=class_name,
                function=function.name, pattern=pattern, reason=reason)
    return sorted(rows.values(), key=lambda row: (row.line, row.pattern))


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
