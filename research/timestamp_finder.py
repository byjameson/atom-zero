"""Deterministic candidate finder for timestamp/timezone handling defects.

Scans Python source with the AST for recurring shapes that produced real
date/time bugs in this repository (v13, v17, v20, v21, v22 and later open
issues):

- ``naive-now-without-tz``: a function defaults ``now = now or datetime.now``
  but never normalizes a naive caller-supplied ``now`` with ``tzinfo`` /
  ``astimezone``.
- ``lexical-timestamp-sort``: ``sorted`` compares raw timestamp strings
  directly instead of parsing them.
- ``raw-datetime-stamp``: a ``stamp = now or time.strftime(...)`` assignment
  can leak a ``datetime`` object into a JSON/string field.
- ``ignored-now-anchor``: a function accepts a ``now`` argument but calls
  ``datetime.now()`` / ``time.time()`` outside an exception fallback.
- ``strip-tzinfo-without-conversion``: ``.replace(tzinfo=None)`` drops an
  offset instead of converting with ``.astimezone()`` first.
- ``naive-aware-compare``: a function parses with ``fromisoformat`` and
  compares against ``datetime.fromtimestamp`` without timezone normalization.
- ``strict-iso-strptime``: ``datetime.strptime`` requires
  ``"%Y-%m-%dT%H:%M:%S"``, rejecting valid trailing ``Z`` / offsets.

This is a candidate generator, not a verdict: every suggestion needs human
review, a pre-registered gate and hidden tests before a product change.

Usage:
    python research/timestamp_finder.py src/atomzero --limit 30
"""
from __future__ import annotations

import argparse
import ast
import json
from dataclasses import dataclass, asdict
from pathlib import Path

PATTERNS = (
    "naive-now-without-tz",
    "lexical-timestamp-sort",
    "raw-datetime-stamp",
    "ignored-now-anchor",
    "strip-tzinfo-without-conversion",
    "naive-aware-compare",
    "strict-iso-strptime",
)
TIMESTAMP_KEYS = {
    "at", "created", "completed", "started_at", "finished_at", "updated",
    "updated_at", "timestamp", "ts", "date", "due", "valid_from",
}


@dataclass(frozen=True)
class Candidate:
    path: str
    line: int
    class_name: str
    function: str
    pattern: str
    reason: str


def _arg_names(function: ast.FunctionDef | ast.AsyncFunctionDef) -> set[str]:
    args = function.args
    return {item.arg for item in [*args.posonlyargs, *args.args,
                                  *args.kwonlyargs]}


def _call_name(node: ast.Call) -> str:
    func = node.func
    if isinstance(func, ast.Name):
        return func.id
    if isinstance(func, ast.Attribute):
        prefix = ""
        if isinstance(func.value, ast.Name):
            prefix = func.value.id + "."
        return prefix + func.attr
    return ""


def _is_now_call(node: ast.AST) -> bool:
    return (isinstance(node, ast.Call)
            and _call_name(node) in ("datetime.now", "time.time"))


def _is_time_strftime(node: ast.AST) -> bool:
    return (isinstance(node, ast.Call)
            and _call_name(node) == "time.strftime")


def _is_datetime_fromisoformat(node: ast.AST) -> bool:
    return (isinstance(node, ast.Call)
            and _call_name(node) == "datetime.fromisoformat")


def _is_datetime_fromtimestamp(node: ast.AST) -> bool:
    return (isinstance(node, ast.Call)
            and _call_name(node) == "datetime.fromtimestamp")


def _is_astimezone_call(node: ast.AST) -> bool:
    return (isinstance(node, ast.Call)
            and isinstance(node.func, ast.Attribute)
            and node.func.attr == "astimezone")


def _has_tzinfo_or_astimezone(node: ast.AST) -> bool:
    for child in ast.walk(node):
        if isinstance(child, ast.Attribute) and child.attr == "tzinfo":
            return True
        if isinstance(child, ast.Call):
            if _is_astimezone_call(child):
                return True
        if isinstance(child, ast.Name) and child.id in (
                "tzinfo", "astimezone"):
            return True
    return False


def _target_names(node: ast.Assign) -> list[str]:
    names = []
    for target in node.targets:
        for child in ast.walk(target):
            if isinstance(child, ast.Name) and isinstance(
                    child.ctx, (ast.Store, ast.Param)):
                names.append(child.id)
    return names


