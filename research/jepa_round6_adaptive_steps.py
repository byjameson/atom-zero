"""Round6: recurrent Step-JEPA for latent instruction execution on text traces.

Task: a closed symbolic instruction-execution benchmark on a 32-state ring.
Each trace has ``start S`` followed by ``step t add/times A`` instructions and
a final ``query`` token. Intermediate states and the final answer are never in
the prompt; the label is the state after executing all instructions.

Models compare equal-budget systems on the same traces:
  * ``asjepa``: recurrent step-latent predictor with a JEPA objective (MSE to an
    EMA target encoder of the true state sentence), SIGReg, and dense state
    readout at every valid step. Inference rolls out the latent state step by
    step from the start sentence; the answer is read at the true prompt length.
  * ``recce``: identical architecture/readout trained with only the dense state
    cross-entropy (no JEPA latent target, no SIGReg; objective ablation).
  * ``tokenlm``: causal transformer over the flattened prompt tokens with a
    readout at the query token (architecture baseline).

Run a training/eval job:
    python research/jepa_round6_adaptive_steps.py --model asjepa --seed 0 \
        --steps 1500 --out artifacts/run_asjepa_s0.json

Freeze the eval suite (before any training run):
    python research/jepa_round6_adaptive_steps.py --freeze-eval \
        --out artifacts/eval_frozen.json
"""
from __future__ import annotations

import argparse
import hashlib
import json
import math
import random
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

import torch  # noqa: E402
import torch.nn as nn  # noqa: E402
import torch.nn.functional as F  # noqa: E402

from atomzero.jepa import (  # noqa: E402
    StepEncoder, collapse_metrics, ema_update, sigreg)
from atomzero.transformer import Block  # noqa: E402

STATES = 32
PAD = 0
START = 1
STEP = 2
ADD = 3
TIMES = 4
QUERY = 5
STATE = 6
NUM_BASE = 7
VOCAB = NUM_BASE + STATES  # 39
MAX_SENT_TOKENS = 3
EVAL_SEED = 20261221
EVAL_DEPTHS = (4, 6, 8, 12, 16, 24, 32)
EVAL_SAMPLES = 512


def encode_start(values):
    ids = torch.zeros(len(values), MAX_SENT_TOKENS, dtype=torch.long)
    mask = torch.zeros(len(values), MAX_SENT_TOKENS, dtype=torch.float32)
    nums = torch.tensor(values, dtype=torch.long)
    ids[:, 0], ids[:, 1] = START, NUM_BASE + nums
    mask[:, :2] = 1.0
    return ids, mask


def encode_instructions(ops, amounts):
    # ops/amounts: list (batch, T)
    batch, steps = len(ops), len(ops[0])
    ids = torch.zeros(batch, steps, MAX_SENT_TOKENS, dtype=torch.long)
    mask = torch.zeros(batch, steps, MAX_SENT_TOKENS, dtype=torch.float32)
    for b in range(batch):
        for t in range(steps):
            ids[b, t, 0] = STEP
            ids[b, t, 1] = ADD if ops[b][t] == "add" else TIMES
            ids[b, t, 2] = NUM_BASE + amounts[b][t]
            mask[b, t, 0] = 1.0
    return ids, mask


def encode_state(values):
    # values: (batch, T) state numbers after each step
    batch, steps = values.shape
    ids = torch.zeros(batch, steps, MAX_SENT_TOKENS, dtype=torch.long)
    mask = torch.zeros(batch, steps, MAX_SENT_TOKENS, dtype=torch.float32)
    ids[:, :, 0] = STATE
    ids[:, :, 1] = NUM_BASE + values
    mask[:, :, :2] = 1.0
    return ids, mask


def apply_ops(start, ops, amounts):
    value = int(start)
    out = []
    for op, amount in zip(ops, amounts):
        value = (value + amount) % STATES if op == "add" else (
            value * amount) % STATES
        out.append(value)
    return out


def sample_depth(rng, depths):
    if isinstance(depths, int):
        return depths
    return rng.choice(list(depths))


