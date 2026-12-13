"""Promote passing eight-domain scratch entries into the canonical registry."""
from __future__ import annotations

import argparse
import hashlib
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
    "oct_time_add_minutes": {
        "name": "time_add_minutes", "version": 9,
        "archive": "time_add_minutes_sevendomain", "domain": "time",
    },
    "oct_date_weekday": {
        "name": "date_weekday", "version": 9,
        "archive": "date_weekday_sevendomain", "domain": "date",
    },
    "oct_gcd_integer": {
        "name": "gcd_integer", "version": 9,
        "archive": "gcd_integer_sevendomain", "domain": "gcd",
    },
    "oct_collatz_steps": {
        "name": "collatz_integer", "version": 9,
        "archive": "collatz_integer_sevendomain", "domain": "collatz",
    },
    "oct_fibonacci_integer": {
        "name": "fibonacci_integer", "version": 9,
        "archive": "fibonacci_integer_sevendomain", "domain": "fibonacci",
    },
    "oct_factorial_integer": {
        "name": "factorial_integer", "version": 9,
        "archive": "factorial_integer_sevendomain", "domain": "factorial",
    },
    "oct_prime_count": {
        "name": "prime_integer", "version": 9,
        "archive": "prime_integer_sevendomain", "domain": "prime",
    },
    "oct_mod_pow": {
        "name": "modpow_integer", "version": 9,
        "archive": "modpow_integer_previous", "domain": "modpow",
    },
}


def archive_entry(registry: ToolRegistry, entry: dict, name: str) -> None:
    provenance = dict(entry.get("provenance") or {})
    if provenance.get("stage") == "eight-domain-adapter":
        return
    archived = dict(entry)
    archived["name"] = name
    archived.pop("path", None)
    archived["provenance"] = provenance
    archived["provenance"]["superseded_by"] = "eight-domain-adapter"
    registry.save(archived)


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--source", default=str(
        ROOT / "data" / "tool_registry_eightdomain"))
    parser.add_argument("--target", default=str(
        ROOT / "data" / "tool_registry"))
    parser.add_argument("--gate", default=str(
        ROOT / "research" / "results" / "skill_v28_eightdomain_gate.json"))
    parser.add_argument("--loop", default=str(
        ROOT / "research" / "results" / "skill_v28_eightdomain_loop.json"))
    parser.add_argument("--force", action="store_true")
    args = parser.parse_args(argv)

    gate_path = Path(args.gate)
    if not gate_path.is_file():
        raise SystemExit(f"gate artifact missing: {gate_path}")
    gate = json.loads(gate_path.read_text(encoding="utf-8"))
    if gate.get("all_passed") is not True or \
            gate.get("stage") != "eight-domain-adapter":
        raise SystemExit("gate did not pass; refusing to promote")
    loop_path = Path(args.loop)
    if not loop_path.is_file():
        raise SystemExit(f"loop artifact missing: {loop_path}")
    if gate.get("loop_sha256") != hashlib.sha256(
            loop_path.read_bytes()).hexdigest():
        raise SystemExit("gate is not bound to the current loop artifact")

    data_files = {
        "holdout17": "holdout17.jsonl",
        "holdout18": "holdout18.jsonl",
        "holdout19": "holdout19.jsonl",
        "holdout20": "holdout20.jsonl",
        "holdout21": "holdout21.jsonl",
        "holdout22": "holdout22.jsonl",
        "holdout23": "holdout23.jsonl",
        "holdout24": "holdout24.jsonl",
        "holdout25": "holdout25.jsonl",
        "holdout26": "holdout26.jsonl",
        "gcd_discovery": "gcd_discovery.jsonl",
        "collatz_discovery": "collatz_discovery.jsonl",
        "fibonacci_discovery": "fibonacci_discovery.jsonl",
        "factorial_discovery": "factorial_discovery.jsonl",
        "prime_discovery": "prime_discovery.jsonl",
        "modpow_discovery": "modpow_discovery.jsonl",
    }
    data_dir = ROOT / "data" / "skills_v26"
    gate_hashes = gate.get("data_hashes") or {}
    for key, filename in data_files.items():
        path = data_dir / filename
        if not path.is_file() or gate_hashes.get(key) != hashlib.sha256(
                path.read_bytes()).hexdigest():
            raise SystemExit(f"gate data is stale or missing: {key}")
    mix_path = (ROOT / "data" / "tool_adapter_v28_eightdomain"
                / "train_mix.jsonl")
    mix_sha = (hashlib.sha256(mix_path.read_bytes()).hexdigest()
               if mix_path.is_file() else None)
    if mix_sha != gate.get("train_mix_sha256"):
        raise SystemExit("gate train-mix hash does not match the frozen mix")
    mix_manifest = mix_path.parent / "manifest.json"
    if not mix_manifest.is_file():
        raise SystemExit("train-mix manifest missing")
    manifest = json.loads(mix_manifest.read_text(encoding="utf-8"))
    if manifest.get("sha256") != mix_sha or manifest.get("rows") != 870:
        raise SystemExit("train-mix manifest does not match the frozen mix")
    for domain, spec in PROMOTIONS.items():
        result = (gate.get("domains") or {}).get(spec["domain"]) or {}
        holdout = result.get("holdout") or {}
        if result.get("accepted") is not True or \
                holdout.get("passed") != 100 or holdout.get("total") != 100:
            raise SystemExit(
                f"gate domain did not pass holdout: {spec['domain']}")

    source = ToolRegistry.from_dir(args.source)
    target = ToolRegistry.from_dir(args.target)
    validated = {}
    for source_name, spec in PROMOTIONS.items():
        entry = source.get(source_name)
        if entry is None or entry.get("status") != "accepted":
            raise SystemExit(f"source entry not accepted: {source_name}")
        provenance = entry.get("provenance") or {}
        if provenance.get("stage") != "eight-domain-adapter":
            raise SystemExit(f"wrong source stage: {source_name}")
        domain = (gate.get("domains") or {}).get(spec["domain"]) or {}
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
                "stage") == "eight-domain-adapter" and not args.force:
            raise SystemExit(
                f"canonical entry already eight-domain: {spec['name']}")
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
