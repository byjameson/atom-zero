"""Train and save a sentence-level JEPA on this repository's docs.

The saved checkpoint (with metadata) is what a future product branch would
load through ``atomzero.jepa.load_jepa``.

    python research/train_jepa_docs.py --steps 2000
"""
from __future__ import annotations

import argparse
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "src"))

import torch  # noqa: E402
import torch.nn.functional as F  # noqa: E402
from tokenizers import Tokenizer  # noqa: E402

from atomzero.jepa import save_jepa, sigreg  # noqa: E402
from research.jepa_text_probe import (  # noqa: E402
    MAX_TOKENS, SentenceJEPA, load_documents, padded_batch, sample_windows)


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--steps", type=int, default=2000)
    parser.add_argument("--batch", type=int, default=32)
    parser.add_argument("--window", type=int, default=8)
    parser.add_argument("--dim", type=int, default=64)
    parser.add_argument("--heads", type=int, default=4)
    parser.add_argument("--slots", type=int, default=2)
    parser.add_argument("--limit-docs", type=int, default=300)
    parser.add_argument("--lr", type=float, default=1e-3)
    parser.add_argument("--seed", type=int, default=0)
    parser.add_argument("--out", default="models/jepa_docs.pt")
    args = parser.parse_args(argv)

    torch.manual_seed(args.seed)
    tokenizer = Tokenizer.from_file(str(ROOT / "data/chat_en_bpe8k.json"))
    documents = load_documents(tokenizer, limit_docs=args.limit_docs)
    if len(documents) < 4:
        raise SystemExit("not enough documents to train")
    vocab = tokenizer.get_vocab_size()
    device = torch.device("cuda" if torch.cuda.is_available() else "cpu")
    generator = torch.Generator().manual_seed(args.seed)
    model = SentenceJEPA(vocab, args.dim, args.heads, args.dim * 4,
                         slots=args.slots).to(device)
    optimizer = torch.optim.AdamW(model.parameters(), lr=args.lr)
    last = None
    for step in range(args.steps):
        windows = sample_windows(documents, args.batch, args.window, generator)
        tokens, mask = (value.to(device) for value in padded_batch(windows))
        latents, predicted, _bag = model(tokens, mask)
        loss = (F.mse_loss(predicted[:, :-1], latents[:, 1:].detach())
                + 0.1 * sigreg(latents.reshape(-1, args.dim)))
        optimizer.zero_grad()
        loss.backward()
        optimizer.step()
        last = float(loss.detach())
        if step % 500 == 0:
            print(f"step {step:4d} loss {last:.4f}", flush=True)
    metadata = {
        "kind": "sentence_jepa",
        "corpus": "docs/*.md",
        "documents": len(documents),
        "vocab": vocab,
        "dim": args.dim,
        "heads": args.heads,
        "slots": args.slots,
        "window": args.window,
        "max_tokens": MAX_TOKENS,
        "steps": args.steps,
        "seed": args.seed,
        "final_loss": round(last, 4),
        "tokenizer": "data/chat_en_bpe8k.json",
    }
    path = save_jepa(ROOT / args.out, model.cpu(), metadata)
    print(f"saved {path} ({metadata['documents']} documents, "
          f"loss {metadata['final_loss']})")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
