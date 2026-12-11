"""Stage the 4.9.0 filtered instruction adapter (v12, selected seed).

The caller downloads the chosen Kaggle adapter first, then runs:

    python scripts/stage_release_490.py --seed 23 \
        --adapter-dir tmp/kaggle_v12_3seed_adapter/instruction_rejection_v12b_s23/adapter

The script refuses to stage a seed that did not pass the frozen v12 gate.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import shutil
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
STAGE = ROOT / "dist" / "release_490"
GATE = ROOT / "research" / "results" / "instruction_v12_3seed_gate.json"
DEFAULT_CARD = ROOT / "docs" / "INSTRUCTION_V12_ADAPTER_CARD.md"

ADAPTER_FILES = ("adapter_config.json", "adapter_model.safetensors")

ADAPTER_FRONT = """---
base_model: byjameson/atom-zero-1.5b
library_name: peft
pipeline_tag: text-generation
tags:
- atom-zero
- lora
- instruction
- filtered
- targeted-format
- transformers
---

"""


def sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for block in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(block)
    return digest.hexdigest()


def gate_row(seed: int) -> dict:
    if not GATE.is_file():
        raise SystemExit(f"missing v12 gate: {GATE}")
    payload = json.loads(GATE.read_text(encoding="utf-8"))
    if not payload.get("all_passed"):
        raise SystemExit("v12 gate did not pass; refusing to stage a release")
    for row in payload.get("seeds", []):
        if row.get("path", "").endswith(f"v12b_s{seed}.json") or \
                f"s{seed}.json" in row.get("path", ""):
            if not row.get("passed"):
                raise SystemExit(f"seed {seed} did not pass the v12 gate")
            return row
    raise SystemExit(f"seed {seed} is not in the v12 gate evidence")


def stage_adapter(seed: int, source: Path, card: Path) -> Path:
    if not source.is_dir():
        raise SystemExit(f"missing adapter dir: {source}")
    for name in ADAPTER_FILES:
        if not (source / name).is_file():
            raise SystemExit(f"missing {name} under {source}")
    adapter = STAGE / f"atom-zero-1.5b-instruction-v12b-s{seed}"
    adapter.mkdir(parents=True)
    for name in ADAPTER_FILES:
        shutil.copy2(source / name, adapter / name)
    config_path = adapter / "adapter_config.json"
    config = json.loads(config_path.read_text(encoding="utf-8"))
    config["base_model_name_or_path"] = "byjameson/atom-zero-1.5b"
    config_path.write_text(json.dumps(config, indent=2) + "\n",
                           encoding="utf-8")
    front = ADAPTER_FRONT
    (adapter / "README.md").write_text(
        front + card.read_text(encoding="utf-8"), encoding="utf-8")
    for name in ("LICENSE", "NOTICE"):
        src = ROOT / name
        if src.exists():
            shutil.copy2(src, adapter / name)
    return adapter


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--seed", type=int, required=True,
                        choices=(13, 17, 23))
    parser.add_argument("--adapter-dir", required=True)
    parser.add_argument("--card", default=str(DEFAULT_CARD))
    args = parser.parse_args(argv)
    row = gate_row(args.seed)
    card = Path(args.card)
    if not card.is_file():
        raise SystemExit(f"missing adapter card: {card}")
    if STAGE.exists():
        shutil.rmtree(STAGE)
    adapter = stage_adapter(args.seed, Path(args.adapter_dir), card)
    files = {}
    for path in sorted(adapter.iterdir()):
        if path.is_file():
            files[f"{adapter.name}/{path.name}"] = {
                "bytes": path.stat().st_size,
                "sha256": sha256(path),
            }
    payload = {
        "version": "4.9.0",
        "adapter_repo": f"byjameson/atom-zero-1.5b-instruction-v12b-s{args.seed}",
        "scope": ("filtered instruction research candidate; mandatory safety "
                  "layer; no general chat/safety/ASI claim"),
        "gate": {
            "holdout": row.get("holdout"),
            "holdout_gain_vs_s61": row.get("holdout_gain_vs_s61"),
            "unknown_passed": row.get("unknown_passed"),
            "targeted_total": row.get("targeted_total"),
            "guards": row.get("guards"),
        },
        "evidence": {
            "gate": "research/results/instruction_v12_3seed_gate.json",
            "adapter_card": str(card.relative_to(ROOT)),
            "release_notes": "docs/RELEASE_4.9.0_GITHUB.md",
        },
        "files": files,
    }
    (STAGE / "manifest.json").write_text(
        json.dumps(payload, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(payload, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