def _naive_now_without_tz(path, class_name, function, text) -> list[Candidate]:
    if "now" not in _arg_names(function):
        return []
    if _has_tzinfo_or_astimezone(function):
        return []
    for node in ast.walk(function):
        if not isinstance(node, ast.Assign) or "now" not in _target_names(node):
            continue
        value = node.value
        if (isinstance(value, ast.BoolOp) and isinstance(value.op, ast.Or)
                and any(isinstance(item, ast.Name) and item.id == "now"
                        for item in value.values)
                and any(isinstance(item, ast.Call)
                        and _call_name(item) == "datetime.now"
                        for item in ast.walk(value))):
            return [Candidate(
                path=path, line=node.lineno, class_name=class_name,
                function=function.name, pattern="naive-now-without-tz",
                reason="optional now parameter has no naive tzinfo "
                       "normalization")]
    return []


def _bare_timestamp_subscripts(expr: ast.AST) -> list[ast.Subscript]:
    found = []
    if isinstance(expr, ast.Subscript):
        slc = expr.slice
        if isinstance(slc, ast.Constant) and isinstance(slc.value, str) \
                and slc.value in TIMESTAMP_KEYS:
            found.append(expr)
        return found
    if isinstance(expr, (ast.Tuple, ast.List, ast.Set)):
        for item in expr.elts:
            found.extend(_bare_timestamp_subscripts(item))
        return found
    return found


def _lexical_timestamp_sort(path, class_name, function) -> list[Candidate]:
    found = []
    for node in ast.walk(function):
        if not isinstance(node, ast.Call):
            continue
        attr = ""
        if isinstance(node.func, ast.Name):
            attr = node.func.id
        elif isinstance(node.func, ast.Attribute):
            attr = node.func.attr
        if attr != "sorted":
            continue
        for keyword in node.keywords:
            if keyword.arg != "key":
                continue
            body = None
            if isinstance(keyword.value, ast.Lambda):
                body = keyword.value.body
            if body is None:
                continue
            if _bare_timestamp_subscripts(body):
                found.append(Candidate(
                    path=path, line=node.lineno, class_name=class_name,
                    function=function.name, pattern="lexical-timestamp-sort",
                    reason="sorted key compares raw timestamp strings "
                           "instead of parsed instants"))
    return found


def _raw_datetime_stamp(path, class_name, function) -> list[Candidate]:
    found = []
    for node in ast.walk(function):
        if not isinstance(node, ast.Assign):
            continue
        if "stamp" not in _target_names(node):
            continue
        value = node.value
        if (isinstance(value, ast.BoolOp) and isinstance(value.op, ast.Or)
                and len(value.values) >= 2
                and isinstance(value.values[0], ast.Name)
                and value.values[0].id == "now"
                and any(_is_time_strftime(item) for item in value.values)):
            found.append(Candidate(
                path=path, line=node.lineno, class_name=class_name,
                function=function.name, pattern="raw-datetime-stamp",
                reason="stamp assignment can leak a datetime object "
                       "instead of formatting it as a string"))
    return found


def _contains_now_ref(node: ast.AST) -> bool:
    return any(isinstance(child, ast.Name) and child.id == "now"
               for child in ast.walk(node))


def _ignored_now_anchor(path, class_name, function) -> list[Candidate]:
    if "now" not in _arg_names(function):
        return []
    found = []

    def walk(node: ast.AST, in_handler: bool, in_binop: bool = False) -> None:
        if isinstance(node, ast.ExceptHandler):
            for stmt in node.body:
                walk(stmt, True, in_binop)
            return
        if isinstance(node, ast.If) and _contains_now_ref(node.test):
            return
        if isinstance(node, ast.IfExp) and _contains_now_ref(node.test):
            return
        if (isinstance(node, ast.BoolOp)
                and any(isinstance(item, ast.Name) and item.id == "now"
                        for item in node.values)):
            return
        if isinstance(node, ast.Call) and _is_now_call(node) \
                and in_binop and not in_handler:
            found.append(Candidate(
                path=path, line=node.lineno, class_name=class_name,
                function=function.name, pattern="ignored-now-anchor",
                reason="function has a now argument but computes a "
                       "wall-clock time offset outside a now fallback"))
        for child in ast.iter_child_nodes(node):
            walk(child, in_handler,
                 in_binop or isinstance(node, ast.BinOp))

    for stmt in function.body:
        walk(stmt, False)
    return found


