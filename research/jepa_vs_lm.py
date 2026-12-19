"""Equal-budget comparison: JEPA latent prediction vs token prediction.

Both models share the same causal transformer trunk over the token sequence
``[s0, o1, ..., oT]`` and the same final readout. The only difference is the
auxiliary objective:

- ``lm``: per-step cross-entropy on the state token at every step;
- ``jepa``: predict the next step's stopped trunk representation with an MSE
  transition loss, plus SIGReg isotropy regularization on the representations.

The task composes affine maps on a 32-state ring
(``s -> (a s + b) mod 32``), so the model must track the state through the
operation sequence. Evaluation checks exact final-state accuracy at the
training depth and at deeper unseen depths.

Both models are trained on identical batches for identical steps; parameter
counts are reported and kept within a few percent.

    python research/jepa_vs_lm.py --steps 1500 --seeds 2 --json
"""
from __future__ import annotations

import argparse
import copy
import json
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

import torch  # noqa: E402
import torch.nn as nn  # noqa: E402
import torch.nn.functional as F  # noqa: E402

from atomzero.jepa import (  # noqa: E402
    HaltingHead, collapse_metrics, ema_update, halt_steps, halting_loss,
    sadl_supply, sigreg, vicreg_terms)
from atomzero.transformer import Block  # noqa: E402

STATES = 32
MAPS = ((1, 3), (3, 1), (5, 7), (7, -1))
VOCAB = STATES + len(MAPS)
A = torch.tensor([pair[0] for pair in MAPS])
B = torch.tensor([pair[1] for pair in MAPS])


def apply_ops(start: torch.Tensor, ops: torch.Tensor) -> torch.Tensor:
    """(B,) start and (B, T) op ids -> (B, T+1) states."""
    states = [start]
    for step in range(ops.shape[1]):
        previous = states[-1]
        a = A.to(previous.device)[ops[:, step]]
        b = B.to(previous.device)[ops[:, step]]
        states.append((a * previous + b) % STATES)
    return torch.stack(states, dim=1)


def make_batch(batch: int, depth: int, device):
    start = torch.randint(0, STATES, (batch,), device=device)
    ops = torch.randint(0, len(MAPS), (batch, depth), device=device)
    states = apply_ops(start, ops)
    tokens = torch.cat([start.unsqueeze(1), ops + STATES], dim=1)
    return tokens, states


class Trunk(nn.Module):
    def __init__(self, dim: int, layers: int, heads: int, ff: int,
                 positions: bool = False, jitter: int = 0):
        super().__init__()
        self.embed = nn.Embedding(VOCAB, dim)
        self.pos = nn.Embedding(64, dim) if positions else None
        self.jitter = int(jitter)
        self.blocks = nn.ModuleList(
            [Block(dim, heads, ff) for _ in range(layers)])
        self.ln = nn.LayerNorm(dim)

    def forward(self, tokens):
        length = tokens.shape[1]
        mask = torch.triu(
            torch.full((length, length), float("-inf"), device=tokens.device),
            diagonal=1)
        h = self.embed(tokens)
        if self.pos is not None:
            offset = (torch.randint(0, self.jitter + 1, (1,)).item()
                      if self.training and self.jitter else 0)
            h = h + self.pos(
                torch.arange(length, device=tokens.device) + offset)
        for block in self.blocks:
            h = block(h, mask)
        return self.ln(h)


class LMModel(nn.Module):
    def __init__(self, dim, layers, heads, ff, positions=False,
                 jitter=0):
        super().__init__()
        self.trunk = Trunk(dim, layers, heads, ff, positions=positions,
                           jitter=jitter)
        self.step_head = nn.Linear(dim, STATES)
        self.readout = nn.Linear(dim, STATES)
        self.halt = HaltingHead(dim)

    def forward(self, tokens):
        h = self.trunk(tokens)
        return {"hidden": h, "steps": self.step_head(h),
                "halt": self.halt(h.unsqueeze(2)).squeeze(1),
                "answer": self.readout(h[:, -1])}


class JEPAModel(nn.Module):
    def __init__(self, dim, layers, heads, ff, predictor_layers=1,
                 positions=False, jitter=0):
        super().__init__()
        self.trunk = Trunk(dim, layers, heads, ff, positions=positions,
                           jitter=jitter)
        self.predictor = nn.ModuleList(
            [Block(dim, heads, ff) for _ in range(predictor_layers)])
        self.out = nn.Linear(dim, dim)
        self.ln = nn.LayerNorm(dim)
        self.readout = nn.Linear(dim, STATES)
        self.step_decoder = nn.Linear(dim, STATES)
        self.halt = HaltingHead(dim)

    def predict(self, hidden):
        for block in self.predictor:
            hidden = block(hidden)
        return hidden

    def forward(self, tokens, rollout: int = 0):
        h = self.trunk(tokens)
        predicted = self.predict(h)
        for _ in range(max(0, int(rollout))):
            prefix = torch.cat([h[:, :1], predicted], dim=1)[:, :-1]
            predicted = self.predict(prefix)
        predicted = self.ln(self.out(predicted))
        return {"hidden": h, "predicted": predicted,
                "decoded": self.step_decoder(predicted),
                "halt": self.halt(h.unsqueeze(2)).squeeze(1),
                "answer": self.readout(h[:, -1])}


