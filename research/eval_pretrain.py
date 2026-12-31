"""Held-out loss/bpb for from-scratch pretrain checkpoints.

Uses the same last-64-chunk validation split as ``train_dense_lm.py`` so a
150M and a 300M checkpoint can be compared on identical windows.

EMA checkpoints: checkpoints saved with ``--ema-decay`` store the raw model
``state`` plus an fp32 trainable-parameter EMA shadow (``ema_state``,
``ema_decay``, ``ema_config``).  Such a checkpoint is evaluated with EMA
weights ONLY when ``--use-ema`` is passed explicitly; omitting ``--use-ema``
on an EMA checkpoint fails closed (no silent raw-weight fallback).  Passing
``--use-ema`` on a non-EMA checkpoint also fails closed.  Every eval row
records ``ema_used_for_eval``, ``ema_decay``, ``ema_config`` and the applied
EMA parameter/tensor counts.
"""
from __future__ import annotations

import argparse
import json
import math
from pathlib import Path

import numpy as np
import torch

from atomzero.transformer import transformer_from_config
from research.adapter_runtime import evaluate_bpb, load_tokenizer

ROOT = Path(__file__).resolve().parents[1]

EMA_CONFIG = {
    "formula": "shadow = decay * shadow + (1 - decay) * param",
    "bias_correction": False,
    "initialized_from": "initial_weights",
    "update": "after_each_optimizer_step",
    "shadow_dtype": "float32",
    "tracks": "trainable_parameters_only",
    "buffers_tracked": False,
}
EMA_CHECKPOINT_KEYS = ("ema_decay", "ema_state", "ema_config")


def load_model(path: Path, use_ema: bool = False,
               expected_ema_decay: float | None = None):
    """Backward-compatible loader returning (model, config, checkpoint)."""
    model, config, checkpoint, _ema_row = load_model_with_ema(
        path, use_ema=use_ema, expected_ema_decay=expected_ema_decay)
    return model, config, checkpoint


