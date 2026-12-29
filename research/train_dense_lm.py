"""Dense from-scratch LM trainer for the Atom Zero scaling line.

Reads the uint16 pretraining corpus, samples non-overlapping 513-token chunks in
a reshuffled epoch order, and trains a dense `TransformerLM` with gradient
checkpointing and accumulation so the run fits a 6 GB GPU.

The checkpoint is resume-safe: step, total schedule, optimizer/scaler state,
sampler epoch/index and RNG states are stored, and saves are atomic
(`model.pt.tmp` -> `model.pt`, with `model.prev.pt` kept).

Usage:
  python research/train_dense_lm.py --corpus data/scratch_corpus_v2/tokens.bin \
    --out checkpoints/atom-zero-63m-v2 --dim 768 --layers 8 --heads 12 \
    --ff 3072 --steps 48828 --resume
"""
from __future__ import annotations

import argparse
import json
import math
import os
import time
from pathlib import Path

import numpy as np
import torch
import torch.distributed as dist
import torch.utils.checkpoint

from atomzero.muon import build_optimizer
from atomzero.transformer import (
    GatedDeltaNetBlock,
    QK_CONV_KERNEL,
    QK_CONV_MODES,
    QK_CONV_PLACEMENT,
    TransformerLM,
    resolve_layer_schedule,
)

ROOT = Path(__file__).resolve().parents[1]

ADAMW_BETAS = (0.9, 0.95)
ADAMW_EPS = 1e-8
ADAMW_WEIGHT_DECAY = 0.1
DEFAULT_MUON_WD = 0.1


def lr_at(step: int, total: int, base: float, warmup: int) -> float:
    if step < warmup:
        return base * (step + 1) / max(1, warmup)
    progress = (step - warmup) / max(1, total - warmup)
    progress = min(1.0, max(0.0, progress))
    return base * (0.1 + 0.9 * 0.5 * (1.0 + math.cos(math.pi * progress)))


def _ttt_kwargs(args) -> dict:
    """Resolve TTT CLI flags into TransformerLM keyword arguments."""
    spec = args.ttt_layers.strip()
    every = int(args.ttt_every)
    enabled = (args.memory_module == "ttt"
               or (bool(spec) and spec.lower() not in {"none", "off"})
               or every > 0)
    if not enabled:
        return {}
    if not spec and every == 0:
        spec = "all"
    return {
        "ttt_layers": spec or None,
        "ttt_every": every,
        "ttt_mode": args.ttt_mode,
        "ttt_chunk": args.ttt_chunk,
        "ttt_heads": args.ttt_heads or args.heads,
        "ttt_eps": args.ttt_eps,
        "ttt_learnable_init": not args.ttt_no_learnable_init,
    }


def _ttt_config_from_checkpoint(config: dict, heads: int) -> dict:
    ttt = config.get("ttt") or {}
    if not ttt.get("enabled", False):
        return {"enabled": False}
    return {
        "enabled": True,
        "layers": sorted(int(x) for x in ttt.get("layers", [])),
        "mode": ttt.get("mode", "residual"),
        "chunk": int(ttt.get("chunk", 32)),
        "heads": int(ttt.get("heads", heads)),
        "eps": float(ttt.get("eps", 1e-6)),
        "learnable_init": bool(ttt.get("learnable_init", True)),
    }


def _hybrid_kwargs(args) -> dict:
    """Resolve Gated DeltaNet CLI flags into TransformerLM keyword arguments."""
    return {
        "linear_attn_ratio": args.linear_attn_ratio,
        "hybrid_layers": args.hybrid_layers or None,
        "linear_attn_impl": args.linear_attn_impl,
        "linear_attn_chunk_size": args.linear_attn_chunk_size,
        "linear_attn_conv_kernel": args.linear_attn_conv_kernel,
    }


def _hybrid_signature_from_checkpoint(config: dict, layers: int) -> dict:
    hybrid_layers = config.get("hybrid_layers")
    if hybrid_layers in (None, ""):
        if ("linear_attn_ratio" not in config
                and config.get("layer_types")):
            layer_types = list(config["layer_types"])
        else:
            layer_types = resolve_layer_schedule(
                layers, linear_attn_ratio=float(
                    config.get("linear_attn_ratio", 0.0)))
    else:
        layer_types = resolve_layer_schedule(
            layers, hybrid_layers=str(hybrid_layers))
    return {
        "layer_types": layer_types,
        "linear_attn_impl": str(config.get("linear_attn_impl", "chunk")),
        "linear_attn_chunk_size": int(
            config.get("linear_attn_chunk_size", 64)),
        "linear_attn_conv_kernel": int(
            config.get("linear_attn_conv_kernel", 4)),
    }


def _hybrid_signature(model) -> dict:
    return {
        "layer_types": list(model.layer_types),
        "linear_attn_impl": model.linear_attn_impl,
        "linear_attn_chunk_size": int(model.linear_attn_chunk_size),
        "linear_attn_conv_kernel": int(model.linear_attn_conv_kernel),
    }


def optimizer_metadata(args) -> dict:
    """Checkpoint metadata describing the optimizer configuration."""
    config = None
    if args.optimizer == "muon":
        config = {
            "muon_lr": args.muon_lr,
            "muon_momentum": args.muon_momentum,
            "muon_ns_steps": args.muon_ns_steps,
            "muon_nesterov": not args.muon_no_nesterov,
            "muon_wd": args.muon_wd,
            "muon_scale": args.muon_scale,
        }
    return {"optimizer_name": args.optimizer, "optimizer_config": config}


def effective_optimizer_config(args) -> dict:
    """Effective optimizer hyperparameters implied by the current CLI."""
    base = {
        "betas": [float(b) for b in ADAMW_BETAS],
        "eps": float(ADAMW_EPS),
        "weight_decay": float(ADAMW_WEIGHT_DECAY),
    }
    if args.optimizer != "muon":
        return base
    muon_wd = DEFAULT_MUON_WD if args.muon_wd is None else args.muon_wd
    return {
        "muon_lr": float(args.muon_lr),
        "muon_momentum": float(args.muon_momentum),
        "muon_ns_steps": int(args.muon_ns_steps),
        "muon_nesterov": not bool(args.muon_no_nesterov),
        "muon_wd": float(muon_wd),
        "muon_scale": args.muon_scale,
        **base,
    }


