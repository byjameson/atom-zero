"""Build the paired 4.7 repair-mix arms (R100 vs R48).

Both arms use the same 20,425 usable base rows in their original order and
exactly 1,812 add-on rows, so a fixed training seed draws the same list
indices in both arms. R100 is the 4.6-style all-repair add-on. R48 mirrors the
v2 add-on composition: 954 canonical MBPP rows (732 originals + 222
deterministic repeats) and 858 true repair rows (658 originals + 200 repeats).

Usable means the trainer's own encode() leaves at least one non-masked answer
token within 512 positions.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import random
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
BASE = ROOT / "data" / "code_sft_v2_20k" / "train.jsonl"
V2_ADDON = ROOT / "data" / "repair_sft" / "train.jsonl"
V3_ADDON = ROOT / "data" / "repair_sft_v3" / "train.jsonl"
OUT = ROOT / "data" / "repair_mix_v4"
SEQ = 512


def load_jsonl(path: Path) -> list[dict]:
    rows = []
    for line in path.open(encoding="utf-8"):
        if line.strip():
            rows.append(json.loads(line))
    return rows


def messages_for(row: dict) -> list[dict] | None:
    if "messages" in row:
        messages = row["messages"]
    elif "user" in row and "assistant" in row:
        messages = [{"role": "user", "content": row["user"]},
                    {"role": "assistant", "content": row["assistant"]}]
    elif "instruction" in row and "response" in row:
        messages = [{"role": "user", "content": row["instruction"]},
                    {"role": "assistant", "content": row["response"]}]
    else:
        return None
    if not messages or messages[-1].get("role") != "assistant":
        return None
    return messages


def encode(tokenizer, messages: list[dict], seq: int) -> tuple[list[int], list[int]]:
    prompt = tokenizer.apply_chat_template(
        messages[:-1], tokenize=False, add_generation_prompt=True)
    answer = messages[-1]["content"]
    if tokenizer.eos_token:
        answer = answer + tokenizer.eos_token
    prompt_ids = tokenizer(prompt, add_special_tokens=False)["input_ids"]
    answer_ids = tokenizer(answer, add_special_tokens=False)["input_ids"]
    ids = (prompt_ids + answer_ids)[:seq]
    labels = ([-100] * len(prompt_ids) + answer_ids)[:seq]
    if not any(label != -100 for label in labels):
        return [], []
    return ids, labels


def tokenizer_for(base: str):
    from transformers import AutoTokenizer

    tokenizer = AutoTokenizer.from_pretrained(base, trust_remote_code=True)
    if not getattr(tokenizer, "chat_template", None):
        from huggingface_hub import hf_hub_download

        local = Path(base) / "chat_template.jinja"
        template = (local if local.is_file()
                    else Path(hf_hub_download(base, "chat_template.jinja")))
        tokenizer.chat_template = template.read_text(encoding="utf-8")
    if tokenizer.pad_token_id is None:
        tokenizer.pad_token = tokenizer.eos_token
    return tokenizer


def usable(rows: list[dict], tokenizer) -> tuple[list[dict], list[dict]]:
    kept, dropped = [], []
    for row in rows:
        messages = messages_for(row)
        if messages is None:
            dropped.append(row)
            continue
        ids, _ = encode(tokenizer, messages, SEQ)
        (kept if ids else dropped).append(row)
    return kept, dropped


def stable_key(row: dict) -> str:
    payload = json.dumps(row, sort_keys=True, ensure_ascii=False)
    return hashlib.sha256(payload.encode("utf-8")).hexdigest()


def write_jsonl(path: Path, rows: list[dict]) -> dict:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", encoding="utf-8", newline="\n") as handle:
        for row in rows:
            handle.write(json.dumps(row, ensure_ascii=False) + "\n")
    digest = hashlib.sha256(path.read_bytes()).hexdigest()
    return {"path": str(path.relative_to(ROOT)), "rows": len(rows),
            "sha256": digest}


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--base", default="byjameson/atom-zero-1.5b")
    parser.add_argument("--out", default=str(OUT))
    args = parser.parse_args()
    tokenizer = tokenizer_for(args.base)

    base_raw = load_jsonl(BASE)
    v2_raw = load_jsonl(V2_ADDON)
    v3_raw = load_jsonl(V3_ADDON)
    base, base_drop = usable(base_raw, tokenizer)
    v2, v2_drop = usable(v2_raw, tokenizer)
    v3, v3_drop = usable(v3_raw, tokenizer)

    v2_canonical = [row for row in v2 if not row.get("mutation")]
    v2_repair = [row for row in v2 if row.get("mutation")]
    v3_repair = [row for row in v3 if row.get("mutation")]
    if len(v2_canonical) < 954 - 222:
        raise SystemExit(f"not enough v2 canonical rows: {len(v2_canonical)}")
    if len(v2_repair) < 858 - 200:
        raise SystemExit(f"not enough v2 repair rows: {len(v2_repair)}")
    if len(v3_repair) != len(v3):
        raise SystemExit(f"v3 has non-repair rows: {len(v3) - len(v3_repair)}")

    rng = random.Random(137)
    canonical_repeats = [v2_canonical[i] for i in
                         rng.sample(range(len(v2_canonical)), 222)]
    repair_repeats = [v2_repair[i] for i in
                      rng.sample(range(len(v2_repair)), 200)]
    addon48 = v2_canonical + canonical_repeats + v2_repair + repair_repeats
    addon48.sort(key=stable_key)
    addon100 = list(v3_repair)
    addon100.sort(key=stable_key)
    if len(addon48) != 1812 or len(addon100) != 1812:
        raise SystemExit(f"add-on sizes {len(addon48)} {len(addon100)}")
    if len(base) != 20425:
        raise SystemExit(f"base usable {len(base)}")
    r100 = base + addon100
    r48 = base + addon48
    if len(r100) != 22237 or len(r48) != 22237:
        raise SystemExit(f"arm sizes {len(r100)} {len(r48)}")
    for left, right in zip(base, base):
        pass
    if [stable_key(row) for row in r100[:len(base)]] != [
            stable_key(row) for row in r48[:len(base)]]:
        raise SystemExit("base blocks differ")

    out = Path(args.out)
    out.mkdir(parents=True, exist_ok=True)
    manifest = {
        "recipe": "base-first, add-on sorted by sha256(row json)",
        "source": {"base": str(BASE.relative_to(ROOT)),
                   "v2_addon": str(V2_ADDON.relative_to(ROOT)),
                   "v3_addon": str(V3_ADDON.relative_to(ROOT))},
        "usable": {"base": len(base), "v2_addon": len(v2),
                   "v2_canonical": len(v2_canonical),
                   "v2_repair": len(v2_repair), "v3_repair": len(v3_repair)},
        "dropped": {"base": len(base_drop), "v2_addon": len(v2_drop),
                    "v3_addon": len(v3_drop)},
        "repeats": {"canonical": 222, "repair": 200,
                    "rng_seed": 137},
        "arms": {},
    }
    for name, rows in (("r100", r100), ("r48", r48)):
        manifest["arms"][name] = write_jsonl(out / f"{name}.jsonl", rows)
    manifest["arms"]["r100"]["addon_repair"] = len(addon100)
    manifest["arms"]["r48"]["addon_canonical"] = (
        len(v2_canonical) + len(canonical_repeats))
    manifest["arms"]["r48"]["addon_repair"] = (
        len(v2_repair) + len(repair_repeats))
    (out / "manifest.json").write_text(
        json.dumps(manifest, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(manifest, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