def _strip_tzinfo(path, class_name, function, text) -> list[Candidate]:
    found = []
    for node in ast.walk(function):
        if not isinstance(node, ast.Call):
            continue
        func = node.func
        if not (isinstance(func, ast.Attribute) and func.attr == "replace"):
            continue
        clears_tz = False
        for keyword in node.keywords:
            if (keyword.arg == "tzinfo"
                    and isinstance(keyword.value, ast.Constant)
                    and keyword.value.value is None):
                clears_tz = True
        if not clears_tz:
            continue
        receiver = func.value
        segment = ast.get_source_segment(text, receiver) or ""
        if "astimezone" not in segment:
            found.append(Candidate(
                path=path, line=node.lineno, class_name=class_name,
                function=function.name,
                pattern="strip-tzinfo-without-conversion",
                reason="drops tzinfo without astimezone conversion"))
    return found


def _naive_aware_compare(path, class_name, function) -> list[Candidate]:
    iso_names: set[str] = set()
    iso_lines: list[int] = []
    for node in ast.walk(function):
        if isinstance(node, ast.Assign) and _is_datetime_fromisoformat(
                node.value):
            for target in node.targets:
                if isinstance(target, ast.Name):
                    iso_names.add(target.id)
            iso_lines.append(node.lineno)
    if not iso_names:
        return []
    compared = False
    for node in ast.walk(function):
        if not isinstance(node, (ast.Compare, ast.BinOp)):
            continue
        operands = ([node.left, *node.comparators]
                    if isinstance(node, ast.Compare)
                    else [node.left, node.right])
        has_iso_name = any(isinstance(op, ast.Name) and op.id in iso_names
                           for op in operands)
        has_fromtimestamp = any(
            isinstance(child, ast.Call) and _is_datetime_fromtimestamp(child)
            for op in operands for child in ast.walk(op))
        if has_iso_name and has_fromtimestamp:
            compared = True
    if not compared:
        return []
    if any(_is_astimezone_call(call) for call in ast.walk(function)
           if isinstance(call, ast.Call)):
        return []
    return [Candidate(
        path=path, line=iso_lines[0], class_name=class_name,
        function=function.name, pattern="naive-aware-compare",
        reason="compares parsed ISO timestamps against naive local "
               "datetime.fromtimestamp without normalization")]


def _strict_iso_strptime(path, class_name, function) -> list[Candidate]:
    found = []
    strict = {"%Y-%m-%dT%H:%M:%S", "%Y-%m-%d %H:%M:%S"}
    for node in ast.walk(function):
        if not isinstance(node, ast.Call):
            continue
        if _call_name(node) != "datetime.strptime" or len(node.args) < 2:
            continue
        fmt = node.args[1]
        if isinstance(fmt, ast.Constant) and fmt.value in strict:
            found.append(Candidate(
                path=path, line=node.lineno, class_name=class_name,
                function=function.name, pattern="strict-iso-strptime",
                reason="strptime format rejects valid trailing Z, offset "
                       "and fractional ISO timestamps"))
    return found


def _scan_function(path: str, class_name: str,
                   function: ast.FunctionDef | ast.AsyncFunctionDef,
                   text: str) -> list[Candidate]:
    rows: list[Candidate] = []
    rows.extend(_naive_now_without_tz(path, class_name, function, text))
    rows.extend(_lexical_timestamp_sort(path, class_name, function))
    rows.extend(_raw_datetime_stamp(path, class_name, function))
    rows.extend(_ignored_now_anchor(path, class_name, function))
    rows.extend(_strip_tzinfo(path, class_name, function, text))
    rows.extend(_naive_aware_compare(path, class_name, function))
    rows.extend(_strict_iso_strptime(path, class_name, function))
    return rows


def scan_text(path: str, text: str) -> list[Candidate]:
    tree = ast.parse(text)
    found: list[Candidate] = []
    for node in tree.body:
        if isinstance(node, ast.ClassDef):
            for child in node.body:
                if isinstance(child, (ast.FunctionDef, ast.AsyncFunctionDef)):
                    found.extend(_scan_function(path, node.name, child, text))
        elif isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
            found.extend(_scan_function(path, "", node, text))
    found.sort(key=lambda item: (item.line, item.pattern))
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
