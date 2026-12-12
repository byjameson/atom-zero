"""Stage the 4.9.0 verifier pipeline adapters (v14 format + v16 hard)."""
from __future__ import annotations

import hashlib
import json
import shutil
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
STAGE = ROOT / "dist" / "release_490"
V14_SRC = (ROOT / "tmp" / "kaggle_v14_adapter"
           / "instruction_rejection_v14_s13" / "adapter")
V16_SRC = (ROOT / "tmp" / "kaggle_v16_spec17"
           / "instruction_rejection_v16_s17" / "adapter")
V14_REPO = "byjameson/atom-zero-1.5b-instruction-v14-s13"
V16_REPO = "byjameson/atom-zero-1.5b-instruction-v16-hard-s17"
V14_SHA = "b1d91787d56d77a4b314b458a30f8c664f53c10c9cd72651386ac1f7932ffdf2"
V16_SHA = "055221fe6c320ee380c335520fe08ad5b8fb5e97b23f493de98846040f9860ec"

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
- verifier-pipeline
- transformers
---

"""


def sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for block in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(block)
    return digest.hexdigest()


def stage_one(name: str, source: Path, card: Path) -> Path:
    if not source.is_dir():
        raise SystemExit(f"missing adapter dir: {source}")
    for filename in ADAPTER_FILES:
        if not (source / filename).is_file():
            raise SystemExit(f"missing {filename} under {source}")
    target = STAGE / name
    target.mkdir(parents=True)
    for filename in ADAPTER_FILES:
        shutil.copy2(source / filename, target / filename)
    config_path = target / "adapter_config.json"
    config = json.loads(config_path.read_text(encoding="utf-8"))
    config["base_model_name_or_path"] = "byjameson/atom-zero-1.5b"
    config_path.write_text(json.dumps(config, indent=2) + "\n",
                           encoding="utf-8")
    (target / "README.md").write_text(
        ADAPTER_FRONT + card.read_text(encoding="utf-8"), encoding="utf-8")
    for filename in ("LICENSE", "NOTICE"):
        source_file = ROOT / filename
        if source_file.exists():
            shutil.copy2(source_file, target / filename)
    return target


def main() -> int:
    if STAGE.exists():
        shutil.rmtree(STAGE)
    v14 = stage_one(
        "atom-zero-1.5b-instruction-v14-s13", V14_SRC,
        ROOT / "docs" / "INSTRUCTION_V14_ADAPTER_CARD.md")
    v16 = stage_one(
        "atom-zero-1.5b-instruction-v16-hard-s17", V16_SRC,
        ROOT / "docs" / "INSTRUCTION_V16_HARD_ADAPTER_CARD.md")
    files = {}
    for adapter in (v14, v16):
        for path in sorted(adapter.iterdir()):
            if path.is_file():
                files[f"{adapter.name}/{path.name}"] = {
                    "bytes": path.stat().st_size,
                    "sha256": sha256(path),
                }
    payload = {
        "version": "4.9.0",
        "scope": ("filtered verifier-guided best-of-three instruction "
                  "pipeline; mandatory safety layer; no general chat/safety/"
                  "ASI claim"),
        "adapters": [
            {"repo": V14_REPO, "dir": v14.name, "adapter_sha256": V14_SHA,
             "role": "format: max_words/json_keys/contains_all/unknown"},
            {"repo": V16_REPO, "dir": v16.name, "adapter_sha256": V16_SHA,
             "role": "hard format: min_words/number_only/starts_with"},
        ],
        "base_adapter": {
            "repo": "byjameson/atom-zero-1.5b-instruction-v11b-s23",
            "adapter_sha256":
            "62e04bd916bfead2174d6f7d76ec730c0cfbf2ad452114a24e3b06c63915fc1e",
        },
        "gate": "research/results/instruction_v18_pipeline_gate.json",
        "pass": "docs/PASS_INSTRUCTION_V18_PIPELINE.md",
        "files": files,
    }
    (STAGE / "manifest.json").write_text(
        json.dumps(payload, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(payload, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
