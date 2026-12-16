"""Small JEPA probe: learn a latent transition on a toy state machine.

    python research/jepa_probe.py --steps 400 --json

The task is a permutation over 8 states, s -> (3 s + 1) % 8. Each step is a
block of 3 token vectors. A StepEncoder pools each block into K latents and a
LatentPredictor must forecast the next block's latents from the previous ones
(JEPA loss) while SIGReg keeps the latents isotropic. The probe reports
nearest-target accuracy for the learned predictor and for an identity
baseline, plus the spread of the target latents (collapse check).

It runs on the local RTX 3050 in seconds and does not write a checkpoint.
"""
from __future__ import annotations

import argparse
import json
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

import torch  # noqa: E402

from atomzero.jepa import (  # noqa: E402
    LatentPredictor, StepEncoder, jepa_loss, sigreg)

STATES = 8
TOKENS_PER_STEP = 3


def transition(states):
    return (3 * states + 1) % STATES


def make_sequences(batch, steps, generator=None):
    states = torch.randint(0, STATES, (batch, 1), generator=generator)
    sequence = [states]
    for _ in range(steps):
        sequence.append(transition(sequence[-1]))
    return torch.cat(sequence, dim=1)


def encode_steps(encoder, embedding, states):
    batch, length = states.shape
    tokens = embedding(states)
    tokens = tokens.unsqueeze(2).expand(-1, -1, TOKENS_PER_STEP, -1)
    flat = tokens.reshape(batch * length, TOKENS_PER_STEP, -1)
    latents = encoder(flat)
    return latents.reshape(batch, length, latents.shape[1], latents.shape[2])


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--steps", type=int, default=400)
    parser.add_argument("--batch", type=int, default=32)
    parser.add_argument("--depth", type=int, default=4)
    parser.add_argument("--dim", type=int, default=64)
    parser.add_argument("--slots", type=int, default=2)
    parser.add_argument("--lr", type=float, default=3e-3)
    parser.add_argument("--seed", type=int, default=0)
    parser.add_argument("--json", action="store_true")
    args = parser.parse_args(argv)

    torch.manual_seed(args.seed)
    device = torch.device("cuda" if torch.cuda.is_available() else "cpu")
    embedding = torch.nn.Embedding(STATES, args.dim).to(device)
    encoder = StepEncoder(args.dim, slots=args.slots).to(device)
    predictor = LatentPredictor(args.dim, slots=args.slots).to(device)
    parameters = (list(embedding.parameters()) + list(encoder.parameters())
                  + list(predictor.parameters()))
    optimizer = torch.optim.AdamW(parameters, lr=args.lr, weight_decay=0.01)
    generator = torch.Generator().manual_seed(args.seed)

    started = time.time()
    last_loss = None
    for step in range(args.steps):
        states = make_sequences(args.batch, args.depth, generator).to(device)
        latents = encode_steps(encoder, embedding, states)
        prediction = predictor(latents[:, :-1])
        loss = (jepa_loss(prediction, latents[:, 1:])
                + 0.1 * sigreg(latents.reshape(-1, args.dim))
                + 0.1 * sigreg(prediction.reshape(-1, args.dim)))
        optimizer.zero_grad()
        loss.backward()
        optimizer.step()
        last_loss = float(loss.detach())
        if step % 100 == 0:
            print(f"step {step:4d} loss {last_loss:.4f}", flush=True)
    elapsed = time.time() - started

    with torch.no_grad():
        state_ids = torch.arange(STATES, device=device)
        targets = encode_steps(
            encoder, embedding, state_ids.unsqueeze(0))[0]
        states = make_sequences(256, args.depth, generator).to(device)
        latents = encode_steps(encoder, embedding, states)
        prediction = predictor(latents[:, :-1])
        truth = states[:, 1:]

        def accuracy(predicted):
            flat = predicted.reshape(
                -1, predicted.shape[-2], predicted.shape[-1])
            distances = ((flat.unsqueeze(1) - targets.unsqueeze(0)) ** 2).sum(
                dim=-1)
            nearest = distances.mean(dim=-1).argmin(dim=-1)
            return float((nearest == truth.reshape(-1)).float().mean())

        jepa_accuracy = accuracy(prediction)
        identity_accuracy = accuracy(latents[:, :-1])
        target_std = float(targets.reshape(STATES, -1).std(dim=0).mean())

    summary = {
        "device": str(device),
        "steps": args.steps,
        "final_loss": round(last_loss, 4),
        "jepa_accuracy": round(jepa_accuracy, 4),
        "identity_accuracy": round(identity_accuracy, 4),
        "target_std": round(target_std, 4),
        "seconds": round(elapsed, 2),
    }
    print(json.dumps(summary, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