def checkpoint_optimizer_config(args, optimizer) -> dict:
    """Checkpoint metadata built from the live optimizer param groups.

    The schedule ``lr`` changes every step, so base learning rates are stored
    separately (``base_lr`` and ``optimizer_config['muon_lr']``); every other
    hyperparameter is read from the groups that ``load_state_dict`` restores,
    so the saved metadata cannot claim CLI values the state does not have.
    """
    config = effective_optimizer_config(args)
    if args.optimizer == "adamw":
        group = optimizer.param_groups[0]
        config.update({
            "betas": [float(b) for b in group["betas"]],
            "eps": float(group["eps"]),
            "weight_decay": float(group["weight_decay"]),
        })
        return config
    for group in optimizer.param_groups:
        if group.get("use_muon"):
            config.update({
                "muon_momentum": float(group["muon_momentum"]),
                "muon_ns_steps": int(group["muon_ns_steps"]),
                "muon_nesterov": bool(group["muon_nesterov"]),
                "muon_wd": float(group["weight_decay"]),
                "muon_scale": group["muon_scale"],
            })
        else:
            config.update({
                "betas": [float(b) for b in group["betas"]],
                "eps": float(group["eps"]),
                "weight_decay": float(group["weight_decay"]),
            })
    return config


def _optimizer_value_matches(key: str, old, new) -> bool:
    if key == "betas":
        try:
            return (tuple(float(x) for x in old)
                    == tuple(float(x) for x in new))
        except (TypeError, ValueError):
            return False
    if key == "muon_ns_steps":
        try:
            return int(old) == int(new)
        except (TypeError, ValueError):
            return False
    if key == "muon_nesterov":
        return bool(old) == bool(new)
    if key == "muon_scale":
        return str(old) == str(new)
    try:
        return math.isclose(float(old), float(new), rel_tol=1e-12,
                            abs_tol=0.0)
    except (TypeError, ValueError):
        return False


def _param_group_mismatches(groups: list, expected: dict,
                            optimizer_name: str) -> list[str]:
    bad: list[str] = []
    if optimizer_name == "adamw":
        if not groups:
            return ["optimizer.param_groups"]
        group = groups[0]
        for key in ("betas", "eps", "weight_decay"):
            if key in group and not _optimizer_value_matches(
                    key, group[key], expected[key]):
                bad.append(f"optimizer.param_groups.{key}")
        return bad
    muon_groups = [g for g in groups if g.get("use_muon")]
    adamw_groups = [g for g in groups if not g.get("use_muon")]
    for group in muon_groups:
        for key in ("muon_momentum", "muon_ns_steps", "muon_nesterov",
                    "muon_scale"):
            if key in group and not _optimizer_value_matches(
                    key, group[key], expected[key]):
                bad.append(f"optimizer.param_groups.{key}")
        if ("weight_decay" in group
                and not _optimizer_value_matches(
                    "weight_decay", group["weight_decay"],
                    expected["muon_wd"])):
            bad.append("optimizer.param_groups.muon_wd")
    for group in adamw_groups:
        for key in ("betas", "eps", "weight_decay"):
            if key in group and not _optimizer_value_matches(
                    key, group[key], expected[key]):
                bad.append(f"optimizer.param_groups.{key}")
    return bad


def optimizer_config_mismatch(checkpoint: dict, args) -> list[str]:
    """Return saved optimizer/schedule fields that differ from the current CLI."""
    bad: list[str] = []
    if checkpoint.get("base_lr") is not None:
        if not _optimizer_value_matches(
                "base_lr", checkpoint["base_lr"], args.lr):
            bad.append("base_lr")
    if checkpoint.get("warmup") is not None:
        try:
            same_warmup = int(checkpoint["warmup"]) == int(args.warmup)
        except (TypeError, ValueError):
            same_warmup = False
        if not same_warmup:
            bad.append("warmup")
    expected = effective_optimizer_config(args)
    saved_cfg = checkpoint.get("optimizer_config")
    if saved_cfg is not None:
        if not isinstance(saved_cfg, dict):
            bad.append("optimizer_config")
        else:
            for key, want in expected.items():
                if key not in saved_cfg:
                    continue
                old = saved_cfg[key]
                if key == "muon_wd" and old is None:
                    old = DEFAULT_MUON_WD
                if not _optimizer_value_matches(key, old, want):
                    bad.append(f"optimizer_config.{key}")
    saved_opt = checkpoint.get("optimizer")
    if isinstance(saved_opt, dict):
        groups = saved_opt.get("param_groups")
        if isinstance(groups, list):
            bad.extend(_param_group_mismatches(
                groups, expected, args.optimizer))
    return list(dict.fromkeys(bad))


def check_resume_optimizer(checkpoint: dict, requested: str, args=None) -> None:
    """Refuse to resume with a different optimizer or optimizer schedule."""
    saved = checkpoint.get("optimizer_name", "adamw")
    if saved != requested:
        raise SystemExit(
            f"checkpoint optimizer {saved!r} does not match --optimizer "
            f"{requested!r}")
    if args is None:
        return
    mismatch = optimizer_config_mismatch(checkpoint, args)
    if mismatch:
        raise SystemExit(
            "resume optimizer/schedule mismatch for: " + ", ".join(mismatch)
            + "; pass the same --optimizer/--lr/--warmup/--muon-* flags as "
              "the checkpoint")


def forward_checkpointed(model, x):
    b, t = x.shape
    if (not getattr(model, "uses_modern_block", False)
            and not getattr(model, "uses_speedrun_tricks", False)
            and not getattr(model, "uses_hybrid", False)):
        # Exact legacy dense path when no modern-block, hybrid or speedrun-trick
        # flags are enabled.
        pos = torch.arange(t, device=x.device)
        h = model.tok(x) + model.pos(pos)[None, :, :]
        mask = torch.triu(
            torch.full((t, t), float("-inf"), device=x.device), diagonal=1)
        for block in model.blocks:
            h = torch.utils.checkpoint.checkpoint(
                block, h, mask, use_reentrant=False)
        return model.apply_logit_softcap(model.head(model.ln(h)))
    h = model.embed(x)
    cos_sin = (model.rope_tables(t, x.device, h.dtype)
               if model.rope else None)
    mask = model.attention_mask(t, x.device, h.dtype)
    pairs = len(model.blocks) // 2
    encoder_cache = {}
    v_first = None
    for idx, block in enumerate(model.blocks):
        if (model.use_unet_skips and model.skip_weights is not None
                and idx >= len(model.blocks) - pairs):
            pair = len(model.blocks) - 1 - idx
            h = h + model.skip_weights[pair] * encoder_cache[pair]
        if isinstance(block, GatedDeltaNetBlock):
            h = torch.utils.checkpoint.checkpoint(
                block, h, mask, use_reentrant=False)
        elif model.value_residual:
            h, v_first = torch.utils.checkpoint.checkpoint(
                block, h, mask, cos_sin, v_first, use_reentrant=False)
        else:
            h = torch.utils.checkpoint.checkpoint(
                block, h, mask, cos_sin, use_reentrant=False)
        if (model.use_unet_skips and model.skip_weights is not None
                and idx < pairs):
            encoder_cache[idx] = h
    return model.apply_logit_softcap(model.head(model.ln(h)))


