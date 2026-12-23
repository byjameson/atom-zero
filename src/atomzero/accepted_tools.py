"""Runtime routing for accepted v26 code tools.

The research loop accepts a tool only after public/validation/hidden tests. An
accepted tool is copied here with its code hash and provenance. This module
routes only the frozen prompt families to those functions; everything else
returns ``handled: False`` and keeps the normal model path.

The bundled JSON is not a sandbox. It contains code that the v26 sandbox
already accepted; the hash check prevents silent edits.
"""
from __future__ import annotations

import json
import re
from pathlib import Path

from atomzero.tool_registry import code_sha256

__all__ = ["AcceptedToolError", "load_tools", "route_accepted_tool"]


class AcceptedToolError(ValueError):
    """Raised when bundled tool data or routing is invalid."""


_TIME_RE = re.compile(
    r"\s*What time is ((?:[01]\d|2[0-3]):[0-5]\d) plus (\d+) minutes\?\s*"
    r"End with 'Answer: HH:MM'\.?\s*$", re.IGNORECASE)
_DATE_RE = re.compile(
    r"\s*What day of the week is (\d{4}-\d{2}-\d{2})\?\s*"
    r"End with 'Answer: Weekday'\.?\s*$", re.IGNORECASE)
_GCD_RE = re.compile(
    r"\s*What is the greatest common divisor of ([1-9]\d*) and "
    r"([1-9]\d*)\?\s*End with 'Answer: <integer>'\.?\s*$", re.IGNORECASE)
_COLLATZ_RE = re.compile(
    r"\s*How many Collatz steps does ([1-9]\d*) take to reach 1\?\s*"
    r"End with 'Answer: <integer>'\.?\s*$", re.IGNORECASE)
_FIB_RE = re.compile(
    r"\s*What is F\((0|[1-9]\d*)\) in the Fibonacci sequence, where "
    r"F\(0\)=0 and F\(1\)=1\?\s*End with 'Answer: <integer>'\.?\s*$",
    re.IGNORECASE)
_FACT_RE = re.compile(
    r"\s*What is (0|[1-9]\d*) factorial\?\s*"
    r"End with 'Answer: <integer>'\.?\s*$", re.IGNORECASE)
_PRIME_RE = re.compile(
    r"\s*How many primes are there up to ((?:0|[1-9]\d{0,6}))\?\s*"
    r"End with 'Answer: <integer>'\.?\s*$", re.IGNORECASE)
_PRIME_MAX = 1_000_000
_MODPOW_RE = re.compile(
    r"\s*What is (0|[1-9]\d{0,6})\^(0|[1-9]\d{0,6}) mod ([1-9]\d{0,8})\?\s*"
    r"End with 'Answer: <integer>'\.?\s*$", re.IGNORECASE)
_MODPOW_BASE_MAX = 1_000_000
_MODPOW_EXP_MAX = 1_000_000
_MODPOW_MOD_MAX = 999_999_999

_ALLOWED_IMPORTS = {"datetime", "_strptime", "re", "time"}
_SAFE = {
    "int": int, "str": str, "len": len, "divmod": divmod, "range": range,
    "map": map, "filter": filter, "list": list, "tuple": tuple,
    "dict": dict, "set": set, "enumerate": enumerate, "zip": zip,
    "sum": sum, "min": min, "max": max, "abs": abs, "sorted": sorted,
    "bool": bool, "float": float, "round": round,
    "ValueError": ValueError, "Exception": Exception,
}


def _import(name, *args, **kwargs):
    if name.split(".")[0] not in _ALLOWED_IMPORTS:
        raise ImportError(name)
    return __import__(name, *args, **kwargs)


_SAFE["__import__"] = _import


def _default_path() -> Path:
    return Path(__file__).with_name("accepted_tools.json")


def _compile(item: dict) -> dict:
    name = str(item.get("name", "")).strip()
    function = str(item.get("function", "")).strip()
    code = str(item.get("code", ""))
    if not name or not function or not code.strip():
        raise AcceptedToolError("tool name, function and code are required")
    expected = str(item.get("code_sha256", ""))
    actual = code_sha256(code)
    if expected != actual:
        raise AcceptedToolError(
            f"{name}: code hash mismatch ({expected or 'missing'} != {actual})")
    namespace = {"__builtins__": dict(_SAFE)}
    try:
        exec(compile(code, f"<accepted-tool:{name}>", "exec"), namespace)
    except Exception as exc:
        raise AcceptedToolError(f"{name}: {type(exc).__name__}: {exc}") from exc
    fn = namespace.get(function)
    if not callable(fn):
        raise AcceptedToolError(f"{name}: function {function} is missing")
    raw_version = item.get("version", 1)
    if isinstance(raw_version, bool) or not isinstance(raw_version, int):
        raise AcceptedToolError(f"{name}: version must be an integer")
    raw_provenance = item.get("provenance")
    if raw_provenance is None:
        provenance = {}
    elif not isinstance(raw_provenance, dict):
        raise AcceptedToolError(f"{name}: provenance must be an object")
    else:
        provenance = dict(raw_provenance)
    return {"name": name, "function": function, "fn": fn,
            "version": raw_version,
            "provenance": provenance}


