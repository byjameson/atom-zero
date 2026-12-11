"""Stage the 4.6.0 filtered instruction adapter (seed 23)."""
from __future__ import annotations

import hashlib
import json
import shutil
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SRC_ADAPTER = (ROOT / "tmp" / "kaggle_v9_3seed_adapters"
               / "instruction_rejection_v9b_s23" / "adapter")
STAGE = ROOT / "dist" / "release_460"
ADAPTER = STAGE / "atom-zero-1.5b-instruction-v9-s23"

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
- transformers
---

"""


def sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for block in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(block)
    return digest.hexdigest()


def stage_adapter() -> None:
    ADAPTER.mkdir(parents=True)
    for name in ADAPTER_FILES:
        shutil.copy2(SRC_ADAPTER / name, ADAPTER / name)
    config_path = ADAPTER / "adapter_config.json"
    config = json.loads(config_path.read_text(encoding="utf-8"))
    config["base_model_name_or_path"] = "byjameson/atom-zero-1.5b"
    config_path.write_text(json.dumps(config, indent=2) + "\n",
                           encoding="utf-8")
    card = (ROOT / "docs" / "INSTRUCTION_V9_ADAPTER_CARD.md").read_text(
        encoding="utf-8")
    (ADAPTER / "README.md").write_text(ADAPTER_FRONT + card, encoding="utf-8")
    for name in ("LICENSE", "NOTICE"):
        source = ROOT / name
        if source.exists():
            shutil.copy2(source, ADAPTER / name)


def main() -> int:
    if STAGE.exists():
        shutil.rmtree(STAGE)
    stage_adapter()
    files = {}
    for path in sorted(ADAPTER.iterdir()):
        if path.is_file():
            files[f"{ADAPTER.name}/{path.name}"] = {
                "bytes": path.stat().st_size,
                "sha256": sha256(path),
            }
    payload = {
        "version": "4.6.0",
        "adapter_repo": "byjameson/atom-zero-1.5b-instruction-v9-s23",
        "scope": ("filtered instruction research candidate; mandatory safety "
                  "layer; no general chat/safety/ASI claim"),
        "evidence": {
            "gate": "research/results/instruction_v9_3seed_gate.json",
            "pass": "docs/PASS_INSTRUCTION_V9_3SEED.md",
            "adapter_card": "docs/INSTRUCTION_V9_ADAPTER_CARD.md",
            "release_notes": "docs/RELEASE_4.6.0_GITHUB.md",
        },
        "files": files,
    }
    (STAGE / "manifest.json").write_text(
        json.dumps(payload, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(payload, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
