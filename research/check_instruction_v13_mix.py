"""Validate the instruction v13 mix before any training run."""
from __future__ import annotations

import hashlib
import json
import sys
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from research.instruction_rejection import check_reply  # noqa: E402

DATA = ROOT / "data" / "instruction_rejection_v13"
MIX = DATA / "train_mix.jsonl"
MANIFEST = DATA / "manifest.json"
V11_MIX = ROOT / "data" / "instruction_rejection_v11" / "train_mix.jsonl"
BUILDER = ROOT / "research" / "build_instruction_v13_data.py"
TOTAL = 4717
BASE = 3117
NEW = 1600
PER_FAMILY = 320
FAMILIES = ("json_keys", "max_words", "contains_all", "bullet_count",
            "starts_with")


def norm(text: str) -> str:
    return " ".join((text or "").split()).lower()


def sha256_lf(path: Path) -> str:
    return hashlib.sha256(
        path.read_bytes().replace(b"\r\n", b"\n")).hexdigest()


def main() -> int:
    raw = MIX.read_bytes()
    base_raw = V11_MIX.read_bytes()
    rows = [json.loads(line) for line in raw.decode("utf-8").splitlines()
            if line.strip()]
    base = [json.loads(line) for line in
            base_raw.decode("utf-8").splitlines() if line.strip()]
    errors = []
    if len(rows) != TOTAL:
        errors.append(f"rows {len(rows)} != {TOTAL}")
    if len(base) != BASE:
        errors.append(f"v11 base rows {len(base)} != {BASE}")
    if not raw.startswith(base_raw):
        errors.append("v11 base bytes are not preserved as the file prefix")
    new = [row for row in rows if row.get("source") == "v13_format"]
    if len(new) != NEW:
        errors.append(f"v13 rows {len(new)} != {NEW}")
    families = Counter(row.get("type") for row in new)
    for family in FAMILIES:
        if families[family] != PER_FAMILY:
            errors.append(f"{family} rows {families[family]} != {PER_FAMILY}")
    extra = sorted(set(families) - set(FAMILIES))
    if extra:
        errors.append(f"unexpected v13 families {extra}")
    prompts = [row["messages"][0]["content"] for row in new]
    if len({norm(prompt) for prompt in prompts}) != len(prompts):
        errors.append("duplicate v13 prompts")
    base_prompts = {norm(row["messages"][0]["content"]) for row in base}
    if any(norm(prompt) in base_prompts for prompt in prompts):
        errors.append("v13 prompt exactly matches a v11 base prompt")
    seen_prompts = set()
    for row in new:
        prompt = row["messages"][0]["content"]
        if norm(prompt) in seen_prompts:
            errors.append(f"duplicate v13 prompt: {prompt!r}")
            break
        seen_prompts.add(norm(prompt))
        ok, note = check_reply(
            {"type": row.get("type"), "check": row.get("check") or {}},
            row["messages"][1]["content"])
        if not ok:
            errors.append(f"{row.get('type')} answer fails {note}: {prompt!r}")
            break
    unique_answers = {
        family: len({row["messages"][1]["content"] for row in new
                     if row.get("type") == family})
        for family in FAMILIES
    }
    for family in FAMILIES:
        if unique_answers[family] != PER_FAMILY:
            errors.append(
                f"{family} unique answers {unique_answers[family]} "
                f"!= {PER_FAMILY}")
    manifest = json.loads(MANIFEST.read_text(encoding="utf-8"))
    sha = hashlib.sha256(raw).hexdigest()
    if manifest.get("sha256") != sha:
        errors.append("manifest sha mismatch")
    if manifest.get("total") != TOTAL:
        errors.append("manifest total mismatch")
    if manifest.get("new_rows") != NEW:
        errors.append("manifest new_rows mismatch")
    if manifest.get("base_v11_rows") != BASE:
        errors.append("manifest base_v11_rows mismatch")
    if manifest.get("base_v11_sha256") != hashlib.sha256(base_raw).hexdigest():
        errors.append("manifest base_v11_sha256 mismatch")
    if manifest.get("by_family") != {
            family: PER_FAMILY for family in FAMILIES}:
        errors.append("manifest by_family mismatch")
    if manifest.get("unique_answers_by_family") != unique_answers:
        errors.append("manifest unique_answers_by_family mismatch")
    if manifest.get("unique_entities_by_family") != {
            family: PER_FAMILY for family in FAMILIES}:
        errors.append("manifest unique_entities_by_family mismatch")
    if manifest.get("build_jaccard_limit") != 0.65:
        errors.append("manifest build_jaccard_limit mismatch")
    actual_sources = Counter(row.get("source") for row in rows)
    if manifest.get("by_source") != dict(sorted(actual_sources.items())):
        errors.append("manifest by_source mismatch")
    if manifest.get("builder_sha256") != sha256_lf(BUILDER):
        errors.append("manifest builder_sha256 mismatch")
    print("SUMMARY:", "PASS" if not errors else "FAIL")
    for error in errors:
        print(" -", error)
    print("rows", len(rows), "v13", len(new),
          "families", dict(sorted(families.items())), "sha", sha)
    return 0 if not errors else 1


if __name__ == "__main__":
    raise SystemExit(main())
