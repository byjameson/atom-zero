"""Sample text from a from-scratch dense checkpoint."""
from __future__ import annotations

import argparse
import json
from pathlib import Path

import torch
from tokenizers import Tokenizer

from atomzero.transformer import TransformerLM

ROOT = Path(__file__).resolve().parents[1]


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--checkpoint", required=True)
    parser.add_argument("--tokenizer",
                        default="checkpoints/atom-zero-63m-2.6.0-dolly-v4/chat_en_bpe8k.json")
    parser.add_argument("--prompt", default="Once upon a time")
    parser.add_argument("--tokens", type=int, default=80)
    parser.add_argument("--temperature", type=float, default=0.8)
    args = parser.parse_args()

    tok = Tokenizer.from_file(str(ROOT / args.tokenizer))
    ckpt = torch.load(ROOT / args.checkpoint, map_location="cpu",
                      weights_only=False)
    cfg = ckpt["config"]
    model = TransformerLM(cfg["vocab"], cfg["dim"], cfg["layers"],
                          cfg["heads"], cfg["ff"], max_seq=cfg["max_seq"])
    model.load_state_dict(ckpt["state"])
    model.eval()
    ids = tok.encode(args.prompt, add_special_tokens=False).ids
    out = list(ids)
    with torch.no_grad():
        for _ in range(args.tokens):
            x = torch.tensor([out[-cfg["max_seq"]:]])
            pos = torch.arange(x.shape[1])
            h = model.tok(x) + model.pos(pos)[None, :, :]
            mask = torch.triu(torch.full((x.shape[1], x.shape[1]),
                                         float("-inf")), 1)
            for block in model.blocks:
                h = block(h, mask)
            logits = model.head(model.ln(h))[0, -1]
            if args.temperature <= 0:
                nxt = int(torch.argmax(logits))
            else:
                probs = torch.softmax(logits / args.temperature, dim=-1)
                nxt = int(torch.multinomial(probs, 1))
            out.append(nxt)
            if nxt == 2:
                break
    print(json.dumps({"step": ckpt.get("step"), "params_m": round(
        sum(p.numel() for p in model.parameters()) / 1e6, 1),
        "prompt": args.prompt,
        "text": tok.decode(out, skip_special_tokens=True)}, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