def load_tools(path: str | Path | None = None) -> dict[str, dict]:
    """Load and verify the bundled accepted tools, keyed by function name."""
    source = Path(path) if path else _default_path()
    try:
        payload = json.loads(source.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as exc:
        raise AcceptedToolError(f"{source}: {exc}") from exc
    if not isinstance(payload, dict):
        raise AcceptedToolError(
            f"{source}: accepted tools must be a JSON object")
    entries = payload.get("tools", [])
    if not isinstance(entries, list):
        raise AcceptedToolError(f"{source}: tools must be a list")
    tools = {}
    for item in entries:
        if not isinstance(item, dict):
            raise AcceptedToolError(
                f"{source}: each tool must be a JSON object")
        tool = _compile(item)
        if tool["function"] in tools:
            raise AcceptedToolError(f"duplicate tool: {tool['function']}")
        tools[tool["function"]] = tool
    return tools


_DEFAULT_CACHE: dict[str, dict] | None = None


def _default_tools() -> dict[str, dict]:
    global _DEFAULT_CACHE
    if _DEFAULT_CACHE is None:
        _DEFAULT_CACHE = load_tools()
    return _DEFAULT_CACHE


def _answer(tool: dict, value) -> dict:
    if isinstance(value, bool) or value is None:
        raise AcceptedToolError(f"{tool['name']}: invalid result")
    if isinstance(value, int):
        value = str(value)
    if not isinstance(value, str) or not value.strip():
        raise AcceptedToolError(f"{tool['name']}: empty result")
    return {"handled": True, "kind": tool["name"], "tool": tool["name"],
            "final": value, "answer": f"Answer: {value}"}


def route_accepted_tool(prompt: str,
                        tools: dict[str, dict] | None = None) -> dict:
    """Route one frozen prompt family to an accepted tool, or return False."""
    text = " ".join(str(prompt or "").split())
    if not text:
        return {"handled": False}
    loaded = tools if tools is not None else _default_tools()
    try:
        match = _TIME_RE.fullmatch(text)
        if match and "add_minutes" in loaded:
            return _answer(loaded["add_minutes"],
                           loaded["add_minutes"]["fn"](match.group(1),
                                                       int(match.group(2))))
        match = _DATE_RE.fullmatch(text)
        if match and "weekday_of" in loaded:
            return _answer(loaded["weekday_of"],
                           loaded["weekday_of"]["fn"](match.group(1)))
        match = _GCD_RE.fullmatch(text)
        if match and "gcd" in loaded:
            return _answer(loaded["gcd"],
                           loaded["gcd"]["fn"](int(match.group(1)),
                                               int(match.group(2))))
        match = _COLLATZ_RE.fullmatch(text)
        if match and "collatz_steps" in loaded:
            return _answer(loaded["collatz_steps"],
                           loaded["collatz_steps"]["fn"](
                               int(match.group(1))))
        match = _FIB_RE.fullmatch(text)
        if match and "fib" in loaded:
            return _answer(loaded["fib"],
                           loaded["fib"]["fn"](int(match.group(1))))
        match = _FACT_RE.fullmatch(text)
        if match and "factorial" in loaded:
            return _answer(loaded["factorial"],
                           loaded["factorial"]["fn"](int(match.group(1))))
        match = _PRIME_RE.fullmatch(text)
        if match and "prime_count" in loaded and \
                int(match.group(1)) <= _PRIME_MAX:
            return _answer(loaded["prime_count"],
                           loaded["prime_count"]["fn"](int(match.group(1))))
        match = _MODPOW_RE.fullmatch(text)
        if match and "mod_pow" in loaded:
            base, exponent, modulus = (int(match.group(1)),
                                       int(match.group(2)),
                                       int(match.group(3)))
            if base <= _MODPOW_BASE_MAX and \
                    exponent <= _MODPOW_EXP_MAX and \
                    2 <= modulus <= _MODPOW_MOD_MAX:
                return _answer(loaded["mod_pow"],
                               loaded["mod_pow"]["fn"](base, exponent, modulus))
    except Exception as exc:
        return {"handled": False, "error": f"{type(exc).__name__}: {exc}"}
    return {"handled": False}
