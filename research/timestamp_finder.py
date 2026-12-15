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
- ``strict-iso-strptime``: ``datetime.strptime`` / ``time.strptime`` requires
  ``"%Y-%m-%dT%H:%M:%S"``, rejecting valid trailing ``Z`` / offsets.
- ``lexical-timestamp-compare``: ordering comparisons such as
  ``event["at"] > last_at`` compare raw timestamp strings lexically.
- ``aware-date-without-conversion``: ``now.date()`` /
  ``datetime.fromisoformat(...).date()`` / ``date.fromisoformat(text[:10])``
  extracts a local calendar date from an aware value without ``astimezone()``.
- ``literal-z-without-utc``: ``now.strftime("%...Z")`` appends a literal UTC
  ``Z`` without converting an aware datetime with ``astimezone()``.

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
    "lexical-timestamp-compare",
    "aware-date-without-conversion",
    "literal-z-without-utc",
)
TIMESTAMP_KEYS = {
    "at", "created", "completed", "started_at", "finished_at", "updated",
    "updated_at", "timestamp", "ts", "date", "due", "valid_from",
    "exported_at", "promoted_at",
}
TIMESTAMP_COMPARE_KEYS = TIMESTAMP_KEYS - {"date", "due"}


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


def _timestamp_subscript(node: ast.AST,
                         keys: set[str] = TIMESTAMP_KEYS) -> bool:
    return (isinstance(node, ast.Subscript)
            and isinstance(node.slice, ast.Constant)
            and isinstance(node.slice.value, str)
            and node.slice.value in keys)


def _dict_get_timestamp(node: ast.AST,
                        keys: set[str] = TIMESTAMP_KEYS) -> bool:
    if not isinstance(node, ast.Call):
        return False
    func = node.func
    if not (isinstance(func, ast.Attribute) and func.attr == "get"):
        return False
    return (bool(node.args)
            and isinstance(node.args[0], ast.Constant)
            and isinstance(node.args[0].value, str)
            and node.args[0].value in keys)


def _raw_timestamp_access(expr: ast.AST,
                          keys: set[str] = TIMESTAMP_KEYS) -> bool:
    """Return True for raw timestamp field access, skipping parsed helpers."""
    if isinstance(expr, ast.Subscript):
        return _timestamp_subscript(expr, keys)
    if isinstance(expr, ast.Call):
        if _dict_get_timestamp(expr, keys):
            return True
        if _call_name(expr) == "str":
            return any(_raw_timestamp_access(arg, keys) for arg in expr.args)
        return False
    if isinstance(expr, ast.BoolOp):
        return any(_raw_timestamp_access(value, keys)
                   for value in expr.values)
    if isinstance(expr, ast.BinOp):
        return (_raw_timestamp_access(expr.left, keys)
                or _raw_timestamp_access(expr.right, keys))
    if isinstance(expr, ast.UnaryOp):
        return _raw_timestamp_access(expr.operand, keys)
    if isinstance(expr, ast.IfExp):
        return (_raw_timestamp_access(expr.body, keys)
                or _raw_timestamp_access(expr.orelse, keys))
    if isinstance(expr, (ast.Tuple, ast.List, ast.Set)):
        return any(_raw_timestamp_access(item, keys) for item in expr.elts)
    return False


def _key_uses_raw_timestamp(expr: ast.AST, local_funcs: dict[str, ast.AST],
                            seen: set[str] | None = None) -> bool:
    if _raw_timestamp_access(expr):
        return True
    if isinstance(expr, ast.Lambda):
        return _key_uses_raw_timestamp(expr.body, local_funcs, seen)
    seen = seen if seen is not None else set()
    if isinstance(expr, ast.Name) and expr.id in local_funcs:
        if expr.id in seen:
            return False
        seen.add(expr.id)
        nested = local_funcs[expr.id]
        for child in ast.walk(nested):
            if isinstance(child, ast.Return) and child.value is not None:
                if _key_uses_raw_timestamp(child.value, local_funcs, seen):
                    return True
            elif (isinstance(child, (ast.Assign, ast.AnnAssign))
                  and child.value is not None):
                if _key_uses_raw_timestamp(child.value, local_funcs, seen):
                    return True
    return False


def _lexical_timestamp_sort(path, class_name, function) -> list[Candidate]:
    local_funcs = {
        node.name: node for node in ast.walk(function)
        if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef))
        and node is not function
    }
    found = []
    for node in ast.walk(function):
        if not isinstance(node, ast.Call):
            continue
        attr = ""
        if isinstance(node.func, ast.Name):
            attr = node.func.id
        elif isinstance(node.func, ast.Attribute):
            attr = node.func.attr
        if attr not in ("sorted", "sort"):
            continue
        for keyword in node.keywords:
            if keyword.arg != "key":
                continue
            if _key_uses_raw_timestamp(keyword.value, local_funcs):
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
        if _call_name(node) not in (
                "datetime.strptime", "time.strptime", "strptime"):
            continue
        if len(node.args) < 2:
            continue
        fmt = node.args[1]
        if isinstance(fmt, ast.Constant) and fmt.value in strict:
            found.append(Candidate(
                path=path, line=node.lineno, class_name=class_name,
                function=function.name, pattern="strict-iso-strptime",
                reason="strptime format rejects valid trailing Z, offset "
                       "and fractional ISO timestamps"))
    return found


