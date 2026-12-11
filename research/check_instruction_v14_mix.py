"""Validate the v14 mix before training."""
from __future__ import annotations

import hashlib
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))


V11 = ROOT / "data" / "instruction_rejection_v11" / "train_mix.jsonl"
V13 = ROOT / "data" / "instruction_rejection_v13" / "train_mix.jsonl"
DATA = ROOT / "data" / "instruction_rejection_v14"
MIX = DATA / "train_mix.jsonl"
MANIFEST = DATA / "manifest.json"
EXPECTED_BASE = 4717
EXPECTED_TOTAL = 5886


def sha256_lf(path: Path) -> str:
    return hashlib.sha256(
        path.read_bytes().replace(b"\r\n", b"\n")).hexdigest()


def rows(path: Path) -> list[dict]:
    return [json.loads(line) for line in path.read_text(
        encoding="utf-8").splitlines() if line.strip()]


def main() -> int:
    errors = []
    mix = rows(MIX)
    v13 = rows(V13)
    v11 = rows(V11)
    if len(mix) != EXPECTED_TOTAL:
        errors.append(f"total {len(mix)} != {EXPECTED_TOTAL}")
    if mix[:EXPECTED_BASE] != v13:
        errors.append("v13 prefix changed")
    replay = mix[EXPECTED_BASE:]
    v11_key = {
        json.dumps({k: v for k, v in row.items() if k != "source"},
                   sort_keys=True, ensure_ascii=False)
        for row in v11
    }
    for row in replay:
        if row.get("source") not in ("v14_replay", "v14_safety_replay"):
            errors.append(f"unexpected replay source {row.get('source')}")
            break
        key = json.dumps({k: v for k, v in row.items() if k != "source"},
                         sort_keys=True, ensure_ascii=False)
        if key not in v11_key:
            errors.append(f"replay row not found in v11: {row.get('type')}")
            break
        if not row.get("messages"):
            errors.append("replay row missing messages")
            break
        if row.get("source") == "v14_replay" and not row.get("type"):
            errors.append("targeted replay row missing type")
            break
    manifest = json.loads(MANIFEST.read_text(encoding="utf-8"))
    if manifest.get("sha256") != sha256_lf(MIX):
        errors.append("manifest sha mismatch")
    if manifest.get("total") != EXPECTED_TOTAL:
        errors.append("manifest total mismatch")
    print("SUMMARY:", "PASS" if not errors else "FAIL")
    for error in errors:
        print(" -", error)
    print("rows", len(mix), "replay", len(replay),
          "sha", sha256_lf(MIX))
    return 0 if not errors else 1


if __name__ == "__main__":
    raise SystemExit(main())