def architecture_mismatch(saved: dict, current: dict) -> list[str]:
    """Return architecture fields that differ between saved/current configs.

    Model dimensions (vocab/dim/layers/heads/ff) and max_seq are compared
    whenever present in the saved config; legacy configs that omit a field are
    treated as compatible. The modern feature flags and logit_softcap default
    to their legacy-off values when absent. ``causal_sdpa`` also defaults to
    False for pre-modern checkpoints that did not record it. ``modern_block``
    and ``modern_deltanet`` are derived preset aliases and are not compared on
    their own because the six feature flags and the hybrid layer schedule fully
    determine the architecture.
    """
    bad: list[str] = []
    for key in ("vocab", "dim", "layers", "heads", "ff", "max_seq"):
        if key not in saved or saved[key] is None:
            continue
        if key not in current or current[key] is None:
            continue
        try:
            same = int(saved[key]) == int(current[key])
        except (TypeError, ValueError):
            same = saved[key] == current[key]
        if not same:
            bad.append(key)
    defaults = {"causal_sdpa": False, "rope": False, "rmsnorm": False,
                "swiglu": False, "qk_norm": False, "value_residual": False,
                "gated_attn": False, "logit_softcap": 0.0}
    for key, default in defaults.items():
        old = saved.get(key, default)
        new = current.get(key, default)
        if key == "logit_softcap":
            try:
                same = float(old) == float(new)
            except (TypeError, ValueError):
                same = False
        else:
            same = bool(old) == bool(new)
        if not same:
            bad.append(key)
    for key in ("smear_gate", "unet_skips", "bigram_hash"):
        if bool(saved.get(key, False)) != bool(current.get(key, False)):
            bad.append(key)
    saved_bigram = bool(saved.get("bigram_hash", False))
    current_bigram = bool(current.get("bigram_hash", False))
    if (saved_bigram and current_bigram
            and int(saved.get("bigram_buckets", 2048))
            != int(current.get("bigram_buckets", 2048))):
        bad.append("bigram_buckets")
    # Hybrid schedule/kernel fields are compared when recorded in the saved
    # config; legacy dense configs that omit them stay compatible.
    saved_layers = saved.get("layer_types")
    if saved_layers is not None:
        current_layers = current.get("layer_types")
        if (current_layers is None
                or list(saved_layers) != list(current_layers)):
            bad.append("layer_types")
    for key, cast in (("linear_attn_impl", str),
                      ("linear_attn_chunk_size", int),
                      ("linear_attn_conv_kernel", int)):
        if key not in saved or saved[key] is None:
            continue
        if key not in current or current[key] is None:
            continue
        try:
            same = cast(saved[key]) == cast(current[key])
        except (TypeError, ValueError):
            same = saved[key] == current[key]
        if not same:
            bad.append(key)
    # Opt-in attention-internal qk conv keys: default-off legacy configs omit
    # them; absent keys mean qk_conv="none", kernel 4, frozen placement.
    old_qk = saved.get("qk_conv", "none")
    new_qk = current.get("qk_conv", "none")
    if not isinstance(old_qk, str) or not isinstance(new_qk, str) \
            or old_qk != new_qk:
        bad.append("qk_conv")
    old_k = saved.get("qk_conv_kernel", QK_CONV_KERNEL)
    new_k = current.get("qk_conv_kernel", QK_CONV_KERNEL)
    try:
        if isinstance(old_k, bool) or isinstance(new_k, bool):
            raise ValueError("bool kernel")
        same_k = int(old_k) == int(new_k)
    except (TypeError, ValueError):
        same_k = False
    if not same_k:
        bad.append("qk_conv_kernel")
    old_p = saved.get("qk_conv_placement", QK_CONV_PLACEMENT)
    new_p = current.get("qk_conv_placement", QK_CONV_PLACEMENT)
    if old_p != new_p:
        bad.append("qk_conv_placement")
    return bad


def qk_conv_param_count(config: dict) -> int:
    """Expected depthwise conv parameter count for an enabled qk_conv config."""
    mode = config.get("qk_conv", "none")
    if mode not in ("qkv", "qk"):
        return 0
    n_convs = 3 if mode == "qkv" else 2
    return (int(config["layers"]) * n_convs * int(config["dim"])
            * int(config.get("qk_conv_kernel", QK_CONV_KERNEL)))


def qk_conv_checkpoint_metadata(model) -> dict | None:
    """Checkpoint payload metadata for enabled qk_conv (None when off)."""
    mode = getattr(model, "qk_conv", "none")
    if mode == "none":
        return None
    conv_params = sum(
        int(p.numel()) for name, p in model.named_parameters()
        if ".qk_conv." in name or name.startswith("qk_conv."))
    meta = {
        "mode": mode,
        "kernel": int(model.qk_conv_kernel),
        "placement": model.qk_conv_placement,
        "params": int(conv_params),
        "layers": int(model.layers),
        "dim": int(model.dim),
    }
    want = qk_conv_param_count(model.config_dict())
    if meta["params"] != want:
        raise SystemExit(
            f"internal qk_conv metadata mismatch params={meta['params']} "
            f"expected {want}")
    return meta