def _lexical_timestamp_compare(path, class_name, function) -> list[Candidate]:
    found = []
    ordering = (ast.Lt, ast.LtE, ast.Gt, ast.GtE)
    for node in ast.walk(function):
        if not isinstance(node, ast.Compare):
            continue
        if not any(isinstance(op, ordering) for op in node.ops):
            continue
        operands = [node.left, *node.comparators]
        if not any(_raw_timestamp_access(item, TIMESTAMP_COMPARE_KEYS)
                   for item in operands):
            continue
        found.append(Candidate(
            path=path, line=node.lineno, class_name=class_name,
            function=function.name, pattern="lexical-timestamp-compare",
            reason="ordering comparison uses raw timestamp strings "
                   "lexically instead of parsed instants"))
    return found


def _normalizes_with_astimezone(function) -> bool:
    for node in ast.walk(function):
        if isinstance(node, ast.Call):
            if _is_astimezone_call(node) or _call_name(node) == "_as_local":
                return True
    return False


def _is_day_slice(node: ast.AST) -> bool:
    if not isinstance(node, ast.Subscript):
        return False
    slc = node.slice
    return (isinstance(slc, ast.Slice)
            and slc.lower is None and slc.step is None
            and isinstance(slc.upper, ast.Constant)
            and slc.upper.value == 10)


def _aware_date_extraction(path, class_name, function) -> list[Candidate]:
    if _normalizes_with_astimezone(function):
        return []
    iso_names: set[str] = set()
    slice_names: set[str] = set()
    for node in ast.walk(function):
        if not isinstance(node, (ast.Assign, ast.AnnAssign)):
            continue
        value = node.value
        if value is None:
            continue
        targets = ([node.target] if isinstance(node, ast.AnnAssign)
                   else node.targets)
        names = [target.id for target in targets
                 if isinstance(target, ast.Name)]
        if not names:
            continue
        if any(_is_datetime_fromisoformat(child)
               for child in ast.walk(value)):
            iso_names.update(names)
        if any(_is_day_slice(child) for child in ast.walk(value)):
            slice_names.update(names)
    lines: list[int] = []
    for node in ast.walk(function):
        if not isinstance(node, ast.Call):
            continue
        func = node.func
        if (isinstance(func, ast.Attribute) and func.attr == "date"
                and not node.args):
            receiver = func.value
            if isinstance(receiver, ast.Name) and (
                    receiver.id == "now" or receiver.id in iso_names):
                lines.append(node.lineno)
            elif isinstance(receiver, ast.Call):
                if _is_datetime_fromisoformat(receiver):
                    lines.append(node.lineno)
                elif (isinstance(receiver.func, ast.Attribute)
                      and receiver.func.attr == "replace"
                      and any(_is_datetime_fromisoformat(child)
                              for child in ast.walk(receiver.func.value))):
                    lines.append(node.lineno)
        elif _call_name(node) == "date.fromisoformat" and node.args:
            arg = node.args[0]
            if _is_day_slice(arg) or (
                    isinstance(arg, ast.Name) and arg.id in slice_names):
                lines.append(node.lineno)
    if not lines:
        return []
    return [Candidate(
        path=path, line=min(lines), class_name=class_name,
        function=function.name, pattern="aware-date-without-conversion",
        reason="extracts a calendar date from a datetime/ISO value "
               "without astimezone timezone conversion")]


def _literal_z_without_utc(path, class_name, function,
                           text: str) -> list[Candidate]:
    found = []
    for node in ast.walk(function):
        if not isinstance(node, ast.Call):
            continue
        func = node.func
        if not (isinstance(func, ast.Attribute) and func.attr == "strftime"):
            continue
        receiver = func.value
        if isinstance(receiver, ast.Name) and receiver.id == "time":
            continue
        if not node.args:
            continue
        fmt = node.args[0]
        if not (isinstance(fmt, ast.Constant)
                and isinstance(fmt.value, str)
                and fmt.value.endswith("Z")):
            continue
        segment = ast.get_source_segment(text, receiver) or ""
        lowered = segment.lower()
        if any(token in lowered for token in (
                "astimezone", "timezone.utc", "utcnow", "gmtime",
                "_format_timestamp", "utc")):
            continue
        found.append(Candidate(
            path=path, line=node.lineno, class_name=class_name,
            function=function.name, pattern="literal-z-without-utc",
            reason="formats datetime with a literal trailing Z without "
                   "converting aware values to UTC"))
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
    rows.extend(_lexical_timestamp_compare(path, class_name, function))
    rows.extend(_aware_date_extraction(path, class_name, function))
    rows.extend(_literal_z_without_utc(path, class_name, function, text))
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
