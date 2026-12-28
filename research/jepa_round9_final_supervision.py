"""Round9: final-answer supervision only; does the JEPA latent objective help?

Round8 showed role-slot recurrent execution solves depth extrapolation when
dense per-step state CE supervises every step; JEPA and CE-only tied near 1.0.
Round9 removes intermediate step CE supervision: models see only the final
answer CE (at the true prompt length), except the dense anchor control.

  * ``rolejepa_final``: role-slot recurrent + EMA target latent MSE (on all
    valid intermediate steps) + SIGReg + final-answer CE only.
  * ``rolece_final``: identical architecture, final-answer CE only (no JEPA
    latent target, no SIGReg).
  * ``rolece_dense``: identical architecture, dense per-step state CE (anchor
    proving task/architecture learnable).
  * ``tokenlm``: equal-budget causal token transformer, final-answer CE.

Frozen eval: mod-8 ring, ops add1/add3/times2/times3, depths 1..32, 512 traces
per depth, new eval seed 20261224.

Run:
    python research/jepa_round9_final_supervision.py --model rolejepa_final \
        --seed 0 --steps 1000 --out artifacts/run_rolejepa_final_s0.json
"""

from __future__ import annotations

import argparse
import hashlib
import json
import random
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

import torch  # noqa: E402
import torch.nn as nn  # noqa: E402
import torch.nn.functional as F  # noqa: E402

from atomzero.jepa import collapse_metrics, ema_update, sigreg  # noqa: E402
from atomzero.transformer import Block  # noqa: E402

STATES = 8
PAD = 0
START = 1
STEP = 2
ADD = 3
TIMES = 4
QUERY = 5
STATE = 6
NUM_BASE = 7
VOCAB = NUM_BASE + STATES  # 15
MAX_SENT_TOKENS = 3
EVAL_SEED = 20261224
EVAL_DEPTHS = (1, 2, 3, 4, 6, 8, 12, 16, 24, 32)
EVAL_SAMPLES = 512
OP_CHOICES = (("add", 1), ("add", 3), ("times", 2), ("times", 3))


def encode_start(values):
    ids = torch.zeros(len(values), MAX_SENT_TOKENS, dtype=torch.long)
    mask = torch.zeros(len(values), MAX_SENT_TOKENS, dtype=torch.float32)
    nums = torch.tensor(values, dtype=torch.long)
    ids[:, 0], ids[:, 1] = START, NUM_BASE + nums
    mask[:, :2] = 1.0
    return ids, mask


def encode_instructions(ops, amounts):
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
        chosen = [OP_CHOICES[rng.randrange(len(OP_CHOICES))]
                  for _ in range(depth)]
        op_row = [op for op, _amount in chosen]
        amount_row = [amount for _op, amount in chosen]
        ops.append(op_row)
        amounts.append(amount_row)
        depths.append(depth)
    max_depth = max(depths)
    for b in range(batch):
        while len(ops[b]) < max_depth:
            ops[b].append("add")
            amounts[b].append(2)
    states_after = []
    for b in range(batch):
        states_after.append(apply_ops(starts[b], ops[b], amounts[b]))
    start_ids, start_mask = encode_start(starts)
    inst_ids, inst_mask = encode_instructions(ops, amounts)
    inst_mask = inst_mask * torch.tensor(
        [[1.0 if t < depth else 0.0 for t in range(max_depth)]
         for depth in depths]).unsqueeze(-1)
    return {
        "start_ids": start_ids, "start_mask": start_mask,
        "inst_ids": inst_ids, "inst_mask": inst_mask,
        "state_values": torch.tensor(states_after, dtype=torch.long),
        "lengths": torch.tensor(depths, dtype=torch.long),
    }


def frozen_eval_suite():
    return {
        depth: make_batch(random.Random(EVAL_SEED + depth),
                          EVAL_SAMPLES, depth)
        for depth in EVAL_DEPTHS
    }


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