def qk_conv_checkpoint_problems(checkpoint: dict, current: dict) -> list[str]:
    """Fail-closed resume/init check of qk_conv checkpoint metadata."""
    if not isinstance(checkpoint, dict):
        return ["checkpoint is not an object"]
    saved = checkpoint.get("config")
    saved_cfg = saved if isinstance(saved, dict) else {}
    mode = saved_cfg.get("qk_conv", "none")
    meta = checkpoint.get("qk_conv")
    problems: list[str] = []
    if mode == "none":
        if meta is not None:
            if not isinstance(meta, dict) or meta.get("mode", "none") != "none":
                problems.append("qk_conv metadata present on default-off checkpoint")
        return problems
    if mode not in ("qkv", "qk"):
        return [f"invalid saved qk_conv mode {mode!r}"]
    if not isinstance(meta, dict):
        return ["checkpoint qk_conv metadata missing"]
    want = {
        "mode": mode,
        "kernel": int(saved_cfg.get("qk_conv_kernel", QK_CONV_KERNEL)),
        "placement": saved_cfg.get("qk_conv_placement", QK_CONV_PLACEMENT),
        "params": qk_conv_param_count(saved_cfg),
        "layers": int(saved_cfg.get("layers", -1)),
        "dim": int(saved_cfg.get("dim", -1)),
    }
    for key, val in want.items():
        if meta.get(key) != val:
            problems.append(
                f"qk_conv.{key}={meta.get(key)!r} expected {val!r}")
    extra = sorted(set(meta) - set(want))
    if extra:
        problems.append(f"qk_conv metadata unexpected keys {extra}")
    return problems


def check_resume_architecture(saved: dict, current: dict) -> None:
    """Abort clearly before loading weights if saved/current configs differ."""
    mismatch = architecture_mismatch(saved, current)
    if not mismatch:
        return
    details = ", ".join(
        f"{key}: saved={saved.get(key)!r} current={current.get(key)!r}"
        for key in mismatch)
    raise SystemExit(
        f"resume architecture mismatch ({details}); pass the same "
        "model size/architecture flags as the checkpoint "
        "(--dim/--layers/--heads/--ff/--seq/--causal-sdpa, "
        "modern-block flags, --qk-conv and hybrid "
        "--linear-attn-*/--hybrid-layers)")


class ChunkSampler:
    """Non-overlapping seq+1 chunks in a reshuffled epoch order."""

    def __init__(self, data_len: int, seq: int, seed: int,
                 val_chunks: int = 64):
        self.seq = seq
        self.starts = np.arange(0, data_len - seq - 1, seq + 1)
        if len(self.starts) <= val_chunks + 8:
            raise SystemExit("corpus has too few chunks")
        self.val = self.starts[-val_chunks:]
        self.train = self.starts[:-val_chunks]
        self.rng = np.random.default_rng(seed)
        self.epoch = 0
        self.index = 0
        self.order = self.rng.permutation(len(self.train))

    def state(self) -> dict:
        return {"epoch": self.epoch, "index": self.index,
                "rng": self.rng.bit_generator.state}

    def load(self, state: dict) -> None:
        self.epoch = int(state.get("epoch", 0))
        self.index = int(state.get("index", 0))
        if state.get("rng"):
            self.rng.bit_generator.state = state["rng"]
        self.order = self.rng.permutation(len(self.train))

    def next_start(self) -> int:
        if self.index >= len(self.order):
            self.epoch += 1
            self.index = 0
            self.order = self.rng.permutation(len(self.train))
        start = int(self.train[self.order[self.index]])
        self.index += 1
        return start


def atomic_save(path: Path, payload: dict) -> None:
    tmp = path.with_suffix(".pt.tmp")
    prev = path.with_name("model.prev.pt")
    torch.save(payload, tmp)
    if path.exists():
        try:
            os.replace(path, prev)
        except OSError:
            pass
    os.replace(tmp, path)


def hf_download_checkpoint(out: Path, repo: str) -> bool:
    """Fetch the latest checkpoint from a private HF repo into `out`."""
    from huggingface_hub import hf_hub_download
    target = out / "model.pt"
    if target.exists():
        return False
    try:
        path = hf_hub_download(repo_id=repo, filename="model.pt",
                               repo_type="model", local_dir=str(out))
    except Exception as exc:  # noqa: BLE001 - first run may have no ckpt yet
        print(json.dumps({"hf_resume": "none", "repo": repo,
                          "detail": type(exc).__name__}), flush=True)
        return False
    print(json.dumps({"hf_resume": str(path), "repo": repo}), flush=True)
    return True


def hf_upload_checkpoint(out: Path, repo: str, step: int) -> None:
    """Best-effort upload of model.pt and the log after a local save."""
    from huggingface_hub import HfApi
    api = HfApi()
    api.create_repo(repo_id=repo, repo_type="model", private=True,
                    exist_ok=True)
    for name in ("model.pt", "train_log.jsonl"):
        path = out / name
        if not path.exists():
            continue
        api.upload_file(path_or_fileobj=str(path), path_in_repo=name,
                        repo_id=repo, repo_type="model",
                        commit_message=f"step {step}: {name}")



