"""Freeze an instruction-holdout module's CASES as canonical JSONL.

The module may be given as a file path (``research/instruction_holdout37.py``)
or as an importable name (``research.instruction_holdout37`` or
``instruction_holdout37``). By default the output is inferred from the module
stem, e.g. ``instruction_holdout37`` -> ``data/instruction_holdout37.jsonl``.
"""
from __future__ import annotations

import argparse
import hashlib
import importlib
import importlib.util
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
REQUIRED = ("id", "type", "prompt", "check")


def load_cases(spec: str):
    """Import the module and return (CASES, resolved path or None, name)."""
    path = Path(spec)
    candidates = [path]
    if not path.suffix:
        candidates.extend(
            (Path(f"{spec}.py"), ROOT / "research" / f"{spec}.py"))
    for candidate in candidates:
        if candidate.is_file():
            name = f"_frozen_{candidate.stem}"
            module_spec = importlib.util.spec_from_file_location(
                name, candidate)
            if module_spec is None or module_spec.loader is None:
                raise SystemExit(f"cannot load {candidate}")
            module = importlib.util.module_from_spec(module_spec)
            module_spec.loader.exec_module(module)
            return (getattr(module, "CASES", None), candidate.resolve(),
                    candidate.stem)
    try:
        module = importlib.import_module(spec)
    except ModuleNotFoundError as exc:
        raise SystemExit(f"module not found: {spec} ({exc})") from exc
    return getattr(module, "CASES", None), None, spec.rsplit(".", 1)[-1]


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("module", help="module path or importable name")
    parser.add_argument("--out", help="output JSONL path")
    args = parser.parse_args(argv)

    cases, source, stem = load_cases(args.module)
    if not isinstance(cases, list) or not cases:
        raise SystemExit(
            f"{args.module} does not expose a non-empty CASES list")
    for index, case in enumerate(cases, start=1):
        if not isinstance(case, dict) or any(
                key not in case for key in REQUIRED):
            raise SystemExit(f"case {index} is missing one of {REQUIRED}")
        extra = set(case) - set(REQUIRED)
        if extra:
            raise SystemExit(
                f"case {index} has unexpected keys {sorted(extra)}")

    if args.out:
        out = Path(args.out)
    else:
        prefix = stem if stem.startswith("instruction_") else f"instruction_{stem}"
        out = ROOT / "data" / f"{prefix}.jsonl"
    out.parent.mkdir(parents=True, exist_ok=True)
    payload = "".join(
        json.dumps(case, ensure_ascii=False) + "\n" for case in cases)
    out.write_text(payload, encoding="utf-8", newline="\n")

    families: dict[str, int] = {}
    for case in cases:
        families[case["type"]] = families.get(case["type"], 0) + 1
    print(json.dumps({
        "module": str(source) if source else args.module,
        "out": str(out),
        "rows": len(cases),
        "types": len(families),
        "sha256": hashlib.sha256(out.read_bytes()).hexdigest(),
    }, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
