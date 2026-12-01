"""Build a uint16 pretraining corpus with Atom Zero's 8k BPE.

Sources are streamed from the Hugging Face datasets cache/network, cleaned,
deduplicated by a content hash, tokenized and concatenated with ``<|end|>``.
The output is a raw little-endian uint16 ``.bin`` plus a content-free manifest.

Usage:
  python research/make_chat_corpus_scaled.py --target-tokens 200000000 \
    --out data/scratch_corpus_v1
  # smoke:
  python research/make_chat_corpus_scaled.py --target-tokens 200000 \
    --sources tiny_stories --out data/scratch_smoke
"""
from __future__ import annotations

import argparse
import hashlib
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
TOKENIZER = ROOT / "checkpoints/atom-zero-150m-crisis-topup-v1/chat_en_bpe8k.json"
END_ID = 2  # <|end|>


def clean(text: str) -> str:
    """Normalize line endings and trailing spaces, keep newlines/indentation."""
    text = str(text or "").replace("\r\n", "\n").replace("\r", "\n")
    lines = [line.rstrip() for line in text.split("\n")]
    return "\n".join(lines).strip("\n")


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

    if source == "tiny_stories":
        ds = load_dataset("roneneldan/TinyStories", split="train",
                          streaming=True)
        for row in ds:
            yield clean(row.get("text", ""))
    elif source == "wikitext":
        ds = load_dataset("Salesforce/wikitext", "wikitext-103-raw-v1",
                          split="train", streaming=True)
        for row in ds:
            yield clean(row.get("text", ""))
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
            text += f" <|assistant|> {answer}"
            yield text
    elif source == "ultrachat":
        ds = load_dataset("HuggingFaceH4/ultrachat_200k", split="train_sft",
                          streaming=True)
        for row in ds:
            yield messages_text(row.get("messages", []))
    elif source == "smoltalk":
        ds = load_dataset("HuggingFaceTB/smoltalk", "all", split="train",
                          streaming=True)
        for row in ds:
            yield messages_text(row.get("messages", []))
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
    else:
        raise SystemExit(f"unknown source: {source}")


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", default="data/scratch_corpus_v1")
    parser.add_argument("--sources", default="tiny_stories,wikitext,dolly,ultrachat")
    parser.add_argument("--target-tokens", type=int, default=200_000_000)
    parser.add_argument("--quotas", default="",
                        help="per-source caps, e.g. "
                             "tiny_stories=80000000,wikitext=50000000")
    parser.add_argument("--min-chars", type=int, default=40)
    parser.add_argument("--max-chars", type=int, default=200_000)
    parser.add_argument("--tokenizer", default=str(TOKENIZER))
    args = parser.parse_args()
    quotas = {}
    for item in args.quotas.split(","):
        if "=" in item:
            name, value = item.split("=", 1)
            quotas[name.strip()] = int(value)

    from tokenizers import Tokenizer

    tok = Tokenizer.from_file(args.tokenizer)
    out = ROOT / args.out
    out.mkdir(parents=True, exist_ok=True)
    bin_path = out / "tokens.bin"
    seen: set[str] = set()
    sources = [s.strip() for s in args.sources.split(",") if s.strip()]
    stats = {source: {"docs": 0, "tokens": 0, "dup": 0, "short": 0}
             for source in sources}
    total = 0
    with bin_path.open("wb") as handle:
        for source in sources:
            if total >= args.target_tokens:
                break
            source_limit = quotas.get(source, args.target_tokens)
            source_tokens = 0
            print(f"[corpus] streaming {source} cap={source_limit:,}",
                  flush=True)
            try:
                for text in stream(source):
                    if (total >= args.target_tokens
                            or source_tokens >= source_limit):
                        break
                    if len(text) < args.min_chars or len(text) > args.max_chars:
                        stats[source]["short"] += 1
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
                        print(f"[corpus] {total:,} tokens", flush=True)
            except Exception as exc:
                print(f"[corpus] {source} stopped: {type(exc).__name__}: "
                      f"{str(exc)[:160]}", flush=True)

    manifest = {
        "schema": "atomzero.pretrain.v1",
        "tokenizer": Path(args.tokenizer).name,
        "vocab": tok.get_vocab_size(),
        "end_token": END_ID,
        "dtype": "uint16-le",
        "target_tokens": args.target_tokens,
        "tokens": total,
        "sources": stats,
        "bytes": bin_path.stat().st_size,
        "license_note": "source datasets keep their own licences; see NOTICE",
    }
    (out / "manifest.json").write_text(
        json.dumps(manifest, indent=2, sort_keys=True) + "\n",
        encoding="utf-8")
    print(json.dumps(manifest, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