def count(model):
    return sum(p.numel() for p in model.parameters())


def evaluate(model, kind, depth, device, samples=512):
    model.eval()
    with torch.no_grad():
        tokens, states = make_batch(samples, depth, device)
        out = model(tokens)
        prediction = out["answer"].argmax(dim=-1)
        accuracy = (prediction == states[:, -1]).float().mean().item()
    model.train()
    return round(accuracy, 4)


def halt_report(model, depth, device, samples=512):
    """Average halt step and accuracy when answering from the halted position."""
    model.eval()
    with torch.no_grad():
        tokens, states = make_batch(samples, depth, device)
        out = model(tokens)
        steps = halt_steps(out["halt"])
        index = torch.tensor([step - 1 for step in steps], device=device)
        halted = out["hidden"][torch.arange(samples, device=device), index]
        prediction = model.readout(halted).argmax(dim=-1)
        accuracy = (prediction == states[:, -1]).float().mean().item()
    model.train()
    return round(accuracy, 4), round(sum(steps) / len(steps), 2)


def cot_report(model, depth, device, samples=512):
    """Accuracy of the last emitted step token (a CoT-style answer)."""
    model.eval()
    with torch.no_grad():
        tokens, states = make_batch(samples, depth, device)
        out = model(tokens)
        predicted = out["steps"][:, -1].argmax(dim=-1)
        accuracy = (predicted == states[:, -1]).float().mean().item()
    model.train()
    return round(accuracy, 4)