def val_loss(model, data, starts, seq: int, device, limit: int = 16,
             use_checkpoint: bool = True) -> float:
    model.eval()
    total, count = 0.0, 0
    with torch.no_grad():
        for start in starts[:limit]:
            ids = np.asarray(data[start:start + seq + 1], dtype=np.int64)
            x = torch.from_numpy(ids[:-1]).unsqueeze(0).to(device)
            y = torch.from_numpy(ids[1:]).unsqueeze(0).to(device)
            with torch.amp.autocast("cuda", dtype=torch.float16):
                logits = (forward_checkpointed(model, x) if use_checkpoint
                          else model(x))
                loss = torch.nn.functional.cross_entropy(
                    logits.reshape(-1, logits.size(-1)), y.reshape(-1))
            total += float(loss)
            count += 1
    model.train()
    return total / max(1, count)


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--corpus", default="data/scratch_corpus_v1/tokens.bin")
    parser.add_argument("--out", default="checkpoints/atom-zero-150m-pilot")
    parser.add_argument("--dim", type=int, default=1024)
    parser.add_argument("--layers", type=int, default=12)
    parser.add_argument("--heads", type=int, default=16)
    parser.add_argument("--ff", type=int, default=4096)
    parser.add_argument("--seq", type=int, default=512)
    parser.add_argument("--batch", type=int, default=1)
    parser.add_argument("--grad-accum", type=int, default=8)
    parser.add_argument("--steps", type=int, default=200,
                        help="total optimizer steps for the run")
    parser.add_argument("--lr", type=float, default=3e-4)
    parser.add_argument("--optimizer", choices=("adamw", "muon"),
                        default="adamw",
                        help="optimizer: adamw (default, unchanged) or muon "
                             "(Muon on 2D hidden matrices, AdamW on the rest)")
    parser.add_argument("--muon-lr", type=float, default=0.02,
                        help="Muon learning rate for 2D hidden matrices "
                             "(default 0.02, before shape scaling)")
    parser.add_argument("--muon-momentum", type=float, default=0.95,
                        help="Muon momentum coefficient (default 0.95)")
    parser.add_argument("--muon-ns-steps", type=int, default=5,
                        help="Newton-Schulz iterations per Muon update "
                             "(default 5)")
    parser.add_argument("--muon-wd", type=float, default=None,
                        help="decoupled weight decay for Muon parameters "
                             "(default: 0.1, same as AdamW)")
    parser.add_argument("--muon-scale", choices=("standard", "rms"),
                        default="standard",
                        help="Muon update scaling: standard "
                             "max(1,rows/cols)**0.5 or rms matched "
                             "0.2*sqrt(max(rows,cols))")
    parser.add_argument("--muon-no-nesterov", action="store_true",
                        help="disable Nesterov momentum in Muon")
    parser.add_argument("--warmup", type=int, default=20)
    parser.add_argument("--seed", type=int, default=2026)
    parser.add_argument("--log-every", type=int, default=10)
    parser.add_argument("--save-every", type=int, default=100)
    parser.add_argument("--val-every", type=int, default=0,
                        help="validation loss interval in steps (0 = only on save)")
    parser.add_argument("--max-tokens", type=int, default=0,
                        help="stop after this many sampled tokens (0 = steps)")
    parser.add_argument("--resume", action="store_true",
                        help="resume from <out>/model.pt if it exists")
    parser.add_argument("--no-checkpoint", action="store_true",
                        help="disable per-block gradient checkpointing when "
                             "GPU memory allows it")
    parser.add_argument("--causal-sdpa", action="store_true",
                        help="use MultiheadAttention is_causal=True instead of "
                             "materializing a float causal mask; same state "
                             "dict, faster attention kernel when available")
    parser.add_argument("--arch",
                        choices=("transformer", "modern", "modern-deltanet"),
                        default="transformer",
                        help="architecture preset; 'modern' is equivalent to "
                             "--modern-block and 'modern-deltanet' to "
                             "--modern-deltanet")
    parser.add_argument("--modern-block", action="store_true",
                        help="enable the modern block preset: RoPE, RMSNorm, "
                             "SwiGLU, QK-norm, value residual, gated attn")
    parser.add_argument("--modern-deltanet", action="store_true",
                        help="combined preset: apply modern block features "
                             "where valid to the Gated DeltaNet hybrid "
                             "(default 3:1 L,L,L,F schedule unless "
                             "--linear-attn-ratio/--hybrid-layers is given)")
    parser.add_argument("--rope", action="store_true",
                        help="use RoPE instead of learned positional "
                             "embeddings")
    parser.add_argument("--rmsnorm", action="store_true",
                        help="use RMSNorm instead of LayerNorm")
    parser.add_argument("--swiglu", action="store_true",
                        help="use a bias-free SwiGLU MLP")
    parser.add_argument("--qk-norm", action="store_true",
                        help="apply RMSNorm to per-head queries and keys")
    parser.add_argument("--value-residual", action="store_true",
                        help="ResFormer-style mixed first-layer value "
                             "residual with per-layer gate initialized at 0")
    parser.add_argument("--gated-attn", action="store_true",
                        help="multiply attention output by a sigmoid per-head "
                             "gate computed from the layer input")
    parser.add_argument("--logit-softcap", type=float, default=0.0,
                        help="Gemma-style logit softcap (0 disables); applies "
                             "logits = cap * tanh(logits / cap)")
    parser.add_argument("--memory-module", choices=["none", "ttt"],
                        default="none",
                        help="opt-in memory branch; 'ttt' enables causal "
                             "test-time-training fast weights")
    parser.add_argument("--ttt-layers", default="",
                        help="TTT layer spec: 'all', 'none', or comma ranges "
                             "like '0,2,4-5' (0-indexed)")
    parser.add_argument("--ttt-every", type=int, default=0,
                        help="enable TTT on 0-indexed layers i where i %% N == 0")
    parser.add_argument("--ttt-mode", choices=["residual", "replace_ffn"],
                        default="residual",
                        help="add a gated residual memory branch or replace "
                             "the FFN in selected layers")
    parser.add_argument("--ttt-chunk", type=int, default=32,
                        help="chunk size for the exact parallel TTT scan")
    parser.add_argument("--ttt-heads", type=int, default=0,
                        help="TTT memory heads (0 = model heads)")
    parser.add_argument("--ttt-eps", type=float, default=1e-6,
                        help="key/query L2-normalisation epsilon")
    parser.add_argument("--ttt-no-learnable-init", action="store_true",
                        help="fix the initial fast weight to zero")
    parser.add_argument("--linear-attn-ratio", "--hybrid-ratio",
                        dest="linear_attn_ratio", type=float, default=0.0,
                        help="fraction of layers replaced by Gated DeltaNet "
                             "linear attention (0 = dense, 0.75 = 3:1 hybrid "
                             "with every 4th layer full attention)")
    parser.add_argument("--hybrid-layers", default="",
                        help="explicit per-layer schedule, e.g. 'L,L,L,F' or "
                             "'LLLF' (L=Gated DeltaNet, F=full attention); "
                             "overrides --linear-attn-ratio")
    parser.add_argument("--linear-attn-impl", default="chunk",
                        choices=["chunk", "recurrent"],
                        help="Gated DeltaNet sequence kernel (chunkwise "
                             "parallel for training, recurrent for debugging)")
    parser.add_argument("--linear-attn-chunk-size", type=int, default=64,
                        help="chunk size for the chunkwise Gated DeltaNet path")
    parser.add_argument("--linear-attn-conv-kernel", type=int, default=4,
                        help="causal short-convolution kernel size in each "
                             "Gated DeltaNet layer (1 disables the conv)")
    parser.add_argument("--speedrun-tricks", action="store_true",
                        help="enable the modded-nanogpt style preset: "
                             "smear gate + U-Net skips + bigram hash")
    parser.add_argument("--smear-gate", action="store_true",
                        help="mix the previous token embedding with a learned "
                             "per-channel gate (zero-init)")
    parser.add_argument("--unet-skips", action="store_true",
                        help="add zero-init symmetric encoder->decoder skip "
                             "connections between transformer blocks")
    parser.add_argument("--bigram-hash", action="store_true",
                        help="add a causal hashed bigram embedding to the "
                             "token embedding")
    parser.add_argument("--bigram-buckets", type=int, default=2048,
                        help="number of hashed bigram embedding buckets "
                             "(default 2048; only used with --bigram-hash)")
    parser.add_argument("--qk-conv", choices=QK_CONV_MODES, default="none",
                        help="opt-in attention-internal causal depthwise "
                             "short conv (kernel 4, zero-initialized, 3D "
                             "weights on AdamW) on projected q/k/v: 'none' "
                             "(default, off/bit-identical baseline), 'qkv' "
                             "(conv on q, k and v) or 'qk' (conv on q and k "
                             "only); requires --modern-block, --causal-sdpa, "
                             "dense full-attention layers and no "
                             "hybrid/TTT/speedrun flags")
    parser.add_argument("--ddp", action="store_true",
                        help="manual-gradient DDP; launch with torchrun")
    parser.add_argument("--grad-bucket", action="store_true",
                        help="all-reduce one flattened gradient buffer instead "
                             "of one NCCL call per parameter")
    parser.add_argument("--init", default="",
                        help="initialize weights from a checkpoint/model.pt and "
                             "start a fresh optimizer/schedule")
    parser.add_argument("--hf-ckpt-repo", default="",
                        help="private HF model repo for checkpoint sync; "
                             "downloads model.pt on resume and uploads after "
                             "every save (requires HF_TOKEN)")
    parser.add_argument("--total-steps", type=int, default=0,
                        help="override the total schedule length (0 = steps or "
                             "the resumed checkpoint value)")
    return parser