def make_batch(rng, batch, depth_spec):
    starts, ops, amounts, depths = [], [], [], []
    for _ in range(batch):
        depth = sample_depth(rng, depth_spec)
        starts.append(rng.randrange(STATES))
        op_row = ["add" if rng.random() < 0.5 else "times"
                  for _ in range(depth)]
        amount_row = [rng.randrange(2, 10) for _ in range(depth)]
        ops.append(op_row)
        amounts.append(amount_row)
        depths.append(depth)
    max_depth = max(depths)
    # Pad variable-depth rows with masked instructions.
    for b in range(batch):
        while len(ops[b]) < max_depth:
            ops[b].append("add")
            amounts[b].append(2)
    states_after = []
    for b in range(batch):
        values = apply_ops(starts[b], ops[b], amounts[b])
        states_after.append(values)
    start_ids, start_mask = encode_start(starts)
    inst_ids, inst_mask = encode_instructions(ops, amounts)
    inst_mask = inst_mask * torch.tensor(
        [[1.0 if t < depth else 0.0 for t in range(max_depth)]
         for depth in depths]).unsqueeze(-1)
    state_values = torch.tensor(states_after, dtype=torch.long)
    lengths = torch.tensor(depths, dtype=torch.long)
    return {
        "start_ids": start_ids, "start_mask": start_mask,
        "inst_ids": inst_ids, "inst_mask": inst_mask,
        "state_values": state_values, "lengths": lengths,
    }


def frozen_eval_suite():
    suite = {}
    for depth in EVAL_DEPTHS:
        rng = random.Random(EVAL_SEED + depth)
        suite[depth] = make_batch(rng, EVAL_SAMPLES, depth)
    return suite


def eval_sha256(suite):
    payload = []
    for depth in EVAL_DEPTHS:
        batch = suite[depth]
        payload.append({
            "depth": depth,
            "start_ids": batch["start_ids"].tolist(),
            "inst_ids": batch["inst_ids"].tolist(),
            "inst_mask": batch["inst_mask"].tolist(),
            "state_values": batch["state_values"].tolist(),
            "lengths": batch["lengths"].tolist(),
        })
    blob = json.dumps(payload, separators=(",", ":")).encode("utf-8")
    return hashlib.sha256(blob).hexdigest()


class SentenceEncoder(nn.Module):
    def __init__(self, dim, heads, slots):
        super().__init__()
        self.embed = nn.Embedding(VOCAB, dim, padding_idx=PAD)
        self.encoder = StepEncoder(dim, slots=slots, heads=heads)

    def forward(self, ids, mask):
        hidden = self.embed(ids)
        return self.encoder(hidden, mask)  # (N, K, dim)


class RecurrentStepModel(nn.Module):
    def __init__(self, dim=64, heads=4, ff=256, slots=2, use_latent=True):
        super().__init__()
        self.dim = dim
        self.slots = slots
        self.use_latent = bool(use_latent)
        self.encoder = SentenceEncoder(dim, heads, slots)
        self.start_proj = nn.Linear(dim, dim)
        self.inst_proj = nn.Linear(dim, dim)
        self.combine = nn.Linear(2 * dim, dim)
        self.cell = Block(dim, heads, ff)
        self.ln = nn.LayerNorm(dim)
        self.readout = nn.Linear(dim, STATES)
        if self.use_latent:
            self.target_encoder = SentenceEncoder(dim, heads, slots)
            self.target_encoder.load_state_dict(self.encoder.state_dict())
            for param in self.target_encoder.parameters():
                param.requires_grad_(False)

    def encode_sentences(self, ids, mask):
        return self.encoder(ids, mask)

    def rollout(self, start_ids, start_mask, inst_ids, inst_mask):
        batch, steps = inst_ids.shape[:2]
        start_lat = self.encoder(start_ids, start_mask).mean(dim=1)
        h = self.start_proj(start_lat)
        flat_ids = inst_ids.reshape(batch * steps, MAX_SENT_TOKENS)
        flat_mask = inst_mask.reshape(batch * steps, MAX_SENT_TOKENS)
        inst_lat = self.encoder(flat_ids, flat_mask).mean(dim=1)
        inst_lat = self.inst_proj(inst_lat).reshape(batch, steps, self.dim)
        hs = []
        for t in range(steps):
            x = self.combine(torch.cat([h, inst_lat[:, t]], dim=-1))
            x = x.unsqueeze(1)
            h = self.ln(self.cell(x).squeeze(1) + h)
            hs.append(h)
        h_seq = torch.stack(hs, dim=1)
        logits = self.readout(h_seq)
        return h_seq, logits

    def target_latents(self, state_values):
        batch, steps = state_values.shape
        ids, mask = encode_state(state_values)
        ids, mask = ids.to(state_values.device), mask.to(state_values.device)
        out = self.target_encoder(ids.reshape(batch * steps, MAX_SENT_TOKENS),
                                  mask.reshape(batch * steps, MAX_SENT_TOKENS))
        return out.mean(dim=1).reshape(batch, steps, self.dim)