def load_model_with_ema(path: Path, use_ema: bool = False,
                        expected_ema_decay: float | None = None):
    checkpoint = torch.load(path / "model.pt", map_location="cpu",
                            weights_only=False)
    if not isinstance(checkpoint, dict):
        raise SystemExit(f"checkpoint is not a dict: {path}")
    config = checkpoint["config"]
    model = transformer_from_config(config)
    try:
        model.load_state_dict(checkpoint["state"])
    except Exception as exc:  # noqa: BLE001
        raise SystemExit(f"checkpoint raw state load failed: {exc}") from exc
    ema_keys = [key for key in EMA_CHECKPOINT_KEYS if key in checkpoint]
    ema_row = {
        "ema_used_for_eval": False,
        "ema_decay": None,
        "ema_config": None,
        "ema_params_applied": 0,
        "ema_tensors_applied": 0,
    }
    if ema_keys:
        if set(ema_keys) != set(EMA_CHECKPOINT_KEYS):
            raise SystemExit(
                "checkpoint has incomplete EMA metadata; present keys: "
                + ", ".join(sorted(ema_keys)))
        if not use_ema:
            raise SystemExit(
                "checkpoint contains EMA state; pass --use-ema to evaluate "
                "EMA weights explicitly (refusing silent raw-weight "
                "evaluation)")
        decay_raw = checkpoint.get("ema_decay")
        if (isinstance(decay_raw, bool)
                or not isinstance(decay_raw, (int, float))
                or not math.isfinite(float(decay_raw))
                or not (0.0 < float(decay_raw) < 1.0)):
            raise SystemExit(
                f"checkpoint ema_decay invalid: {decay_raw!r}")
        decay = float(decay_raw)
        if expected_ema_decay is not None:
            want = float(expected_ema_decay)
            if (not math.isfinite(want)
                    or abs(decay - want) > 1e-12 * max(1.0, abs(want))):
                raise SystemExit(
                    f"checkpoint ema_decay={decay!r} != expected "
                    f"--expected-ema-decay={want!r}")
        ema_config = checkpoint.get("ema_config")
        if ema_config != EMA_CONFIG:
            raise SystemExit(
                "checkpoint ema_config does not match frozen EMA semantics")
        ema_state = checkpoint.get("ema_state")
        if not isinstance(ema_state, dict):
            raise SystemExit("checkpoint ema_state must be a dict")
        trainable = [(name, param)
                     for name, param in model.named_parameters()
                     if param.requires_grad]
        expected_names = [name for name, _ in trainable]
        expected_set = set(expected_names)
        missing = [name for name in expected_names if name not in ema_state]
        extra = sorted(set(ema_state) - expected_set)
        if missing or extra:
            raise SystemExit(
                "checkpoint ema_state keys mismatch: missing="
                f"{missing[:5]} extra={extra[:5]}")
        applied_params = 0
        applied_tensors = 0
        with torch.no_grad():
            for name, param in trainable:
                value = ema_state[name]
                if not isinstance(value, torch.Tensor):
                    raise SystemExit(f"ema_state[{name!r}] is not a tensor")
                if tuple(value.shape) != tuple(param.shape):
                    raise SystemExit(
                        f"ema_state[{name!r}] shape {tuple(value.shape)} != "
                        f"{tuple(param.shape)}")
                if not value.is_floating_point():
                    raise SystemExit(
                        f"ema_state[{name!r}] dtype {value.dtype} is not "
                        "floating")
                value32 = value.detach().to(dtype=torch.float32)
                if not bool(torch.isfinite(value32).all()):
                    raise SystemExit(
                        f"ema_state[{name!r}] contains non-finite values")
                # Copy into the live Parameter (not a state-dict key merge):
                # tied weights (head.weight aliases tok.weight) must update
                # together and never be overwritten by a raw alias key.
                param.copy_(value32.to(device=param.device,
                                       dtype=param.dtype))
                applied_params += int(param.numel())
                applied_tensors += 1
        ema_row = {
            "ema_used_for_eval": True,
            "ema_decay": decay,
            "ema_config": dict(ema_config),
            "ema_params_applied": applied_params,
            "ema_tensors_applied": applied_tensors,
        }
    elif use_ema:
        raise SystemExit(
            "--use-ema requested but checkpoint has no EMA state "
            "(refusing a silent fallback)")
    return model, config, checkpoint, ema_row


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--checkpoint", action="append", required=True)
    parser.add_argument("--corpus", default="data/scratch_corpus_v3/tokens.bin")
    parser.add_argument("--tokenizer", default="data/chat_en_bpe8k.json")
    parser.add_argument("--seq", type=int, default=512)
    parser.add_argument("--windows", type=int, default=64)
    parser.add_argument("--device", default="cuda")
    parser.add_argument("--out", default="")
    parser.add_argument("--use-ema", action="store_true",
                        help="evaluate checkpoint EMA shadow weights "
                             "(fails closed when the checkpoint has no EMA "
                             "state)")
    parser.add_argument("--expected-ema-decay", type=float, default=None,
                        help="require checkpoint ema_decay to equal this "
                             "value (only valid with --use-ema)")
    args = parser.parse_args()
    if args.expected_ema_decay is not None and not args.use_ema:
        raise SystemExit("--expected-ema-decay requires --use-ema")
    if args.expected_ema_decay is not None:
        if (not math.isfinite(args.expected_ema_decay)
                or not (0.0 < args.expected_ema_decay < 1.0)):
            raise SystemExit("--expected-ema-decay must be in (0, 1)")

    data = np.memmap(ROOT / args.corpus, dtype=np.uint16, mode="r")
    starts = np.arange(0, len(data) - args.seq - 1, args.seq + 1)
    if len(starts) <= args.windows + 8:
        raise SystemExit("corpus has too few chunks")
    val_starts = starts[-args.windows:]
    tok = load_tokenizer(ROOT / args.tokenizer)
    device = torch.device(args.device if torch.cuda.is_available() else "cpu")

    report = []
    for name in args.checkpoint:
        path = ROOT / name
        model, config, checkpoint, ema_row = load_model_with_ema(
            path, use_ema=args.use_ema,
            expected_ema_decay=args.expected_ema_decay)
        model.to(device)
        model.eval()
        batches = []
        for start in val_starts:
            ids = np.asarray(data[start:start + args.seq + 1], dtype=np.int64)
            x = torch.from_numpy(ids[:-1]).unsqueeze(0).to(device)
            y = torch.from_numpy(ids[1:]).unsqueeze(0).to(device)
            batches.append((x, y))
        metrics = evaluate_bpb(model, tok, batches)
        params = sum(p.numel() for p in model.parameters())
        row = {
            "checkpoint": name,
            "params": params,
            "config": config,
            "step": checkpoint.get("step"),
            "seen": checkpoint.get("seen"),
            "windows": len(batches),
            "seq": args.seq,
            **ema_row,
            **metrics,
        }
        report.append(row)
        print(json.dumps(row, indent=2, sort_keys=True))
        del model
        if device.type == "cuda":
            torch.cuda.empty_cache()

    if args.out:
        out = Path(args.out)
        out.parent.mkdir(parents=True, exist_ok=True)
        out.write_text(json.dumps(report, indent=2, sort_keys=True) + "\n",
                       encoding="utf-8")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
