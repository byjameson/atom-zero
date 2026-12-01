"""Top up corpus v5 to 1.5B tokens from the next unseen FineWeb-Edu docs.

The v5 build exhausts wikitext/math/dolly before their quotas, so it lands
around 1.475B. This appends natural text (FineWeb-Edu) until the target.

Skip logic: the builder's in-memory SHA-1 set is gone, so replay the same
clean -> quality_ok -> SHA-1 pipeline and skip by **accepted document count**
(manifest ``sources.<source>.docs`` plus a safety margin), not by unfiltered
tokens. Only then tokenize and append.
"""
from __future__ import annotations

import argparse
import hashlib
import json
from pathlib import Path

from tokenizers import Tokenizer

from research.make_corpus_v5 import END_ID, clean, quality_ok, stream

ROOT = Path(__file__).resolve().parents[1]
TOKENIZER = ROOT / "data/chat_en_bpe8k.json"
DEFAULT_MARGIN = 1024


def skip_docs_for(manifest: dict, source: str, margin: int) -> int:
    """Accepted docs already consumed from the stream, plus a safety margin.

    ``stream_docs`` tracks every accepted document seen (including any skipped
    for duplicate safety); it falls back to archived ``docs`` for manifests
    written before top-up support.
    """
    entry = (manifest.get("sources", {}).get(source, {}) or {})
    count = int(entry.get("stream_docs", entry.get("docs", 0)) or 0)
    return count + max(0, margin)


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--corpus", default="data/scratch_corpus_v5/tokens.bin")
    parser.add_argument("--manifest",
                        default="data/scratch_corpus_v5/manifest.json")
    parser.add_argument("--target", type=int, default=1_500_000_000)
    parser.add_argument("--source", default="fineweb_edu")
    parser.add_argument("--skip-docs", type=int, default=-1,
                        help="-1 = manifest docs + margin")
    parser.add_argument("--skip-margin", type=int, default=DEFAULT_MARGIN)
    parser.add_argument("--min-chars", type=int, default=200)
    parser.add_argument("--tokenizer", default=str(TOKENIZER))
    args = parser.parse_args()

    corpus = ROOT / args.corpus
    manifest_path = ROOT / args.manifest
    if not corpus.exists() or not manifest_path.exists():
        raise SystemExit("corpus/manifest missing")
    if corpus.stat().st_size % 2:
        raise SystemExit("tokens.bin is not uint16-aligned")
    manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    existing = corpus.stat().st_size // 2
    need = args.target - existing
    if need <= 0:
        print(json.dumps({"already": existing, "target": args.target}))
        return 0
    skip_docs = (args.skip_docs if args.skip_docs >= 0
                 else skip_docs_for(manifest, args.source, args.skip_margin))

    tok = Tokenizer.from_file(args.tokenizer)
    accepted = 0
    filtered = 0
    written = 0
    docs = 0
    seen: set[str] = set()
    with corpus.open("ab") as handle:
        for text in stream(args.source):
            text = clean(text)
            if not quality_ok(text, args.min_chars):
                filtered += 1
                continue
            digest = hashlib.sha1(
                text.encode("utf-8", "ignore")).hexdigest()
            if digest in seen:
                continue
            seen.add(digest)
            accepted += 1
            if accepted <= skip_docs:
                continue
            ids = tok.encode(text, add_special_tokens=False).ids
            ids.append(END_ID)
            handle.write(b"".join(int(i).to_bytes(2, "little") for i in ids))
            written += len(ids)
            docs += 1
            if written and written % 5_000_000 < len(ids):
                print(json.dumps({"topup_tokens": written,
                                  "total": existing + written}), flush=True)
            if written >= need:
                break
    total = existing + written
    manifest["tokens"] = total
    manifest["bytes"] = corpus.stat().st_size
    manifest["target_tokens"] = args.target
    source = manifest.setdefault("sources", {}).setdefault(args.source, {})
    source["tokens"] = int(source.get("tokens", 0)) + written
    source["docs"] = int(source.get("docs", 0)) + docs
    source["filtered"] = int(source.get("filtered", 0)) + filtered
    source["stream_docs"] = int(accepted)
    manifest["topup"] = {
        "source": args.source,
        "skip_docs": skip_docs,
        "skip_margin": args.skip_margin,
        "skipped_accepted": accepted - docs,
        "tokens": written,
        "docs": docs,
        "filtered": filtered,
        "dedup": "sha1-within-topup; margin covers prior duplicate docs",
    }
    digest = hashlib.sha256()
    with corpus.open("rb") as handle:
        for chunk in iter(lambda: handle.read(8 * 1024 * 1024), b""):
            digest.update(chunk)
    manifest["sha256"] = digest.hexdigest()
    manifest_path.write_text(
        json.dumps(manifest, indent=2, sort_keys=True) + "\n",
        encoding="utf-8")
    print(json.dumps({"tokens": total, "bytes": manifest["bytes"],
                      "written": written, "docs": docs,
                      "skip_docs": skip_docs}, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