class TokenLM(nn.Module):
    def __init__(self, dim=64, heads=4, ff=256, layers=3, max_len=128):
        super().__init__()
        self.dim = dim
        self.vocab_embed = nn.Embedding(VOCAB, dim, padding_idx=PAD)
        self.pos_embed = nn.Embedding(max_len, dim)
        self.blocks = nn.ModuleList(
            [Block(dim, heads, ff, causal_sdpa=True) for _ in range(layers)])
        self.ln = nn.LayerNorm(dim)
        self.readout = nn.Linear(dim, STATES)

    def forward(self, start_ids, inst_ids, inst_mask, lengths):
        batch = start_ids.shape[0]
        steps = inst_ids.shape[1]
        max_len = 2 + 3 * steps + 1
        tokens = torch.zeros(batch, max_len, dtype=torch.long,
                             device=start_ids.device)
        query_pos = []
        for b in range(batch):
            depth = int(lengths[b])
            pos = 0
            tokens[b, 0] = START
            tokens[b, 1] = start_ids[b, 1]
            pos = 2
            for t in range(depth):
                tokens[b, pos] = inst_ids[b, t, 0]
                tokens[b, pos + 1] = inst_ids[b, t, 1]
                tokens[b, pos + 2] = inst_ids[b, t, 2]
                pos += 3
            tokens[b, pos] = QUERY
            query_pos.append(pos)
        positions = torch.arange(max_len, device=tokens.device).unsqueeze(0)
        hidden = self.vocab_embed(tokens) + self.pos_embed(positions)
        for block in self.blocks:
            hidden = block(hidden)
        hidden = self.ln(hidden)
        rows = torch.arange(batch, device=tokens.device)
        q = hidden[rows, torch.tensor(query_pos, device=tokens.device)]
        return self.readout(q)


def evaluate_recurrent(model, suite, device):
    model.eval()
    results = {}
    diagnostics = {}
    with torch.no_grad():
        for depth in EVAL_DEPTHS:
            batch = suite[depth]
            start_ids = batch["start_ids"].to(device)
            start_mask = batch["start_mask"].to(device)
            inst_ids = batch["inst_ids"].to(device)
            inst_mask = batch["inst_mask"].to(device)
            targets = batch["state_values"][:, depth - 1].to(device)
            lengths = batch["lengths"].to(device)
            h_seq, logits = model.rollout(
                start_ids, start_mask, inst_ids, inst_mask)
            rows = torch.arange(len(targets), device=device)
            pred = logits[rows, lengths - 1].argmax(dim=-1)
            acc = float((pred == targets).float().mean())
            results[str(depth)] = {"oracle_accuracy": round(acc, 4)}
            valid = torch.arange(depth, device=device).unsqueeze(0) < lengths.unsqueeze(1)
            if depth == max(EVAL_DEPTHS):
                diagnostics = collapse_metrics(h_seq[valid])
    model.train()
    return {"depths": results, "last_depth_collapse": diagnostics}


def evaluate_tokenlm(model, suite, device):
    model.eval()
    results = {}
    with torch.no_grad():
        for depth in EVAL_DEPTHS:
            batch = suite[depth]
            start_ids = batch["start_ids"].to(device)
            inst_ids = batch["inst_ids"].to(device)
            inst_mask = batch["inst_mask"].to(device)
            lengths = batch["lengths"].to(device)
            targets = batch["state_values"][:, depth - 1].to(device)
            logits = model(start_ids, inst_ids, inst_mask, lengths)
            acc = float((logits.argmax(-1) == targets).float().mean())
            results[str(depth)] = {"oracle_accuracy": round(acc, 4)}
    model.train()
    return {"depths": results}


def compute_loss(model, batch, device, use_latent):
    start_ids = batch["start_ids"].to(device)
    start_mask = batch["start_mask"].to(device)
    inst_ids = batch["inst_ids"].to(device)
    inst_mask = batch["inst_mask"].to(device)
    states = batch["state_values"].to(device)
    lengths = batch["lengths"].to(device)
    steps = inst_ids.shape[1]
    h_seq, logits = model.rollout(
        start_ids, start_mask, inst_ids, inst_mask)
    valid = torch.arange(steps, device=device).unsqueeze(0) < lengths.unsqueeze(1)
    ce = F.cross_entropy(logits[valid], states[valid])
    total = ce
    parts = {"ce": float(ce.detach())}
    if use_latent:
        target = model.target_latents(states)
        jepa = F.mse_loss(h_seq[valid], target[valid].detach())
        sig = sigreg(h_seq[valid])
        total = total + jepa + 0.1 * sig
        parts["jepa"] = float(jepa.detach())
        parts["sigreg"] = float(sig.detach())
        ema_update(model.target_encoder, model.encoder, decay=0.99)
    return total, parts


