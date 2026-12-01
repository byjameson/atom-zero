"""Build a common held-out eval both corpus-v4 and corpus-v5 models can take.

WikiText-103 validation is not in either training corpus (both use the train
split), so it gives a same-split general-text loss for the v4/v5 ablation.
"""
from __future__ import annotations

import hashlib
import json
from pathlib import Path

from tokenizers import Tokenizer

ROOT = Path(__file__).resolve().parents[1]
TOKENIZER = ROOT / "checkpoints/atom-zero-150m-crisis-topup-v1/chat_en_bpe8k.json"
OUT = ROOT / "data/eval_common"
END_ID = 2


def main() -> int:
    from datasets import load_dataset

    tok = Tokenizer.from_file(str(TOKENIZER))
    ds = load_dataset("Salesforce/wikitext", "wikitext-103-raw-v1",
                      split="validation", streaming=True)
    OUT.mkdir(parents=True, exist_ok=True)
    bin_path = OUT / "wikitext103_val.bin"
    tokens = 0
    docs = 0
    with bin_path.open("wb") as handle:
        for row in ds:
            text = str(row.get("text", "")).strip()
            if len(text) < 100:
                continue
            ids = tok.encode(text, add_special_tokens=False).ids
            ids.append(END_ID)
            handle.write(b"".join(int(i).to_bytes(2, "little") for i in ids))
            tokens += len(ids)
            docs += 1
    manifest = {
        "schema": "atomzero.eval.v1",
        "source": "Salesforce/wikitext wikitext-103-raw-v1 validation",
        "tokenizer": TOKENIZER.name,
        "vocab": tok.get_vocab_size(),
        "end_token": END_ID,
        "dtype": "uint16-le",
        "docs": docs,
        "tokens": tokens,
        "bytes": bin_path.stat().st_size,
        "sha256": hashlib.sha256(bin_path.read_bytes()).hexdigest(),
    }
    (OUT / "manifest.json").write_text(
        json.dumps(manifest, indent=2, sort_keys=True) + "\n",
        encoding="utf-8")
    print(json.dumps(manifest, indent=2, sort_keys=True))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