class RoleLatentModel(nn.Module):
    """Role-slot recurrent latent executor with optional EMA JEPA target."""

    def __init__(self, dim=64, hidden=192, use_latent=True):
        super().__init__()
        self.dim = int(dim)
        self.use_latent = bool(use_latent)
        self.start_e = nn.Embedding(STATES, dim)
        self.op_e = nn.Embedding(2, dim)
        self.amt_e = nn.Embedding(STATES, dim)
        self.inst_proj = nn.Linear(2 * dim, 2 * dim)
        self.cell = nn.Sequential(
            nn.Linear(dim + 2 * dim, hidden),
            nn.GELU(),
            nn.Linear(hidden, 2 * dim),
            nn.GELU(),
            nn.Linear(2 * dim, dim),
        )
        self.ln = nn.LayerNorm(dim)
        self.readout = nn.Linear(dim, STATES)
        if self.use_latent:
            self.target_amt = nn.Embedding(STATES, dim)
            self.target_amt.weight.data.copy_(self.amt_e.weight.data)
            for param in self.target_amt.parameters():
                param.requires_grad_(False)

    def rollout(self, start_ids, start_mask, inst_ids, inst_mask):
        batch, steps = inst_ids.shape[:2]
        h = self.start_e(start_ids[:, 1] - NUM_BASE)
        op = self.op_e(inst_ids[:, :, 1] - ADD)
        amt = self.amt_e(inst_ids[:, :, 2] - NUM_BASE)
        u = self.inst_proj(torch.cat([op, amt], dim=-1))
        hs = []
        for t in range(steps):
            x = torch.cat([h, u[:, t]], dim=-1)
            h = self.ln(h + self.cell(x))
            hs.append(h)
        h_seq = torch.stack(hs, dim=1)
        return h_seq, self.readout(h_seq)

    def target_latents(self, state_values):
        return self.target_amt(state_values)


class TokenLM(nn.Module):
    def __init__(self, dim=64, heads=4, ff=192, layers=2, max_len=128):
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


def compute_loss(model, batch, device, use_latent, dense_ce=False):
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
    rows = torch.arange(len(lengths), device=device)
    if dense_ce:
        ce = F.cross_entropy(logits[valid], states[valid])
    else:
        ce = F.cross_entropy(logits[rows, lengths - 1],
                             states[rows, lengths - 1])
    total = ce
    parts = {"ce": float(ce.detach())}
    if use_latent:
        target = model.target_latents(states)
        jepa = F.mse_loss(h_seq[valid], target[valid].detach())
        sig = sigreg(h_seq[valid])
        total = total + jepa + 0.1 * sig
        parts["jepa"] = float(jepa.detach())
        parts["sigreg"] = float(sig.detach())
        ema_update(model.target_amt, model.amt_e, decay=0.99)
    return total, parts


def curriculum_depths(step, steps):
    if step < int(steps * 0.25):
        return (1,)
    if step < int(steps * 0.60):
        return (1, 2)
    return (1, 2, 3)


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
    parser.add_argument("--model", choices=("rolejepa_final", "rolece_final", "rolece_dense", "tokenlm"),
                        default="rolejepa_final")
    parser.add_argument("--seed", type=int, default=0)
    parser.add_argument("--steps", type=int, default=1000)
    parser.add_argument("--batch", type=int, default=64)
    parser.add_argument("--dim", type=int, default=64)
    parser.add_argument("--hidden", type=int, default=192)
    parser.add_argument("--heads", type=int, default=4)
    parser.add_argument("--lm-ff", type=int, default=192)
    parser.add_argument("--lm-layers", type=int, default=2)
    parser.add_argument("--lr", type=float, default=1e-3)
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
    if args.model == "tokenlm":
        model = TokenLM(args.dim, args.heads, args.lm_ff, layers=args.lm_layers)
    else:
        model = RoleLatentModel(args.dim, args.hidden,
                                use_latent=(args.model == "rolejepa_final"))
    model = model.to(device)
    params = sum(p.numel() for p in model.parameters())
    trainable = sum(p.numel() for p in model.parameters() if p.requires_grad)
    optimizer = torch.optim.AdamW(model.parameters(), lr=args.lr)
    rng_train = random.Random(args.seed * 101 + 17)
    started = time.time()
    last_parts = {}
    model.train()
    for step in range(args.steps):
        batch = make_batch(rng_train, args.batch,
                           curriculum_depths(step, args.steps))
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
                model, batch, device,
                use_latent=(args.model == "rolejepa_final"),
                dense_ce=(args.model == "rolece_dense"))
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
        "hidden": args.hidden,
        "heads": args.heads,
        "lm_layers": args.lm_layers,
        "lm_ff": args.lm_ff,
        "lr": args.lr,
        "curriculum": "0-24% d1; 25-59% d1-2; 60-100% d1-3",
        "params": params,
        "trainable": trainable,
        "device": str(device),
        "seconds": elapsed,
        "last_loss_parts": last_parts,
        "eval_sha256": sha,
        "eval_seed": EVAL_SEED,
        **report,
    }
    if args.out:
        out_path = Path(args.out)
        out_path.parent.mkdir(parents=True, exist_ok=True)
        out_path.write_text(json.dumps(out, indent=2) + "\n",
                            encoding="utf-8")
    print(json.dumps(out, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