def freeze_eval_command(out_path):
    suite = frozen_eval_suite()
    sha = eval_sha256(suite)
    out = {
        "eval_seed": EVAL_SEED,
        "depth_seeds": {str(d): EVAL_SEED + d for d in EVAL_DEPTHS},
        "depths": list(EVAL_DEPTHS),
        "samples_per_depth": EVAL_SAMPLES,
        "eval_sha256": sha,
        "chance": round(1.0 / STATES, 6),
    }
    if out_path:
        Path(out_path).parent.mkdir(parents=True, exist_ok=True)
        Path(out_path).write_text(json.dumps(out, indent=2) + "\n",
                                  encoding="utf-8")
    print(json.dumps(out, indent=2))
    return out


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--freeze-eval", action="store_true")
    parser.add_argument("--model", choices=("asjepa", "recce", "tokenlm"),
                        default="asjepa")
    parser.add_argument("--seed", type=int, default=0)
    parser.add_argument("--steps", type=int, default=1500)
    parser.add_argument("--batch", type=int, default=64)
    parser.add_argument("--dim", type=int, default=64)
    parser.add_argument("--heads", type=int, default=4)
    parser.add_argument("--ff", type=int, default=256)
    parser.add_argument("--slots", type=int, default=2)
    parser.add_argument("--lm-layers", type=int, default=2)
    parser.add_argument("--lm-ff", type=int, default=192)
    parser.add_argument("--lr", type=float, default=1e-3)
    parser.add_argument("--train-min-depth", type=int, default=2)
    parser.add_argument("--train-max-depth", type=int, default=6)
    parser.add_argument("--eval-samples", type=int, default=EVAL_SAMPLES)
    parser.add_argument("--out", default="")
    args = parser.parse_args(argv)
    if args.freeze_eval:
        freeze_eval_command(args.out)
        return 0
    if args.eval_samples != EVAL_SAMPLES:
        raise SystemExit("eval sample count is frozen at 512")
    torch.manual_seed(args.seed)
    random.seed(args.seed)
    device = torch.device("cuda" if torch.cuda.is_available() else "cpu")
    train_depths = tuple(range(args.train_min_depth, args.train_max_depth + 1))
    if args.model == "tokenlm":
        model = TokenLM(args.dim, args.heads, args.lm_ff, layers=args.lm_layers)
    else:
        model = RecurrentStepModel(args.dim, args.heads, args.ff, slots=args.slots,
                                   use_latent=(args.model == "asjepa"))
    model = model.to(device)
    params = sum(p.numel() for p in model.parameters())
    optimizer = torch.optim.AdamW(model.parameters(), lr=args.lr)
    rng_train = random.Random(args.seed * 101 + 17)
    started = time.time()
    last_parts = {}
    model.train()
    for step in range(args.steps):
        batch = make_batch(rng_train, args.batch, train_depths)
        if args.model == "tokenlm":
            start_ids = batch["start_ids"].to(device)
            inst_ids = batch["inst_ids"].to(device)
            inst_mask = batch["inst_mask"].to(device)
            lengths = batch["lengths"].to(device)
            state_values = batch["state_values"].to(device)
            rows = torch.arange(args.batch, device=device)
            targets = state_values[rows, lengths - 1]
            logits = model(start_ids, inst_ids, inst_mask, lengths)
            loss = F.cross_entropy(logits, targets)
            parts = {"ce": float(loss.detach())}
        else:
            loss, parts = compute_loss(
                model, batch, device, use_latent=(args.model == "asjepa"))
        optimizer.zero_grad()
        loss.backward()
        torch.nn.utils.clip_grad_norm_(model.parameters(), 1.0)
        optimizer.step()
        last_parts = parts
    elapsed = round(time.time() - started, 1)
    suite = frozen_eval_suite()
    sha = eval_sha256(suite)
    if args.model == "tokenlm":
        report = evaluate_tokenlm(model, suite, device)
    else:
        report = evaluate_recurrent(model, suite, device)
    out = {
        "model": args.model,
        "seed": args.seed,
        "steps": args.steps,
        "batch": args.batch,
        "dim": args.dim,
        "heads": args.heads,
        "ff": args.ff,
        "slots": args.slots,
        "lm_layers": args.lm_layers,
        "lm_ff": args.lm_ff,
        "lr": args.lr,
        "train_depths": list(train_depths),
        "params": params,
        "device": str(device),
        "seconds": elapsed,
        "last_loss_parts": last_parts,
        "eval_sha256": sha,
        "eval_seed": EVAL_SEED,
        **report,
    }
    saved = False
    if args.out:
        out_path = Path(args.out)
        out_path.parent.mkdir(parents=True, exist_ok=True)
        out_path.write_text(json.dumps(out, indent=2) + "\n",
                            encoding="utf-8")
        saved = True
    print(json.dumps(out, indent=2))
    return 0 if saved or not args.out else 1


if __name__ == "__main__":
    raise SystemExit(main())
