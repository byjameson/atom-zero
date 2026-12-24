"""Persistent registry for code tools proposed by Atom Zero.

The declarative `SkillRegistry` shapes prompts; this registry stores a **code
tool** with its source, tests and provenance so an accepted skill can be
reused and audited. Tools are never executed here; the sandbox runner does that.
"""
from __future__ import annotations

import copy
import hashlib
import json
import os
import re
from pathlib import Path

NAME_RE = re.compile(r"[A-Za-z0-9_-]{1,64}")


class ToolRegistryError(ValueError):
    pass


def code_sha256(code: str) -> str:
    return hashlib.sha256(code.encode("utf-8")).hexdigest()


def _validate_entry(data: dict, path: Path) -> dict:
    if not isinstance(data, dict):
        raise ToolRegistryError(f"{path.name}: entry must be an object")
    raw_name = data.get("name")
    if not isinstance(raw_name, str):
        raise ToolRegistryError(f"{path.name}: invalid name")
    name = raw_name.strip()
    if not NAME_RE.fullmatch(name):
        raise ToolRegistryError(f"{path.name}: invalid name")
    code = data.get("code")
    if not isinstance(code, str) or not code.strip():
        raise ToolRegistryError(f"{path.name}: code is required")
    actual = code_sha256(code)
    if data.get("code_sha256") not in (None, actual):
        raise ToolRegistryError(f"{path.name}: code hash mismatch")
    status = str(data.get("status", "accepted"))
    if status not in ("accepted", "rejected"):
        raise ToolRegistryError(f"{path.name}: invalid status")
    tests = data.get("tests") or {}
    if not isinstance(tests, dict):
        raise ToolRegistryError(f"{path.name}: tests must be an object")
    triggers = data.get("triggers", [])
    if triggers is None:
        triggers = []
    if not isinstance(triggers, (list, tuple)):
        raise ToolRegistryError(f"{path.name}: triggers must be a list")
    raw_version = data.get("version", 1)
    if isinstance(raw_version, bool) or not isinstance(raw_version, int):
        raise ToolRegistryError(f"{path.name}: version must be an integer")
    raw_provenance = data.get("provenance")
    if raw_provenance is not None and not isinstance(raw_provenance, dict):
        raise ToolRegistryError(f"{path.name}: provenance must be an object")
    return {
        "name": name,
        "version": raw_version,
        "description": str(data.get("description", ""))[:300],
        "code": code,
        "code_sha256": actual,
        "triggers": [str(item) for item in triggers],
        "tests": tests,
        "provenance": dict(data.get("provenance") or {}),
        "status": status,
        "path": str(path),
    }


class ToolRegistry:
    def __init__(self, tools: list[dict] | None = None,
                 directory: str = ""):
        self.tools = copy.deepcopy(tools) if tools else []
        self.directory = str(directory)

    @classmethod
    def from_dir(cls, directory: str | Path) -> "ToolRegistry":
        folder = Path(directory).expanduser()
        if not folder.exists():
            return cls([], str(folder))
        if not folder.is_dir():
            raise ToolRegistryError(f"tool path is not a directory: {folder}")
        tools = []
        names = set()
        for path in sorted(folder.glob("*.json")):
            try:
                data = json.loads(path.read_text(encoding="utf-8-sig"))
            except (OSError, UnicodeDecodeError, json.JSONDecodeError) as exc:
                raise ToolRegistryError(f"{path.name}: {exc}") from exc
            entry = _validate_entry(data, path)
            if entry["name"] in names:
                raise ToolRegistryError(f"duplicate tool: {entry['name']}")
            names.add(entry["name"])
            tools.append(entry)
        return cls(tools, str(folder))

    def save(self, entry: dict, directory: str | Path | None = None) -> Path:
        folder = Path(directory or self.directory).expanduser()
        raw = directory if directory is not None else self.directory
        if not str(raw or "").strip():
            raise ToolRegistryError("no registry directory")
        folder.mkdir(parents=True, exist_ok=True)
        payload = dict(entry)
        name = str(payload.get("name", "")).strip()
        if not NAME_RE.fullmatch(name):
            raise ToolRegistryError(f"{name or '<unnamed>'}: invalid name")
        payload["name"] = name
        payload["code_sha256"] = code_sha256(str(payload.get("code", "")))
        path = folder / f"{name}.json"
        validated = _validate_entry(payload, path)
        tmp = path.with_name(path.name + ".tmp")
        tmp.write_text(json.dumps(validated, indent=2, ensure_ascii=False) + "\n",
                       encoding="utf-8")
        os.replace(tmp, path)
        self.tools = [item for item in self.tools
                      if item["name"] != validated["name"]]
        self.tools.append(validated)
        return path

    def get(self, name: str) -> dict | None:
        for item in self.tools:
            if item["name"] == name:
                return copy.deepcopy(item)
        return None

    def list(self) -> list[dict]:
        return [copy.deepcopy(
            {key: value for key, value in item.items() if key != "path"})
            for item in self.tools]
