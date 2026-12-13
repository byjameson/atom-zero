"""Promote passing multi-tool scratch entries into the canonical registry.

The previous single-domain accepted entries are archived first, then the
canonical names are rewritten with the multi-tool adapter's accepted code and
provenance. Product package sync is a separate step.
"""
from __future__ import annotations

import argparse
import json
import sys
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
for path in (ROOT, ROOT / "src"):
    if str(path) not in sys.path:
        sys.path.insert(0, str(path))

from atomzero.tool_registry import ToolRegistry  # noqa: E402

PROMOTIONS = {
    "multi_time_add_minutes": {
        "name": "time_add_minutes", "version": 3,
        "archive": "time_add_minutes_tool_adapter",
    },
    "multi_date_weekday": {
        "name": "date_weekday", "version": 3,
        "archive": "date_weekday_tool_adapter",
    },
}


def archive_entry(registry: ToolRegistry, entry: dict, name: str) -> None:
    provenance = dict(entry.get("provenance") or {})
    if provenance.get("stage") == "multi-tool-adapter":
        return
    archived = dict(entry)
    archived["name"] = name
    archived.pop("path", None)
    archived["provenance"] = provenance
    archived["provenance"]["superseded_by"] = "multi-tool-adapter"
    registry.save(archived)


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--source", default=str(
        ROOT / "data" / "tool_registry_multitool"))
    parser.add_argument("--target", default=str(
        ROOT / "data" / "tool_registry"))
    parser.add_argument("--gate", default=str(
        ROOT / "research" / "results" / "skill_v26_multitool_gate.json"))
    parser.add_argument("--force", action="store_true",
                        help="allow re-promotion over an existing multi-tool entry")
    args = parser.parse_args(argv)

    gate_path = Path(args.gate)
    if not gate_path.is_file():
        raise SystemExit(f"gate artifact missing: {gate_path}")
    gate = json.loads(gate_path.read_text(encoding="utf-8"))
    if gate.get("all_passed") is not True or \
            gate.get("stage") != "multi-tool-adapter":
        raise SystemExit("gate did not pass; refusing to promote")

    source = ToolRegistry.from_dir(args.source)
    target = ToolRegistry.from_dir(args.target)
    validated = {}
    for source_name, spec in PROMOTIONS.items():
        entry = source.get(source_name)
        if entry is None or entry.get("status") != "accepted":
            raise SystemExit(f"source entry not accepted: {source_name}")
        provenance = entry.get("provenance") or {}
        if provenance.get("stage") != "multi-tool-adapter":
            raise SystemExit(f"wrong source stage: {source_name}")
        domain = (gate.get("domains") or {}).get(
            provenance.get("domain")) or {}
        registry = domain.get("registry") or {}
        if domain.get("accepted") is not True or \
                registry.get("code_sha256") != entry.get("code_sha256"):
            raise SystemExit(f"gate is not bound to source entry: {source_name}")
        if gate.get("train_mix_sha256") != provenance.get(
                "train_mix_sha256"):
            raise SystemExit(f"train-mix mismatch: {source_name}")
        if gate.get("adapter_sha256") != provenance.get("adapter_sha256"):
            raise SystemExit(f"adapter mismatch: {source_name}")
        current = target.get(spec["name"])
        if current is not None and (current.get("provenance") or {}).get(
                "stage") == "multi-tool-adapter" and not args.force:
            raise SystemExit(
                f"canonical entry already multi-tool: {spec['name']}")
        validated[source_name] = (entry, current)

    promoted = {}
    for source_name, (entry, current) in validated.items():
        spec = PROMOTIONS[source_name]
        provenance = entry.get("provenance") or {}
        if current is not None:
            archive_entry(target, current, spec["archive"])
        payload = dict(entry)
        payload["name"] = spec["name"]
        payload["version"] = spec["version"]
        payload.pop("path", None)
        payload["provenance"] = dict(provenance)
        payload["provenance"].update({
            "promoted_from": source_name,
            "promoted_at": datetime.now(timezone.utc).isoformat(),
            "source_registry": str(Path(args.source)),
        })
        path = target.save(payload)
        promoted[spec["name"]] = {
            "path": str(path), "code_sha256": payload["code_sha256"],
            "version": spec["version"],
        }
    print(json.dumps({"promoted": promoted}, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