def main() -> int:
    parser = build_parser()
    args = parser.parse_args()
    if args.init and args.resume:
        raise SystemExit("--init and --resume are mutually exclusive")
    if args.optimizer == "muon":
        if not 0.0 <= args.muon_momentum < 1.0:
            raise SystemExit("--muon-momentum must be in [0, 1)")
        if args.muon_ns_steps < 1:
            raise SystemExit("--muon-ns-steps must be >= 1")
        if args.muon_lr <= 0:
            raise SystemExit("--muon-lr must be > 0")
        if args.muon_wd is not None and args.muon_wd < 0:
            raise SystemExit("--muon-wd must be >= 0")
    if args.qk_conv != "none":
        if args.arch == "modern-deltanet" or args.modern_deltanet:
            raise SystemExit(
                "--qk-conv is not supported with --modern-deltanet")
        if float(args.linear_attn_ratio) != 0.0 \
                or str(args.hybrid_layers).strip():
            raise SystemExit(
                "--qk-conv is only supported on dense full-attention layers "
                "(no --linear-attn-ratio/--hybrid-layers)")
        if (args.memory_module != "none"
                or bool(str(args.ttt_layers).strip())
                or int(args.ttt_every) != 0
                or args.ttt_mode != "residual"
                or int(args.ttt_chunk) != 32
                or int(args.ttt_heads) != 0
                or float(args.ttt_eps) != 1e-6
                or bool(args.ttt_no_learnable_init)):
            raise SystemExit(
                "--qk-conv is not supported with TTT memory flags")
        if (args.speedrun_tricks or args.smear_gate or args.unet_skips
                or args.bigram_hash):
            raise SystemExit(
                "--qk-conv is not supported with speedrun trick flags")
        if not (args.modern_block or args.arch == "modern"):
            raise SystemExit("--qk-conv requires --modern-block")
        if not args.causal_sdpa:
            raise SystemExit("--qk-conv requires --causal-sdpa")

    corpus = ROOT / args.corpus
    data = np.memmap(corpus, dtype=np.uint16, mode="r")
    if len(data) < args.seq + 1:
        raise SystemExit("corpus is shorter than one sequence")
    device = torch.device("cuda" if torch.cuda.is_available() else "cpu")
    if device.type != "cuda":
        raise SystemExit("this trainer expects CUDA")
    ddp = bool(args.ddp)
    if ddp:
        rank = int(os.environ.get("RANK", "0"))
        world = int(os.environ.get("WORLD_SIZE", "1"))
        local_rank = int(os.environ.get("LOCAL_RANK", "0"))
        if world < 2:
            raise SystemExit("--ddp requires torchrun with >=2 processes")
        dist.init_process_group("nccl")
        torch.cuda.set_device(local_rank)
        device = torch.device(f"cuda:{local_rank}")
    else:
        rank, world, local_rank = 0, 1, 0
    rng = np.random.default_rng(args.seed)
    torch.manual_seed(args.seed)
    sampler = ChunkSampler(len(data), args.seq, args.seed + rank * 1009)
    use_checkpoint = not args.no_checkpoint
    out = ROOT / args.out
    out.mkdir(parents=True, exist_ok=True)
    if (args.hf_ckpt_repo and args.resume
            and not (out / "model.pt").exists()):
        if rank == 0:
            hf_download_checkpoint(out, args.hf_ckpt_repo)
        if ddp:
            dist.barrier()

    init_checkpoint = None
    resume_checkpoint = None
    if args.init:
        init_path = Path(args.init)
        if not init_path.is_absolute():
            init_path = ROOT / init_path
        init_checkpoint = torch.load(init_path, map_location=device,
                                     weights_only=False)
    if args.resume and (out / "model.pt").exists():
        resume_checkpoint = torch.load(out / "model.pt",
                                       map_location=device,
                                       weights_only=False)
    ttt_kwargs = _ttt_kwargs(args)
    source_cfg = None
    if resume_checkpoint is not None:
        source_cfg = resume_checkpoint.get("config")
    elif init_checkpoint is not None:
        source_cfg = init_checkpoint.get("config")
    cli_ttt = (args.memory_module == "ttt"
               or bool(args.ttt_layers.strip())
               or args.ttt_every > 0)
    if source_cfg is not None and not cli_ttt:
        src = _ttt_config_from_checkpoint(source_cfg, args.heads)
        if src.get("enabled"):
            ttt_kwargs = {
                "ttt_layers": list(src["layers"]),
                "ttt_every": 0,
                "ttt_mode": src["mode"],
                "ttt_chunk": src["chunk"],
                "ttt_heads": src["heads"],
                "ttt_eps": src["eps"],
                "ttt_learnable_init": src["learnable_init"],
            }
    modern = bool(args.modern_block or args.arch == "modern")
    modern_deltanet = bool(args.modern_deltanet
                           or args.arch == "modern-deltanet")
    model = TransformerLM(8192, args.dim, args.layers, args.heads, args.ff,
                          max_seq=args.seq,
                          causal_sdpa=args.causal_sdpa,
                          modern_block=modern,
                          modern_deltanet=modern_deltanet,
                          rope=args.rope, rmsnorm=args.rmsnorm,
                          swiglu=args.swiglu, qk_norm=args.qk_norm,
                          value_residual=args.value_residual,
                          gated_attn=args.gated_attn,
                          logit_softcap=args.logit_softcap,
                          **_hybrid_kwargs(args),
                          speedrun_tricks=args.speedrun_tricks,
                          smear_gate=args.smear_gate,
                          unet_skips=args.unet_skips,
                          bigram_hash=args.bigram_hash,
                          bigram_buckets=args.bigram_buckets,
                          qk_conv=args.qk_conv,
                          **ttt_kwargs).to(device)
    if source_cfg is not None:
        expected_ttt = _ttt_config_from_checkpoint(source_cfg, args.heads)
        if expected_ttt != model.ttt_config:
            raise SystemExit(
                "checkpoint TTT config does not match requested model: "
                f"checkpoint={expected_ttt} requested={model.ttt_config}")
        expected_hybrid = _hybrid_signature_from_checkpoint(
            source_cfg, args.layers)
        if expected_hybrid != _hybrid_signature(model):
            raise SystemExit(
                "checkpoint hybrid config does not match requested model: "
                f"checkpoint={expected_hybrid} requested={_hybrid_signature(model)}")
        mismatch = architecture_mismatch(
            source_cfg, model.config_dict())
        if mismatch:
            raise SystemExit(
                "checkpoint architecture mismatch for: "
                + ", ".join(mismatch)
                + "; pass the same architecture flags as the checkpoint")
    for ck_label, ck_obj in (("resume", resume_checkpoint),
                             ("init", init_checkpoint)):
        if ck_obj is not None:
            qk_problems = qk_conv_checkpoint_problems(
                ck_obj, model.config_dict())
            if qk_problems:
                raise SystemExit(
                    f"checkpoint qk_conv metadata mismatch ({ck_label}): "
                    + "; ".join(qk_problems))
    params = sum(p.numel() for p in model.parameters())
    optimizer = build_optimizer(
        model, args.optimizer, lr=args.lr, betas=ADAMW_BETAS,
        eps=ADAMW_EPS, weight_decay=ADAMW_WEIGHT_DECAY,
        muon_lr=args.muon_lr, muon_momentum=args.muon_momentum,
        muon_ns_steps=args.muon_ns_steps,
        muon_nesterov=not args.muon_no_nesterov,
        muon_weight_decay=args.muon_wd, muon_scale=args.muon_scale)
    scaler = torch.amp.GradScaler("cuda", enabled=True)
    start_step = 0
    total_steps = args.steps
    seen = 0
    if args.init:
        checkpoint = init_checkpoint
        try:
            model.load_state_dict(checkpoint["state"])
        except RuntimeError as exc:
            raise SystemExit(
                f"--init state_dict mismatch for {init_path}: {exc}") from exc
        print(json.dumps({"initialized": str(init_path),
                          "source_step": checkpoint.get("step"),
                          "source_tokens": checkpoint.get("seen")}), flush=True)
    if resume_checkpoint is not None:
        checkpoint = resume_checkpoint
        check_resume_architecture(
            checkpoint.get("config", {}), model.config_dict())
        check_resume_optimizer(checkpoint, args.optimizer, args=args)
        model.load_state_dict(checkpoint["state"])
        if checkpoint.get("optimizer"):
            optimizer.load_state_dict(checkpoint["optimizer"])
        if checkpoint.get("scaler"):
            scaler.load_state_dict(checkpoint["scaler"])
        start_step = int(checkpoint.get("step", 0))
        total_steps = int(checkpoint.get("total_steps", args.steps))
        seen = int(checkpoint.get("seen", 0)) // world
        states = checkpoint.get("samplers")
        if states and rank < len(states):
            sampler.load(states[rank])
        elif checkpoint.get("sampler"):
            sampler.load(checkpoint["sampler"])
        rngs = checkpoint.get("torch_rngs")
        if rngs and rank < len(rngs):
            state = rngs[rank]
            torch.set_rng_state(state.cpu() if hasattr(state, "cpu") else state)
        elif checkpoint.get("torch_rng") is not None:
            state = checkpoint["torch_rng"]
            if isinstance(state, (list, tuple)):
                state = state[rank if rank < len(state) else 0]
            if hasattr(state, "cpu"):
                state = state.cpu()
            torch.set_rng_state(state)
        print(json.dumps({"resumed": str(out / "model.pt"),
                          "step": start_step, "total_steps": total_steps,
                          "seen": seen}), flush=True)
    elif args.resume and rank == 0:
        print(json.dumps({"resume": "no_checkpoint",
                          "path": str(out / "model.pt"),
                          "detail": "starting fresh"}), flush=True)
    if args.total_steps:
        total_steps = int(args.total_steps)
    if total_steps <= start_step:
        raise SystemExit("total_steps must exceed the resumed step")
    log = None
    if rank == 0:
        log = (out / "train_log.jsonl").open(
            "a" if start_step else "w", encoding="utf-8", newline="\n")
        meta = optimizer_metadata(args)
        run_config = {"params": params, "dim": args.dim,
                      "layers": args.layers, "seq": args.seq,
                      "layer_types": model.layer_types,
                      "linear_attn_impl": args.linear_attn_impl,
                      "architecture": model.config_dict(),
                      "corpus_tokens": int(len(data)),
                      "chunks": len(sampler.train),
                      "val_chunks": len(sampler.val),
                      "total_steps": total_steps,
                      "optimizer": meta["optimizer_name"]}
        if meta["optimizer_config"]:
            run_config.update(meta["optimizer_config"])
        print(json.dumps(run_config), flush=True)

    def sample():
        xs, ys = [], []
        for _ in range(args.batch):
            start = sampler.next_start()
            ids = np.asarray(data[start:start + args.seq + 1], dtype=np.int64)
            xs.append(torch.from_numpy(ids[:-1]).unsqueeze(0))
            ys.append(torch.from_numpy(ids[1:]).unsqueeze(0))
        return torch.cat(xs).to(device), torch.cat(ys).to(device)

    def save(step: int) -> None:
        sampler_states = [None] * world
        rng_states = [None] * world
        if ddp:
            dist.all_gather_object(sampler_states, sampler.state())
            dist.all_gather_object(rng_states, torch.get_rng_state())
            scale = torch.tensor([scaler.get_scale()], device=device)
            low, high = scale.clone(), scale.clone()
            dist.all_reduce(low, op=dist.ReduceOp.MIN)
            dist.all_reduce(high, op=dist.ReduceOp.MAX)
            if float(low) != float(high):
                print(json.dumps({"abort": "scaler_scale_mismatch",
                                  "min": float(low), "max": float(high),
                                  "step": step}), flush=True)
                raise SystemExit(2)
        else:
            sampler_states = [sampler.state()]
            rng_states = [torch.get_rng_state()]
        if rank == 0:
            meta = optimizer_metadata(args)
            saved_optimizer_config = checkpoint_optimizer_config(
                args, optimizer)
            payload = {
                "config": model.config_dict(),
                "state": model.state_dict(), "step": step,
                "total_steps": total_steps, "seen": seen * world,
                "warmup": args.warmup, "base_lr": args.lr,
                "optimizer_name": meta["optimizer_name"],
                "optimizer_config": saved_optimizer_config,
                "optimizer": optimizer.state_dict(),
                "scaler": scaler.state_dict(),
                "sampler": sampler.state(),
                "samplers": sampler_states,
                "torch_rng": torch.get_rng_state(),
                "torch_rngs": rng_states,
            }
            qk_meta = qk_conv_checkpoint_metadata(model)
            if qk_meta is not None:
                payload["qk_conv"] = qk_meta
            atomic_save(out / "model.pt", payload)
            if args.hf_ckpt_repo:
                try:
                    hf_upload_checkpoint(out, args.hf_ckpt_repo, step)
                except Exception as exc:  # noqa: BLE001 - keep training
                    print(json.dumps({"hf_upload_error":
                                      type(exc).__name__, "step": step}),
                          flush=True)
        if ddp:
            dist.barrier()

    model.train()
    t0 = time.time()
    last_log_time = t0
    last_log_tokens = seen * world
    step = start_step
    for step in range(start_step, total_steps):
        lr = lr_at(step, total_steps, args.lr, args.warmup)
        if args.optimizer == "muon":
            muon_lr = lr_at(step, total_steps, args.muon_lr, args.warmup)
            for group in optimizer.param_groups:
                group["lr"] = muon_lr if group.get("use_muon") else lr
        else:
            for group in optimizer.param_groups:
                group["lr"] = lr
        optimizer.zero_grad(set_to_none=True)
        total_loss = 0.0
        for _ in range(args.grad_accum):
            x, y = sample()
            with torch.amp.autocast("cuda", dtype=torch.float16):
                logits = (forward_checkpointed(model, x) if use_checkpoint
                          else model(x))
                loss = torch.nn.functional.cross_entropy(
                    logits.reshape(-1, logits.size(-1)), y.reshape(-1))
            scaler.scale(loss / args.grad_accum).backward()
            total_loss += float(loss.detach())
            seen += args.batch * args.seq
        if ddp:
            # Average scaled gradients before unscaling so every rank sees the
            # same values and makes the same inf/NaN decision inside
            # scaler.step(). Doing this after unscale_ let one rank skip while
            # another stepped, which diverged the shards and produced NaN
            # weights in the 2xT4 run (step 10,000).
            if args.grad_bucket:
                grads = [p.grad for p in model.parameters()
                         if p.grad is not None]
                flat = torch._utils._flatten_dense_tensors(grads)
                dist.all_reduce(flat, op=dist.ReduceOp.SUM)
                flat.div_(world)
                for grad, synced in zip(
                        grads,
                        torch._utils._unflatten_dense_tensors(flat, grads)):
                    grad.copy_(synced)
                del flat, grads
            else:
                for param in model.parameters():
                    if param.grad is not None:
                        dist.all_reduce(param.grad, op=dist.ReduceOp.SUM)
                        param.grad.div_(world)
        scaler.unscale_(optimizer)
        torch.nn.utils.clip_grad_norm_(model.parameters(), 1.0)
        scaler.step(optimizer)
        scaler.update()
        do_val = bool(args.val_every) and (step + 1) % args.val_every == 0
        value = None
        if do_val:
            if rank == 0:
                value = round(val_loss(model, data, sampler.val, args.seq,
                                       device, use_checkpoint=use_checkpoint), 4)
            bad_val = torch.tensor(
                [0 if value is None or math.isfinite(value) else 1],
                device=device)
            if ddp:
                dist.all_reduce(bad_val, op=dist.ReduceOp.MAX)
            if bool(bad_val.item()):
                print(json.dumps({"abort": "non_finite_val_loss",
                                  "step": step + 1, "val_loss": value}),
                      flush=True)
                raise SystemExit(2)
        if ddp:
            loss_tensor = torch.tensor(total_loss / args.grad_accum,
                                       device=device)
            dist.all_reduce(loss_tensor, op=dist.ReduceOp.SUM)
            loss_tensor /= world
            mean_loss = float(loss_tensor)
        else:
            mean_loss = total_loss / args.grad_accum
        bad_loss = torch.tensor(
            [0 if math.isfinite(mean_loss) else 1], device=device)
        if ddp:
            dist.all_reduce(bad_loss, op=dist.ReduceOp.MAX)
        if bool(bad_loss.item()):
            print(json.dumps({"abort": "non_finite_train_loss",
                              "step": step + 1, "loss": mean_loss}),
                  flush=True)
            raise SystemExit(2)
        if rank == 0 and (step % args.log_every == 0
                          or step == total_steps - 1):
            elapsed = time.time() - t0
            now = time.time()
            interval_tokens = seen * world - last_log_tokens
            interval_s = max(now - last_log_time, 1e-9)
            row = {"step": step + 1, "loss": round(mean_loss, 4),
                   "lr": round(lr, 8), "tokens": seen * world,
                   "tok_s": round(interval_tokens / interval_s, 1),
                   "elapsed_s": round(elapsed, 1)}
            last_log_time = now
            last_log_tokens = seen * world
            if value is not None:
                row["val_loss"] = value
            print(json.dumps(row), flush=True)
            if log is not None:
                log.write(json.dumps(row) + "\n")
                log.flush()
        elif rank == 0 and value is not None:
            row = {"step": step + 1, "val_loss": value}
            print(json.dumps(row), flush=True)
            if log is not None:
                log.write(json.dumps(row) + "\n")
                log.flush()
        if (step + 1) % args.save_every == 0 or step == total_steps - 1:
            save(step + 1)
        if args.max_tokens and seen * world >= args.max_tokens:
            break
    if log is not None:
        log.close()
    if (step + 1) % args.save_every != 0 and step != total_steps - 1:
        save(step + 1)
    if ddp:
        dist.barrier()
        dist.destroy_process_group()
    print(json.dumps({"saved": str(out / "model.pt"),
                      "steps": step + 1, "tokens": seen * world}), flush=True)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
