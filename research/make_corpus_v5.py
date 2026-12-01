"""Build a cleaner, more balanced corpus v5 (natural text first).

Compared with corpus v4, this builder:
- makes FineWeb-Edu + Wikipedia ~60% of the mix,
- caps code and synthetic dialogue,
- applies a light English/repetition/length filter,
- keeps exact SHA-1 dedup.

Usage:
  python research/make_corpus_v5.py --target-tokens 1500000000 \
    --out data/scratch_corpus_v5
"""
from __future__ import annotations

import argparse
import hashlib
import json
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
TOKENIZER = ROOT / "checkpoints/atom-zero-150m-crisis-topup-v1/chat_en_bpe8k.json"
END_ID = 2
WORD_RE = re.compile(r"[A-Za-z][A-Za-z']+")


def clean(text: str) -> str:
    text = str(text or "").replace("\r\n", "\n").replace("\r", "\n")
    return "\n".join(line.rstrip() for line in text.split("\n")).strip("\n")


def quality_ok(text: str, min_chars: int) -> bool:
    if len(text) < min_chars or len(text) > 200_000:
        return False
    ascii_ratio = sum(ord(c) < 128 for c in text) / max(len(text), 1)
    if ascii_ratio < 0.90:
        return False
    words = WORD_RE.findall(text.lower())
    if len(words) < 30:
        return False
    if len(set(words)) / len(words) < 0.25:
        return False
    if text.count("http") > max(3, len(text) // 5000):
        return False
    return True


def messages_text(messages) -> str:
    parts = []
    for item in messages or []:
        if not isinstance(item, dict):
            continue
        role = str(item.get("role", "")).strip()
        content = clean(item.get("content", ""))
        if role in {"user", "assistant"} and content:
            parts.append(f"<|{role}|> {content}")
    return " ".join(parts)


def stream(source: str):
    from datasets import load_dataset

    if source == "fineweb_edu":
        ds = load_dataset("HuggingFaceFW/fineweb-edu", name="sample-10BT",
                          split="train", streaming=True)
        for row in ds:
            yield clean(row.get("text", ""))
    elif source == "wikitext":
        ds = load_dataset("Salesforce/wikitext", "wikitext-103-raw-v1",
                          split="train", streaming=True)
        for row in ds:
            yield clean(row.get("text", ""))
    elif source == "code":
        ds = load_dataset("codeparrot/codeparrot-clean", split="train",
                          streaming=True)
        for row in ds:
            yield clean(row.get("content", ""))
    elif source == "math":
        ds = load_dataset("meta-math/MetaMathQA", split="train",
                          streaming=True)
        for row in ds:
            query = clean(row.get("query", ""))
            answer = clean(row.get("response", ""))
            if query and answer:
                yield f"<|user|> {query} <|assistant|> {answer}"
    elif source == "smoltalk":
        ds = load_dataset("HuggingFaceTB/smoltalk", "all", split="train",
                          streaming=True)
        for row in ds:
            yield messages_text(row.get("messages", []))
    elif source == "ultrachat":
        ds = load_dataset("HuggingFaceH4/ultrachat_200k", split="train_sft",
                          streaming=True)
        for row in ds:
            yield messages_text(row.get("messages", []))
    elif source == "dolly":
        ds = load_dataset("databricks/databricks-dolly-15k", split="train",
                          streaming=True)
        for row in ds:
            context = clean(row.get("context", ""))
            prompt = clean(row.get("instruction", ""))
            answer = clean(row.get("response", ""))
            text = f"<|user|> {prompt}"
            if context:
                text += f" Context: {context}"
            yield text + f" <|assistant|> {answer}"
    else:
        raise SystemExit(f"unknown source: {source}")


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", default="data/scratch_corpus_v5")
    parser.add_argument("--target-tokens", type=int, default=1_500_000_000)
    parser.add_argument("--sources", default=(
        "fineweb_edu,wikitext,code,math,smoltalk,ultrachat,dolly"))
    parser.add_argument("--quotas", default=(
        "fineweb_edu=745000000,wikitext=150000000,code=250000000,"
        "math=100000000,smoltalk=150000000,ultrachat=100000000,"
        "dolly=5000000"))
    parser.add_argument("--min-chars", type=int, default=200)
    parser.add_argument("--tokenizer", default=str(TOKENIZER))
    args = parser.parse_args()
    quotas = {}
    for item in args.quotas.split(","):
        if "=" in item:
            name, value = item.split("=", 1)
            quotas[name.strip()] = int(value)
    sources = [s.strip() for s in args.sources.split(",") if s.strip()]

    from tokenizers import Tokenizer

    tok = Tokenizer.from_file(args.tokenizer)
    out = ROOT / args.out
    out.mkdir(parents=True, exist_ok=True)
    bin_path = out / "tokens.bin"
    seen: set[str] = set()
    stats = {s: {"docs": 0, "tokens": 0, "dup": 0, "filtered": 0}
             for s in sources}
    total = 0
    with bin_path.open("wb") as handle:
        for source in sources:
            if total >= args.target_tokens:
                break
            limit = quotas.get(source, args.target_tokens)
            source_tokens = 0
            print(f"[v5] streaming {source} cap={limit:,}", flush=True)
            try:
                for text in stream(source):
                    if total >= args.target_tokens or source_tokens >= limit:
                        break
                    if not quality_ok(text, args.min_chars):
                        stats[source]["filtered"] += 1
                        continue
                    digest = hashlib.sha1(
                        text.encode("utf-8", "ignore")).hexdigest()
                    if digest in seen:
                        stats[source]["dup"] += 1
                        continue
                    seen.add(digest)
                    ids = tok.encode(text, add_special_tokens=False).ids
                    ids.append(END_ID)
                    handle.write(b"".join(
                        int(i).to_bytes(2, "little") for i in ids))
                    stats[source]["docs"] += 1
                    stats[source]["tokens"] += len(ids)
                    source_tokens += len(ids)
                    total += len(ids)
                    if total and total % 5_000_000 < len(ids):
                        print(f"[v5] {total:,} tokens", flush=True)
            except Exception as exc:
                print(f"[v5] {source} stopped: {type(exc).__name__}: "
                      f"{str(exc)[:160]}", flush=True)

    manifest = {
        "schema": "atomzero.pretrain.v1",
        "tokenizer": Path(args.tokenizer).name,
        "vocab": tok.get_vocab_size(),
        "end_token": END_ID,
        "dtype": "uint16-le",
        "target_tokens": args.target_tokens,
        "tokens": total,
        "bytes": bin_path.stat().st_size,
        "sources": stats,
        "filters": {
            "min_chars": args.min_chars,
            "ascii_ratio_min": 0.90,
            "unique_word_ratio_min": 0.25,
            "exact_sha1_dedup": True,
        },
        "license_note": "source datasets keep their own licences; see NOTICE",
    }
    (out / "manifest.json").write_text(
        json.dumps(manifest, indent=2, sort_keys=True) + "\n",
        encoding="utf-8")
    print(json.dumps(manifest, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