def train(kind, seed, args, device):
    torch.manual_seed(seed)
    generator = torch.Generator().manual_seed(seed)
    if kind == "lm":
        model = LMModel(args.dim, args.layers, args.heads, args.ff,
                        positions=args.positions,
                        jitter=args.pos_jitter).to(device)
    else:
        model = JEPAModel(
            args.dim, max(1, args.layers - 1), args.heads, args.ff,
            predictor_layers=args.predictor_layers,
            positions=args.positions, jitter=args.pos_jitter).to(device)
    optimizer = torch.optim.AdamW(model.parameters(), lr=args.lr,
                                  weight_decay=0.01)
    target_trunk = None
    if kind == "jepa" and args.target == "ema":
        target_trunk = copy.deepcopy(model.trunk)
        for parameter in target_trunk.parameters():
            parameter.requires_grad = False
    started = time.time()
    last = None
    for step in range(args.steps):
        depth = int(torch.randint(
            args.train_depth_min, args.train_depth_max + 1, (1,)).item())
        tokens, states = make_batch(args.batch, depth, device)
        out = (model(tokens, rollout=args.rollout)
               if kind == "jepa" else model(tokens))
        answer_loss = F.cross_entropy(out["answer"], states[:, -1])
        if kind == "lm":
            lengths = torch.full(
                (tokens.shape[0],), tokens.shape[1], device=device,
                dtype=torch.long)
            aux = (F.cross_entropy(
                out["steps"].reshape(-1, STATES), states.reshape(-1))
                + args.halt_weight * halting_loss(out["halt"], lengths))
            flat_hidden = out["hidden"].reshape(-1, args.dim)
            if args.regularizer == "vicreg":
                variance, invariance = vicreg_terms(flat_hidden)
                aux = aux + args.sigreg_weight * (variance + invariance)
            elif args.regularizer == "sigreg":
                aux = aux + args.sigreg_weight * sigreg(flat_hidden)
        else:
            if target_trunk is not None:
                with torch.no_grad():
                    ema_update(target_trunk, model.trunk, decay=args.ema_decay)
                    target_hidden = target_trunk(tokens)
            else:
                target_hidden = out["hidden"]
            flat_hidden = out["hidden"].reshape(-1, args.dim)
            flat_predicted = out["predicted"].reshape(-1, args.dim)
            if args.regularizer == "sigreg":
                regularizer = sigreg(flat_hidden) + sigreg(flat_predicted)
            elif args.regularizer == "vicreg":
                variance, invariance = vicreg_terms(flat_hidden)
                regularizer = variance + invariance
            else:
                regularizer = torch.zeros((), device=device)
            lengths = torch.full(
                (tokens.shape[0],), tokens.shape[1], device=device,
                dtype=torch.long)
            aux = (F.mse_loss(out["predicted"][:, :-1],
                              target_hidden[:, 1:].detach())
                   + args.sigreg_weight * regularizer
                   + args.halt_weight * halting_loss(out["halt"], lengths))
            if args.sadl_weight:
                demand = sigreg(flat_predicted.detach())
                demand_zero = sigreg(torch.zeros_like(flat_predicted))
                aux = aux + args.sadl_weight * sadl_supply(
                    flat_hidden, flat_predicted, demand, demand_zero)
            if args.jepa_decoder:
                aux = aux + F.cross_entropy(
                    out["decoded"][:, :-1].reshape(-1, STATES),
                    states[:, 1:].reshape(-1))
        loss = answer_loss + aux
        optimizer.zero_grad()
        loss.backward()
        optimizer.step()
        last = float(loss.detach())
    elapsed = time.time() - started
    with torch.no_grad():
        tokens, _ = make_batch(256, args.depth, device)
        hidden = model(tokens)["hidden"]
        hidden_std = float(hidden.reshape(-1, args.dim).std(dim=0).mean())
    result = {
        "kind": kind,
        "seed": seed,
        "params": count(model),
        "final_loss": round(last, 4),
        "seconds": round(elapsed, 2),
        "hidden_std": round(hidden_std, 4),
        "collapse": collapse_metrics(hidden.reshape(-1, args.dim)),
        "sadl_weight": args.sadl_weight,
        "accuracy": {
            f"depth_{depth}": evaluate(model, kind, depth, device)
            for depth in args.eval_depths
        },
    }
    if kind == "lm":
        result["cot_accuracy"] = {
            f"depth_{depth}": cot_report(model, depth, device)
            for depth in args.eval_depths}
    if kind == "jepa":
        reports = {depth: halt_report(model, depth, device)
                   for depth in args.eval_depths}
        result["halt_accuracy"] = {
            f"depth_{depth}": value[0] for depth, value in reports.items()}
        result["halt_steps"] = {
            f"depth_{depth}": value[1] for depth, value in reports.items()}
    return result


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--steps", type=int, default=1500)
    parser.add_argument("--batch", type=int, default=64)
    parser.add_argument("--depth", type=int, default=4)
    parser.add_argument("--dim", type=int, default=384)
    parser.add_argument("--layers", type=int, default=8)
    parser.add_argument("--heads", type=int, default=8)
    parser.add_argument("--ff", type=int, default=1536)
    parser.add_argument("--lr", type=float, default=1e-3)
    parser.add_argument("--sigreg-weight", type=float, default=0.1)
    parser.add_argument("--sadl-weight", type=float, default=0.0)
    parser.add_argument("--jepa-decoder", action=argparse.BooleanOptionalAction,
                        default=True,
                        help="train the JEPA step decoder on predicted latents")
    parser.add_argument("--seeds", type=int, default=2)
    parser.add_argument("--seed-start", type=int, default=0)
    parser.add_argument("--predictor-layers", type=int, default=1)
    parser.add_argument("--halt-weight", type=float, default=1.0)
    parser.add_argument("--positions", action="store_true")
    parser.add_argument("--pos-jitter", type=int, default=0)
    parser.add_argument("--train-depth-min", type=int, default=None)
    parser.add_argument("--train-depth-max", type=int, default=None)
    parser.add_argument("--kinds", default="lm,jepa")
    parser.add_argument("--rollout", type=int, default=0)
    parser.add_argument("--regularizer",
                        choices=["sigreg", "vicreg", "none"],
                        default="sigreg")
    parser.add_argument("--target", choices=["stopgrad", "ema"],
                        default="stopgrad")
    parser.add_argument("--ema-decay", type=float, default=0.996)
    parser.add_argument("--eval-depths", type=int, nargs="+",
                        default=[4, 8, 12])
    parser.add_argument("--json", action="store_true")
    args = parser.parse_args(argv)
    args.train_depth_min = (args.depth if args.train_depth_min is None
                            else args.train_depth_min)
    args.train_depth_max = (args.depth if args.train_depth_max is None
                            else args.train_depth_max)
    if not 1 <= args.train_depth_min <= args.train_depth_max:
        raise SystemExit("invalid training depth range")

    device = torch.device("cuda" if torch.cuda.is_available() else "cpu")
    runs = []
    kinds = [kind.strip() for kind in args.kinds.split(",") if kind.strip()]
    for seed in range(args.seed_start, args.seed_start + args.seeds):
        for kind in kinds:
            run = train(kind, seed, args, device)
            print(json.dumps(run), flush=True)
            runs.append(run)

    summary = {}
    for kind in kinds:
        rows = [run for run in runs if run["kind"] == kind]
        summary[kind] = {
            "params": rows[0]["params"],
            "seconds": round(sum(run["seconds"] for run in rows)
                             / len(rows), 2),
            "hidden_std": round(
                sum(run["hidden_std"] for run in rows) / len(rows), 4),
            "accuracy": {
                key: round(sum(run["accuracy"][key] for run in rows)
                           / len(rows), 4)
                for key in rows[0]["accuracy"]
            },
        }
        for key in ("halt_accuracy", "halt_steps", "cot_accuracy"):
            if key in rows[0]:
                summary[kind][key] = {
                    name: round(sum(run[key][name] for run in rows)
                                / len(rows), 4)
                    for name in rows[0][key]}
    gap = (abs(summary["lm"]["params"] - summary["jepa"]["params"]) /
           max(1, summary["lm"]["params"])
           if "lm" in summary and "jepa" in summary else 0.0)
    report = {"device": str(device), "steps": args.steps,
              "train_depth": args.depth, "summary": summary,
              "param_gap": round(gap, 4)}
    print(json.dumps(report, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
