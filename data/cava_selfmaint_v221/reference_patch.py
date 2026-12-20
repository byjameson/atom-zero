"""Reference fix for tool_registry._validate_entry name/version validation.

Target: src/atomzero/tool_registry.py:_validate_entry (top-level function),
complete function lines 27:61 at HEAD 170ff509 / 4312cbaf.
"""
from __future__ import annotations

import argparse
from pathlib import Path

OLD_BLOCK = '''def _validate_entry(data: dict, path: Path) -> dict:
    if not isinstance(data, dict):
        raise ToolRegistryError(f"{path.name}: entry must be an object")
    name = str(data.get("name", "")).strip()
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
    return {
        "name": name,
        "version": int(data.get("version", 1)),
        "description": str(data.get("description", ""))[:300],
        "code": code,
        "code_sha256": actual,
        "triggers": [str(item) for item in triggers],
        "tests": tests,
        "provenance": dict(data.get("provenance") or {}),
        "status": status,
        "path": str(path),
    }
'''

NEW_BLOCK = '''def _validate_entry(data: dict, path: Path) -> dict:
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
'''


def apply(repo: Path) -> None:
    path = repo / "src/atomzero/tool_registry.py"
    text = path.read_text(encoding="utf-8")
    if OLD_BLOCK not in text:
        raise SystemExit("anchor not found: _validate_entry")
    if text.count(OLD_BLOCK) != 1:
        raise SystemExit("anchor not unique: _validate_entry")
    path.write_text(text.replace(OLD_BLOCK, NEW_BLOCK, 1),
                    encoding="utf-8")


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--repo", required=True)
    args = parser.parse_args()
    apply(Path(args.repo).resolve())
    print("tool_registry _validate_entry name/version fix applied")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
