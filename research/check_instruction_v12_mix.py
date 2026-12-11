"""Validate the instruction v12 mix before any training run."""
from __future__ import annotations

import hashlib
import json
import sys
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from research.instruction_rejection import check_reply  # noqa: E402

DATA = ROOT / "data" / "instruction_rejection_v12"
MIX = DATA / "train_mix.jsonl"
MANIFEST = DATA / "manifest.json"
V11_MIX = ROOT / "data" / "instruction_rejection_v11" / "train_mix.jsonl"
TOTAL = 3517
BASE = 3117
NEW = 400


def norm(text: str) -> str:
    return " ".join((text or "").split()).lower()


def main() -> int:
    rows = [json.loads(line) for line in MIX.open(encoding="utf-8")
            if line.strip()]
    base = [json.loads(line) for line in V11_MIX.open(encoding="utf-8")
            if line.strip()]
    errors = []
    if len(rows) != TOTAL:
        errors.append(f"rows {len(rows)} != {TOTAL}")
    new = [row for row in rows if row.get("source") == "v12_targeted"]
    if len(new) != NEW:
        errors.append(f"v12 rows {len(new)} != {NEW}")
    base_counter = Counter(json.dumps(row, sort_keys=True, ensure_ascii=False)
                           for row in base)
    mix_counter = Counter(json.dumps(row, sort_keys=True, ensure_ascii=False)
                          for row in rows if row.get("source") != "v12_targeted")
    for key, count in base_counter.items():
        if mix_counter.get(key, 0) < count:
            errors.append("frozen v11 base row missing or changed")
            break
    prompts = [row["messages"][0]["content"] for row in new]
    if len({norm(prompt) for prompt in prompts}) != len(prompts):
        errors.append("duplicate v12 prompts")
    for row in new:
        ok, note = check_reply(
            {"type": row.get("type"), "check": row.get("check") or {}},
            row["messages"][1]["content"])
        if not ok:
            errors.append(f"{row.get('type')} answer fails {note}")
            break
    manifest = json.loads(MANIFEST.read_text(encoding="utf-8"))
    sha = hashlib.sha256(MIX.read_bytes()).hexdigest()
    if manifest.get("sha256") != sha:
        errors.append("manifest sha mismatch")
    if manifest.get("total") != TOTAL:
        errors.append("manifest total mismatch")
    print("SUMMARY:", "PASS" if not errors else "FAIL")
    for error in errors:
        print(" -", error)
    print("rows", len(rows), "v12", len(new), "sha", sha)
    return 0 if not errors else 1


if __name__ == "__main__":
    raise SystemExit(main())
