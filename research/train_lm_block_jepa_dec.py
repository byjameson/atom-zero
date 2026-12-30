"""Dense from-scratch LM trainer with LC-BLJ (Round21) sibling path.

Additive sibling of ``research/train_lm_block_jepa.py`` (frozen Round20) and
``research/train_dense_lm.py`` for the JEPA Round21 Stage 0 local pilot
(P15 Modern+Muon, 4 arms x 3 fresh seeds).  It preserves the default-off
baseline and Round20 BLJ paths bit-exactly:

* ``--jepa-mode none`` (default) is the CE-only P15 baseline: no head, no
  head optimizer, no extra RNG, baseline-key-exact payload/log and
  bit-identical checkpoint bytes vs frozen Round20/Round19 base.
* ``--jepa-mode block_next`` is the exact frozen Round20 BLJ ``block_dyn``
  path (BlockJepaHead, no decoder, Round20 ``jepa_block.config.v1`` payload):
  useful as the same-seed ``blj_only`` control replicate and bit-identical
  to frozen ``research/train_lm_block_jepa.py``.
* ``--jepa-mode {block_dec_next,block_dec_perm}`` (Round21 LC-BLJ):

    m_k        = mean-pool final h=model.ln(trunk(x)) over 32-token blocks
    z_k        = E(m_k)                      (E: Linear(384->64)+LayerNorm(64))
    pred_{k+1} = Linear(64->64)(GRU(64->64)(z_0..z_{S-2}))  (block-causal)
    z*_{k+1}   = stopgrad(E_ema(m_{k+1}))    (E_ema: EMA decay 0.996, frozen)
    logits_D   = F.linear(D(pred_{k+1}), tok_weight.detach())  (D: 64->384)
    L          = CE + 1.0 * L_block + 0.1 * SIGReg(z_pred_valid)
                   + 0.1 * L_dec_bag

where ``L_block`` is mean_valid SmoothL1(pred, target, beta=1.0),
``L_dec_bag`` is the per-valid-pair vocabulary cross entropy averaged over
the 32 EOS-free next-block target token ids (labels only), and pairs
containing any END_ID=2 block are masked out (both blocks must be EOS-free).
The decoder owns no embedding parameters and ``tok_weight`` is detached.
The head has its own AdamW optimizer (lr 6e-4, betas .9/.95, eps 1e-8,
wd 0.1, grad clip 1.0, same warmup+cosine shape as trunk), is excluded from
the Muon/trunk optimizer, and updates the frozen EMA projector after every
optimizer step.

Usage (Stage 0 runner builds these commands):
  python research/train_lm_block_jepa_dec.py --corpus data/corpus_v6_shard_1gb.bin \
    --out artifacts/jepa_round21_stage0/lc_dyn_s20270451/ckpt ... \
    --jepa-mode block_dec_next --jepa-dec-weight 0.1 --jepa-weight 1.0 \
    --jepa-sigreg-weight 0.1 --block-size 32 --proj-dim 64 --pred-hidden 64 \
    --ema-decay 0.996
"""
from __future__ import annotations

import argparse
import json
import math
import os
import sys
import time
from pathlib import Path

import numpy as np
import torch
import torch.distributed as dist  # noqa: F401  (parity with baseline CLI)
import torch.utils.checkpoint

ROOT = Path(__file__).resolve().parents[1]
for _p in (str(ROOT), str(ROOT / "src")):
    if _p not in sys.path:
        sys.path.insert(0, _p)

from atomzero.jepa_block import (  # noqa: E402
    DEFAULT_EMA_DECAY,
    DEFAULT_JEPA_WEIGHT,
    DEFAULT_SIGREG_WEIGHT,
    END_ID,
    JEPA_HEAD_SEED_OFFSET,
    SIGREG_DIRECTIONS,
    SIGREG_DIRECTION_SEED,
    SIGREG_KNOTS,
    SIGREG_T_MAX,
    block_jepa_loss,
    build_block_head,
    count_all_params,
    count_ema_params,
    count_trainable_params,
    head_param_counts,
)
from atomzero.jepa_block_dec import (  # noqa: E402
    DEFAULT_DEC_WEIGHT,
    block_dec_jepa_loss,
    build_block_dec_head,
    decoder_param_count,
    head_dec_param_counts,
)
from atomzero.muon import build_optimizer  # noqa: E402
from atomzero.transformer import TransformerLM  # noqa: E402
from research.train_dense_lm import (  # noqa: E402
    ADAMW_BETAS,
    ADAMW_EPS,
    ADAMW_WEIGHT_DECAY,
    ChunkSampler,
    _hybrid_kwargs,
    _hybrid_signature,
    _hybrid_signature_from_checkpoint,
    _ttt_config_from_checkpoint,
    _ttt_kwargs,
    architecture_mismatch,
    atomic_save,
    checkpoint_optimizer_config,
    check_resume_architecture,
    check_resume_optimizer,
    forward_checkpointed,
    forward_checkpointed_with_hidden,
    lr_at,
    optimizer_metadata,
    val_loss,
)
from atomzero.jepa_lm import hash_state_dict  # noqa: E402
from research import train_lm_block_jepa as _r20_trainer  # noqa: E402

# LC-BLJ (Round21) additive trainer flags.
JEPA_DEC_MODES = ("none", "block_next", "block_dec_next", "block_dec_perm")
JEPA_MODES = JEPA_DEC_MODES
JEPA_MODE_TO_VARIANT = {
    "block_next": "block_dyn",
    "block_dec_next": "lc_dyn",
    "block_dec_perm": "lc_perm",
}
JEPA_BLOCK_MODES = ("block_next", "block_dec_next", "block_dec_perm")
JEPA_LC_MODES = ("block_dec_next", "block_dec_perm")
JEPA_ALLOWED_WEIGHTS = (1.0,)
JEPA_DEFAULT_WEIGHT = DEFAULT_JEPA_WEIGHT
JEPA_DEFAULT_SIGREG_WEIGHT = DEFAULT_SIGREG_WEIGHT
JEPA_ALLOWED_SIGREG_WEIGHTS = (0.1,)
JEPA_ALLOWED_BLOCK_SIZES = (32,)
JEPA_DEFAULT_BLOCK_SIZE = 32
JEPA_ALLOWED_PROJ_DIMS = (64,)
JEPA_DEFAULT_PROJ_DIM = 64
JEPA_ALLOWED_PRED_HIDDENS = (64,)
JEPA_DEFAULT_PRED_HIDDEN = 64
JEPA_ALLOWED_EMA_DECAYS = (0.996,)
JEPA_DEFAULT_EMA_DECAY = DEFAULT_EMA_DECAY
JEPA_ALLOWED_DEC_WEIGHTS = (DEFAULT_DEC_WEIGHT,)
JEPA_DEFAULT_DEC_WEIGHT = DEFAULT_DEC_WEIGHT
JEPA_HEAD_LR = 6e-4
JEPA_HEAD_GRAD_CLIP = 1.0
JEPA_SCHEMA = "atomzero.jepa_block.config.v1"
JEPA_DEC_SCHEMA = "atomzero.jepa_block_dec.config.v1"


def _finite_float_arg(value, name: str) -> float:
    if (isinstance(value, bool) or not isinstance(value, (int, float))
            or not math.isfinite(float(value))):
        raise ValueError(f"{name} must be a finite number")
    return float(value)


def _exact_float_member(value, allowed, name: str) -> float:
    val = _finite_float_arg(value, name)
    for want in allowed:
        if val == float(want):
            return val
    raise ValueError(f"{name} must be exactly {list(allowed)}")


def resolve_jepa_config(args) -> dict:
    """Validate additive LC-BLJ CLI flags fail-closed.

    ``--jepa-mode none`` and ``--jepa-mode block_next`` delegate to the frozen
    Round20 resolver so their configs are byte-for-byte identical; both reject
    ``--jepa-dec-weight`` (decoder flags belong only to LC modes).
    ``block_dec_next`` / ``block_dec_perm`` require exactly
    ``--jepa-dec-weight 0.1`` plus the frozen Round20 block flags.
    """
    mode = str(getattr(args, "jepa_mode", "none"))
    if mode not in JEPA_DEC_MODES:
        raise ValueError(f"unknown --jepa-mode {mode!r}")
    dec_weight_raw = getattr(args, "jepa_dec_weight", None)
    if mode in ("none", "block_next"):
        if dec_weight_raw is not None:
            raise ValueError(
                f"--jepa-mode {mode} rejects --jepa-dec-weight")
        return _r20_trainer.resolve_jepa_config(args)

    weight = _exact_float_member(
        getattr(args, "jepa_weight", JEPA_DEFAULT_WEIGHT),
        JEPA_ALLOWED_WEIGHTS, "--jepa-weight")
    beta = _exact_float_member(
        getattr(args, "jepa_sigreg_weight", JEPA_DEFAULT_SIGREG_WEIGHT),
        JEPA_ALLOWED_SIGREG_WEIGHTS, "--jepa-sigreg-weight")
    if dec_weight_raw is None:
        raise ValueError(
            f"--jepa-mode {mode} requires --jepa-dec-weight 0.1")
    dec_weight = _exact_float_member(
        dec_weight_raw, JEPA_ALLOWED_DEC_WEIGHTS, "--jepa-dec-weight")
    block_size = getattr(args, "block_size", JEPA_DEFAULT_BLOCK_SIZE)
    proj_dim = getattr(args, "proj_dim", JEPA_DEFAULT_PROJ_DIM)
    pred_hidden = getattr(args, "pred_hidden", JEPA_DEFAULT_PRED_HIDDEN)
    ema_decay = getattr(args, "ema_decay", JEPA_DEFAULT_EMA_DECAY)
    for value, name in ((block_size, "--block-size"),
                        (proj_dim, "--proj-dim"),
                        (pred_hidden, "--pred-hidden")):
        if isinstance(value, bool) or not isinstance(value, int):
            raise ValueError(f"{name} must be an integer")
    if block_size not in JEPA_ALLOWED_BLOCK_SIZES:
        raise ValueError(
            f"--block-size must be exactly {list(JEPA_ALLOWED_BLOCK_SIZES)}")
    if proj_dim not in JEPA_ALLOWED_PROJ_DIMS:
        raise ValueError(
            f"--proj-dim must be exactly {list(JEPA_ALLOWED_PROJ_DIMS)}")
    if pred_hidden not in JEPA_ALLOWED_PRED_HIDDENS:
        raise ValueError(
            f"--pred-hidden must be exactly {list(JEPA_ALLOWED_PRED_HIDDENS)}")
    ema_decay = _exact_float_member(
        ema_decay, JEPA_ALLOWED_EMA_DECAYS, "--ema-decay")
    dim = int(getattr(args, "dim"))
    seed = int(getattr(args, "seed"))
    warmup = int(getattr(args, "warmup", 0))
    seq = int(getattr(args, "seq", 512))
    ddp = bool(getattr(args, "ddp", False))
    if ddp:
        raise ValueError(
            "--jepa-mode other than none is not supported with --ddp")
    if seq <= 0 or seq % block_size != 0:
        raise ValueError(
            f"--seq {seq} must be divisible by --block-size {block_size}")
    blocks_per_window = seq // block_size
    if blocks_per_window < 2:
        raise ValueError("--seq must contain at least 2 blocks")
    if dim < 1:
        raise ValueError("--dim must be >= 1")
    counts = head_dec_param_counts(dim, proj_dim, pred_hidden)
    variant = JEPA_MODE_TO_VARIANT[mode]
    if mode == "block_dec_perm":
        objective = (
            "CE + 1.0 * L_block + 0.1 * SIGReg(z_pred_valid) + "
            "0.1 * L_dec_bag (permuted batch-row next-block EMA and bag "
            "targets)")
        perm_target = (
            "block latent z*_{k+1} and next-block decoder bag ids of batch "
            "row (b+1)%B; valid mask from row b")
    else:
        objective = (
            "CE + 1.0 * L_block + 0.1 * SIGReg(z_pred_valid) + "
            "0.1 * L_dec_bag")
        perm_target = None
    return {
        "schema": JEPA_DEC_SCHEMA,
        "mode": mode,
        "variant": variant,
        "block_size": int(block_size),
        "blocks_per_window": int(blocks_per_window),
        "next_block_pairs": int(blocks_per_window - 1),
        "trunk_dim": int(dim),
        "proj_dim": int(proj_dim),
        "pred_hidden": int(pred_hidden),
        "smooth_l1_beta": 1.0,
        "ema_decay": float(ema_decay),
        "jepa_weight": float(weight),
        "sigreg_weight": float(beta),
        "decoder_weight": float(dec_weight),
        "sigreg": {
            "function": "atomzero.jepa.sigreg",
            "directions": int(SIGREG_DIRECTIONS),
            "direction_seed": int(SIGREG_DIRECTION_SEED),
            "knots": int(SIGREG_KNOTS),
            "t_max": float(SIGREG_T_MAX),
            "input": "pred_valid_block_latents",
        },
        "head_enabled": True,
        "head": {
            "trunk_dim": int(counts["trunk_dim"]),
            "proj_dim": int(counts["proj_dim"]),
            "pred_hidden": int(counts["pred_hidden"]),
            "projector_params": int(counts["projector_params"]),
            "predictor_params": int(counts["predictor_params"]),
            "decoder_params": int(counts["decoder_params"]),
            "head_trainable_params": int(counts["head_trainable_params"]),
            "ema_projector_params": int(counts["ema_projector_params"]),
            "head_total_params_incl_frozen": int(
                counts["head_total_params_incl_frozen"]),
            "blj_head_trainable_params": int(
                counts["blj_head_trainable_params"]),
        },
        "head_init_seed": int(seed + JEPA_HEAD_SEED_OFFSET),
        "head_init": (
            "normal(0,0.02) Linear/GRU/decoder weights, zero bias, "
            "LayerNorm affine weight=1/bias=0; EMA projector exact copy of "
            "online projector; separate torch.Generator; global RNG "
            "preserved"),
        "head_optimizer": {
            "name": "AdamW",
            "lr": float(JEPA_HEAD_LR),
            "betas": [float(b) for b in ADAMW_BETAS],
            "eps": float(ADAMW_EPS),
            "weight_decay": float(ADAMW_WEIGHT_DECAY),
            "schedule": ("lr_at(step,total_steps,6e-4,warmup): same "
                         "warmup+cosine shape as trunk"),
            "warmup": int(warmup),
            "param_count": int(counts["head_trainable_params"]),
            "group_count": 1,
            "excluded_from_muon": True,
            "grad_clip_norm": float(JEPA_HEAD_GRAD_CLIP),
            "head_params_excluded_from_trunk_optimizer": True,
            "ema_projector_excluded": True,
        },
        "ema_update": (
            "after each optimizer step: target = 0.996 * target + 0.004 * "
            "online (all projector params incl LayerNorm); frozen, "
            "stop-gradient"),
        "eos_id": int(END_ID),
        "block_valid_mask": (
            "pair (k,k+1) valid iff neither block_size-token block k nor "
            "block k+1 in x contains END_ID(2); both blocks of a pair must be "
            "EOS-free"),
        "block_pooling": (
            "m_k = mean over block_size tokens of final normalized hidden "
            "h=model.ln(trunk(x)) within block k; no parameters"),
        "target": "z*_{k+1}=stopgrad(E_ema(m_{k+1}))",
        "prediction_rule": (
            "z_k=E(m_k) for k=0..S-2; GRU(input=64,hidden=64,batch_first=True) "
            "over z_0..z_{S-2}; Linear(64->64) predicts block k+1; no future "
            "token ids/embedding input"),
        "stop_gradient": True,
        "future_token_ids_input": False,
        "objective": objective,
        "perm_target": perm_target,
        "decoder": {
            "architecture": (
                "Linear(proj_dim->trunk_dim,bias) + "
                "F.linear(D(pred), tok_weight.detach())"),
            "decoder_params": int(counts["decoder_params"]),
            "weight": float(dec_weight),
            "logits": "F.linear(D(pred_{k+1}), tok_weight.detach())",
            "loss": (
                "mean over valid pairs and 32 next-block target tokens of "
                "cross-entropy of one V-way logits vector per pred_{k+1} "
                "against x[b, block_size*(k+1):block_size*(k+2)] "
                "(EOS-free by mask; labels only)"),
            "target_ids": (
                "x[b, block_size*(k+1):block_size*(k+2)] (32 tokens, labels "
                "only)"),
            "target_normalization": (
                "E_ema target includes LayerNorm(64); no extra L2 "
                "normalization; decoder consumes raw predictor output"),
            "embedding_params": False,
            "tok_weight_detached": True,
            "perm_bag_target": (
                "next-block token ids of batch row (b+1)%B; valid mask "
                "stays row b" if mode == "block_dec_perm" else None),
        },
    }


def jepa_config_mismatch(saved, current: dict) -> list[str]:
    if not isinstance(saved, dict):
        return ["jepa_config"]
    bad = []
    for key in sorted(set(saved) | set(current)):
        if key not in saved or key not in current or saved[key] != current[key]:
            bad.append(f"jepa_config.{key}")
    return bad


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
                        help="optimizer: adamw or muon")
    parser.add_argument("--muon-lr", type=float, default=0.02)
    parser.add_argument("--muon-momentum", type=float, default=0.95)
    parser.add_argument("--muon-ns-steps", type=int, default=5)
    parser.add_argument("--muon-wd", type=float, default=None)
    parser.add_argument("--muon-scale", choices=("standard", "rms"),
                        default="standard")
    parser.add_argument("--muon-no-nesterov", action="store_true")
    parser.add_argument("--warmup", type=int, default=20)
    parser.add_argument("--seed", type=int, default=2026)
    parser.add_argument("--log-every", type=int, default=10)
    parser.add_argument("--save-every", type=int, default=100)
    parser.add_argument("--val-every", type=int, default=0)
    parser.add_argument("--max-tokens", type=int, default=0)
    parser.add_argument("--resume", action="store_true")
    parser.add_argument("--no-checkpoint", action="store_true")
    parser.add_argument("--causal-sdpa", action="store_true")
    parser.add_argument("--arch",
                        choices=("transformer", "modern", "modern-deltanet"),
                        default="transformer")
    parser.add_argument("--modern-block", action="store_true")
    parser.add_argument("--modern-deltanet", action="store_true")
    parser.add_argument("--rope", action="store_true")
    parser.add_argument("--rmsnorm", action="store_true")
    parser.add_argument("--swiglu", action="store_true")
    parser.add_argument("--qk-norm", action="store_true")
    parser.add_argument("--value-residual", action="store_true")
    parser.add_argument("--gated-attn", action="store_true")
    parser.add_argument("--logit-softcap", type=float, default=0.0)
    parser.add_argument("--memory-module", choices=["none", "ttt"],
                        default="none")
    parser.add_argument("--ttt-layers", default="")
    parser.add_argument("--ttt-every", type=int, default=0)
    parser.add_argument("--ttt-mode", choices=["residual", "replace_ffn"],
                        default="residual")
    parser.add_argument("--ttt-chunk", type=int, default=32)
    parser.add_argument("--ttt-heads", type=int, default=0)
    parser.add_argument("--ttt-eps", type=float, default=1e-6)
    parser.add_argument("--ttt-no-learnable-init", action="store_true")
    parser.add_argument("--linear-attn-ratio", "--hybrid-ratio",
                        dest="linear_attn_ratio", type=float, default=0.0)
    parser.add_argument("--hybrid-layers", default="")
    parser.add_argument("--linear-attn-impl", default="chunk",
                        choices=["chunk", "recurrent"])
    parser.add_argument("--linear-attn-chunk-size", type=int, default=64)
    parser.add_argument("--linear-attn-conv-kernel", type=int, default=4)
    parser.add_argument("--speedrun-tricks", action="store_true")
    parser.add_argument("--smear-gate", action="store_true")
    parser.add_argument("--unet-skips", action="store_true")
    parser.add_argument("--bigram-hash", action="store_true")
    parser.add_argument("--bigram-buckets", type=int, default=2048)
    parser.add_argument("--ddp", action="store_true")
    parser.add_argument("--grad-bucket", action="store_true")
    parser.add_argument("--init", default="")
    parser.add_argument("--hf-ckpt-repo", default="")
    parser.add_argument("--total-steps", type=int, default=0)
    parser.add_argument("--device", choices=("auto", "cuda", "cpu"),
                        default="auto")
    parser.add_argument("--jepa-mode", choices=JEPA_DEC_MODES, default="none",
                        help="LC-BLJ training-only objective (none = "
                             "bit-identical baseline; block_next = frozen "
                             "Round20 BLJ control; block_dec_next = lc_dyn; "
                             "block_dec_perm = lc_perm)")
    parser.add_argument("--jepa-weight", type=float, default=JEPA_DEFAULT_WEIGHT,
                        help="L_block weight; frozen allowed value 1.0")
    parser.add_argument("--jepa-sigreg-weight", type=float,
                        default=JEPA_DEFAULT_SIGREG_WEIGHT,
                        help="SIGReg weight; frozen allowed value 0.1")
    parser.add_argument("--jepa-dec-weight", type=float, default=None,
                        help="decoder bag-CE weight; required for "
                             "block_dec_* modes and frozen allowed value 0.1")
    parser.add_argument("--block-size", type=int,
                        default=JEPA_DEFAULT_BLOCK_SIZE,
                        help="tokens per block; frozen allowed value 32")
    parser.add_argument("--proj-dim", type=int, default=JEPA_DEFAULT_PROJ_DIM,
                        help="projector latent dim; frozen allowed value 64")
    parser.add_argument("--pred-hidden", type=int,
                        default=JEPA_DEFAULT_PRED_HIDDEN,
                        help="GRU hidden dim; frozen allowed value 64")
    parser.add_argument("--ema-decay", type=float,
                        default=JEPA_DEFAULT_EMA_DECAY,
                        help="target projector EMA decay; frozen 0.996")
    return parser


def main() -> int:
    parser = build_parser()
    args = parser.parse_args()
    if args.init and args.resume:
        raise SystemExit("--init and --resume are mutually exclusive")
    if args.ddp:
        raise SystemExit(
            "--ddp is not supported by train_lm_block_jepa.py; use "
            "train_dense_lm.py for baseline DDP runs")
    if args.optimizer == "muon":
        if not 0.0 <= args.muon_momentum < 1.0:
            raise SystemExit("--muon-momentum must be in [0, 1)")
        if args.muon_ns_steps < 1:
            raise SystemExit("--muon-ns-steps must be >= 1")
        if args.muon_lr <= 0:
            raise SystemExit("--muon-lr must be > 0")
        if args.muon_wd is not None and args.muon_wd < 0:
            raise SystemExit("--muon-wd must be >= 0")
    try:
        jepa_cfg = resolve_jepa_config(args)
    except ValueError as exc:
        raise SystemExit(str(exc)) from exc
    jepa_mode = jepa_cfg["mode"]

    corpus = ROOT / args.corpus
    data = np.memmap(corpus, dtype=np.uint16, mode="r")
    if len(data) < args.seq + 1:
        raise SystemExit("corpus is shorter than one sequence")
    if args.device == "cpu":
        device = torch.device("cpu")
    else:
        device = torch.device("cuda" if torch.cuda.is_available() else "cpu")
        if device.type != "cuda":
            raise SystemExit("this trainer expects CUDA")
    rank = 0
    world = 1
    rng = np.random.default_rng(args.seed)  # noqa: F841 - parity with baseline
    torch.manual_seed(args.seed)
    sampler = ChunkSampler(len(data), args.seq, args.seed)
    use_checkpoint = not args.no_checkpoint
    out = ROOT / args.out
    out.mkdir(parents=True, exist_ok=True)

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
    params = sum(p.numel() for p in model.parameters())
    trunk_params = int(params)
    head = None
    head_optimizer = None
    if jepa_cfg["head_enabled"]:
        if jepa_mode in JEPA_LC_MODES:
            head = build_block_dec_head(
                args.dim, int(jepa_cfg["head"]["proj_dim"]),
                int(jepa_cfg["head"]["pred_hidden"]),
                int(jepa_cfg["head_init_seed"])).to(device)
        else:
            head = build_block_head(
                args.dim, int(jepa_cfg["head"]["proj_dim"]),
                int(jepa_cfg["head"]["pred_hidden"]),
                int(jepa_cfg["head_init_seed"])).to(device)
        head_optimizer = torch.optim.AdamW(
            head.trainable_parameters(), lr=JEPA_HEAD_LR,
            betas=ADAMW_BETAS, eps=ADAMW_EPS,
            weight_decay=ADAMW_WEIGHT_DECAY)
    head_params = count_trainable_params(head) if head is not None else 0
    ema_projector_params = count_ema_params(head) if head is not None else 0
    extra_params_incl_frozen = head_params + ema_projector_params
    total_trainable_params = int(trunk_params + head_params)
    decoder_params = 0
    if jepa_mode in JEPA_LC_MODES and head is not None:
        decoder_params = int(sum(p.numel() for p in head.decoder.parameters()))
    if jepa_mode != "none" and head is not None:
        if head_params != int(jepa_cfg["head"]["head_trainable_params"]):
            raise SystemExit(
                f"JEPA head trainable parameter count {head_params} != "
                f"expected {jepa_cfg['head']['head_trainable_params']}")
        if ema_projector_params != int(
                jepa_cfg["head"]["ema_projector_params"]):
            raise SystemExit(
                f"JEPA EMA projector parameter count {ema_projector_params} "
                f"!= expected {jepa_cfg['head']['ema_projector_params']}")
        if count_all_params(head) != int(
                jepa_cfg["head"]["head_total_params_incl_frozen"]):
            raise SystemExit("JEPA head total parameter count mismatch")
        if jepa_mode in JEPA_LC_MODES and decoder_params != int(
                jepa_cfg["head"]["decoder_params"]):
            raise SystemExit(
                f"JEPA decoder parameter count {decoder_params} != expected "
                f"{jepa_cfg['head']['decoder_params']}")
    initial_trunk_hash = (hash_state_dict(model.state_dict())
                          if jepa_mode != "none" else None)
    optimizer = build_optimizer(
        model, args.optimizer, lr=args.lr, betas=ADAMW_BETAS,
        eps=ADAMW_EPS, weight_decay=ADAMW_WEIGHT_DECAY,
        muon_lr=args.muon_lr, muon_momentum=args.muon_momentum,
        muon_ns_steps=args.muon_ns_steps,
        muon_nesterov=not args.muon_no_nesterov,
        muon_weight_decay=args.muon_wd, muon_scale=args.muon_scale)
    scaler = torch.amp.GradScaler("cuda", enabled=(device.type == "cuda"))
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
        if jepa_mode != "none":
            initial_trunk_hash = hash_state_dict(model.state_dict())
        print(json.dumps({"initialized": str(init_path),
                          "source_step": checkpoint.get("step"),
                          "source_tokens": checkpoint.get("seen")}), flush=True)
    if resume_checkpoint is not None:
        checkpoint = resume_checkpoint
        check_resume_architecture(
            checkpoint.get("config", {}), model.config_dict())
        check_resume_optimizer(checkpoint, args.optimizer, args=args)
        saved_jepa = checkpoint.get("jepa_config")
        if jepa_mode == "none":
            if (isinstance(saved_jepa, dict)
                    and saved_jepa.get("mode") not in (None, "none")):
                raise SystemExit(
                    "cannot resume a JEPA checkpoint with --jepa-mode none: "
                    f"checkpoint mode={saved_jepa.get('mode')!r}")
        else:
            if not isinstance(saved_jepa, dict):
                raise SystemExit(
                    "cannot resume with JEPA mode: checkpoint has no "
                    "jepa_config (baseline checkpoint); pass "
                    "--jepa-mode none or start fresh")
            mismatch_jepa = jepa_config_mismatch(saved_jepa, jepa_cfg)
            if mismatch_jepa:
                raise SystemExit(
                    "resume JEPA config mismatch for: "
                    + ", ".join(mismatch_jepa)
                    + "; pass the same --jepa-mode/--jepa-weight/"
                      "--jepa-sigreg-weight/--block-size/--proj-dim/"
                      "--pred-hidden/--ema-decay/--seed/--dim/--seq flags")
            if head is not None:
                saved_head = checkpoint.get("jepa_head")
                if not isinstance(saved_head, dict):
                    raise SystemExit(
                        "resume JEPA checkpoint missing jepa_head state")
                try:
                    head.load_state_dict(saved_head, strict=True)
                except RuntimeError as exc:
                    raise SystemExit(
                        f"resume jepa_head state mismatch: {exc}") from exc
                saved_head_opt = checkpoint.get("jepa_head_optimizer")
                if not isinstance(saved_head_opt, dict):
                    raise SystemExit(
                        "resume JEPA checkpoint missing jepa_head_optimizer")
                try:
                    head_optimizer.load_state_dict(saved_head_opt)
                except (RuntimeError, ValueError, KeyError) as exc:
                    raise SystemExit(
                        f"resume jepa_head_optimizer mismatch: {exc}") from exc
            elif checkpoint.get("jepa_head") is not None:
                raise SystemExit(
                    "resume JEPA checkpoint has jepa_head but current mode "
                    "has no head")
            saved_initial = checkpoint.get("initial_trunk_hash")
            if not isinstance(saved_initial, str) or len(saved_initial) != 64:
                raise SystemExit(
                    "resume JEPA checkpoint missing valid initial_trunk_hash")
            initial_trunk_hash = saved_initial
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
        if jepa_mode != "none":
            run_config.update({
                "jepa_mode": jepa_mode,
                "jepa_config": jepa_cfg,
                "trunk_params": trunk_params,
                "head_params": head_params,
                "ema_projector_params": ema_projector_params,
                "extra_params_incl_frozen": extra_params_incl_frozen,
                "total_trainable_params": total_trainable_params,
                "head_optimizer": jepa_cfg["head_optimizer"],
            })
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
            if jepa_mode != "none":
                final_trunk_hash = hash_state_dict(model.state_dict())
                trunk_group_meta = {
                    "optimizer": args.optimizer,
                    "param_count": trunk_params,
                    "group_count": len(optimizer.param_groups),
                    "muon_group_count": sum(
                        1 for g in optimizer.param_groups
                        if g.get("use_muon")),
                    "adamw_group_count": sum(
                        1 for g in optimizer.param_groups
                        if not g.get("use_muon")),
                    "base_lr": float(args.lr),
                    "muon_lr": (float(args.muon_lr)
                                if args.optimizer == "muon" else None),
                    "schedule": "lr_at(step,total_steps,base,warmup) cosine",
                    "warmup": int(args.warmup),
                }
                head_group_meta = None
                if head_optimizer is not None:
                    head_group_meta = {
                        "optimizer": "AdamW",
                        "param_count": int(head_params),
                        "group_count": len(head_optimizer.param_groups),
                        "base_lr": float(JEPA_HEAD_LR),
                        "betas": [float(b) for b in ADAMW_BETAS],
                        "eps": float(ADAMW_EPS),
                        "weight_decay": float(ADAMW_WEIGHT_DECAY),
                        "schedule": ("lr_at(step,total_steps,6e-4,warmup) "
                                     "same warmup+cosine shape as trunk"),
                        "warmup": int(args.warmup),
                        "excluded_from_muon": True,
                        "grad_clip_norm": float(JEPA_HEAD_GRAD_CLIP),
                        "ema_projector_params": int(ema_projector_params),
                        "ema_projector_excluded": True,
                        "ema_update": jepa_cfg["ema_update"],
                        "ema_decay": float(jepa_cfg["ema_decay"]),
                    }
                    if jepa_mode in JEPA_LC_MODES:
                        head_group_meta["decoder_params"] = int(
                            decoder_params)
                        head_group_meta["decoder_weight"] = float(
                            jepa_cfg["decoder_weight"])
                payload.update({
                    "jepa_head": head.state_dict(),
                    "jepa_config": jepa_cfg,
                    "jepa_head_optimizer": head_optimizer.state_dict(),
                    "trunk_params": trunk_params,
                    "head_params": head_params,
                    "ema_projector_params": ema_projector_params,
                    "extra_params_incl_frozen": extra_params_incl_frozen,
                    "total_trainable_params": total_trainable_params,
                    "initial_trunk_hash": initial_trunk_hash,
                    "final_trunk_hash": final_trunk_hash,
                    "jepa_optimizer_groups": {
                        "trunk": trunk_group_meta,
                        "head": head_group_meta,
                        "head_params_excluded_from_muon": True,
                        "ema_projector_excluded_from_optimizer": True,
                    },
                })
                if jepa_mode in JEPA_LC_MODES:
                    payload["decoder_params"] = int(decoder_params)
            atomic_save(out / "model.pt", payload)
            if args.hf_ckpt_repo:
                try:
                    from research.train_dense_lm import hf_upload_checkpoint
                    hf_upload_checkpoint(out, args.hf_ckpt_repo, step)
                except Exception as exc:  # noqa: BLE001 - keep training
                    print(json.dumps({"hf_upload_error":
                                      type(exc).__name__, "step": step}),
                          flush=True)

    model.train()
    if head is not None:
        head.train()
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
        head_lr = None
        if head_optimizer is not None:
            head_lr = lr_at(step, total_steps, JEPA_HEAD_LR, args.warmup)
            for group in head_optimizer.param_groups:
                group["lr"] = head_lr
        optimizer.zero_grad(set_to_none=True)
        if head_optimizer is not None:
            head_optimizer.zero_grad(set_to_none=True)
        total_loss = 0.0
        if jepa_mode != "none":
            total_ce = 0.0
            total_aux = 0.0
            total_block = 0.0
            total_sigreg = 0.0
            total_copy = 0.0
            total_gain = 0.0
            copy_count = 0
            gain_count = 0
            total_valid = 0
            total_candidate = 0
            if jepa_mode in JEPA_LC_MODES:
                total_dec_loss = 0.0
                total_dec_ce = 0.0
                total_dec_perm_ce = 0.0
                total_dec_top1 = 0.0
                total_dec_target_entropy = 0.0
        for _ in range(args.grad_accum):
            x, y = sample()
            if jepa_mode == "none":
                with torch.amp.autocast(
                        device.type, dtype=torch.float16,
                        enabled=(device.type == "cuda")):
                    logits = (forward_checkpointed(model, x)
                              if use_checkpoint else model(x))
                    loss = torch.nn.functional.cross_entropy(
                        logits.reshape(-1, logits.size(-1)), y.reshape(-1))
                scaler.scale(loss / args.grad_accum).backward()
                total_loss += float(loss.detach())
            else:
                with torch.amp.autocast(
                        device.type, dtype=torch.float16,
                        enabled=(device.type == "cuda")):
                    if use_checkpoint:
                        logits, hidden = forward_checkpointed_with_hidden(
                            model, x)
                    else:
                        logits, hidden = model.forward_with_hidden(x)
                    ce = torch.nn.functional.cross_entropy(
                        logits.reshape(-1, logits.size(-1)), y.reshape(-1))
                if jepa_mode in JEPA_LC_MODES:
                    terms = block_dec_jepa_loss(
                        hidden.float(), x, head=head,
                        tok_weight=model.tok.weight.detach(),
                        variant=jepa_cfg["variant"],
                        block_size=int(jepa_cfg["block_size"]),
                        eos_id=END_ID,
                        jepa_weight=float(jepa_cfg["jepa_weight"]),
                        sigreg_weight=float(jepa_cfg["sigreg_weight"]),
                        dec_weight=float(jepa_cfg["decoder_weight"]),
                        distance_beta=float(jepa_cfg["smooth_l1_beta"]))
                else:
                    terms = block_jepa_loss(
                        hidden.float(), x, head=head,
                        variant=jepa_cfg["variant"],
                        block_size=int(jepa_cfg["block_size"]),
                        eos_id=END_ID,
                        jepa_weight=float(jepa_cfg["jepa_weight"]),
                        sigreg_weight=float(jepa_cfg["sigreg_weight"]),
                        distance_beta=float(jepa_cfg["smooth_l1_beta"]))
                aux = terms["aux_loss"]
                loss = ce + aux
                scaler.scale(loss / args.grad_accum).backward()
                total_loss += float(loss.detach())
                total_ce += float(ce.detach())
                total_aux += float(aux.detach())
                total_block += float(terms["block_loss"].detach())
                total_sigreg += float(terms["sigreg_loss"].detach())
                if jepa_mode in JEPA_LC_MODES:
                    total_dec_loss += float(terms["decoder_loss"].detach())
                    total_dec_ce += float(terms["decoder_ce"].detach())
                    total_dec_perm_ce += float(terms["decoder_perm_ce"])
                    total_dec_top1 += float(terms["decoder_top1"])
                    total_dec_target_entropy += float(
                        terms["decoder_target_entropy"])
                if terms["copy_loss"] is not None:
                    total_copy += float(terms["copy_loss"])
                    copy_count += 1
                if terms["prediction_gain"] is not None:
                    total_gain += float(terms["prediction_gain"])
                    gain_count += 1
                total_valid += int(terms["valid_pairs"])
                total_candidate += int(terms["candidate_pairs"])
            seen += args.batch * args.seq
        scaler.unscale_(optimizer)
        if head_optimizer is not None:
            scaler.unscale_(head_optimizer)
        torch.nn.utils.clip_grad_norm_(model.parameters(), 1.0)
        if head_optimizer is not None:
            torch.nn.utils.clip_grad_norm_(
                head.trainable_parameters(), JEPA_HEAD_GRAD_CLIP)
        scaler.step(optimizer)
        if head_optimizer is not None:
            scaler.step(head_optimizer)
        scaler.update()
        if head is not None:
            head.update_ema(decay=float(jepa_cfg["ema_decay"]))
        do_val = bool(args.val_every) and (step + 1) % args.val_every == 0
        value = None
        if do_val:
            if rank == 0:
                value = round(val_loss(model, data, sampler.val, args.seq,
                                       device, use_checkpoint=use_checkpoint), 4)
            bad_val = torch.tensor(
                [0 if value is None or math.isfinite(value) else 1],
                device=device)
            if bool(bad_val.item()):
                print(json.dumps({"abort": "non_finite_val_loss",
                                  "step": step + 1, "val_loss": value}),
                      flush=True)
                raise SystemExit(2)
        mean_loss = total_loss / args.grad_accum
        if jepa_mode != "none":
            mean_ce = total_ce / args.grad_accum
            mean_aux = total_aux / args.grad_accum
            mean_block = total_block / args.grad_accum
            mean_sigreg = total_sigreg / args.grad_accum
            mean_copy = (total_copy / copy_count) if copy_count else None
            mean_gain = (total_gain / gain_count) if gain_count else None
            finite_parts = [mean_loss, mean_ce, mean_aux, mean_block,
                            mean_sigreg]
            if mean_copy is not None:
                finite_parts.append(mean_copy)
            if mean_gain is not None:
                finite_parts.append(mean_gain)
            if jepa_mode in JEPA_LC_MODES:
                mean_dec_loss = total_dec_loss / args.grad_accum
                mean_dec_ce = total_dec_ce / args.grad_accum
                mean_dec_perm_ce = total_dec_perm_ce / args.grad_accum
                mean_dec_top1 = total_dec_top1 / args.grad_accum
                mean_dec_target_entropy = (
                    total_dec_target_entropy / args.grad_accum)
                finite_parts.extend([
                    mean_dec_loss, mean_dec_ce, mean_dec_perm_ce,
                    mean_dec_top1, mean_dec_target_entropy])
            if not all(math.isfinite(float(x)) for x in finite_parts):
                print(json.dumps({"abort": "non_finite_train_loss",
                                  "step": step + 1,
                                  "loss": mean_loss}), flush=True)
                raise SystemExit(2)
        bad_loss = torch.tensor(
            [0 if math.isfinite(mean_loss) else 1], device=device)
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
            if jepa_mode != "none":
                row.update({
                    "ce_loss": round(mean_ce, 4),
                    "jepa_aux_loss": round(mean_aux, 6),
                    "block_loss": round(mean_block, 6),
                    "sigreg_loss": round(mean_sigreg, 6),
                    "latent_loss": round(mean_block, 6),
                    "copy_loss": (round(mean_copy, 6)
                                  if mean_copy is not None else None),
                    "block_prediction_gain": (
                        round(mean_gain, 6)
                        if mean_gain is not None else None),
                    "prediction_gain": (round(mean_gain, 6)
                                        if mean_gain is not None else None),
                    "jepa_valid_pairs": int(total_valid),
                    "jepa_candidate_pairs": int(total_candidate),
                    "head_lr": (round(head_lr, 8)
                                if head_lr is not None else None),
                    "jepa_mode": jepa_mode,
                })
                if jepa_mode in JEPA_LC_MODES:
                    row.update({
                        "decoder_loss": round(mean_dec_loss, 6),
                        "decoder_ce": round(mean_dec_ce, 6),
                        "decoder_perm_ce": round(mean_dec_perm_ce, 6),
                        "decoder_top1": round(mean_dec_top1, 6),
                        "decoder_target_entropy": round(
                            mean_dec_target_entropy, 6),
                    })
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
    print(json.dumps({"saved": str(out / "model.pt"),
                      "steps": step + 1, "tokens": seen * world}), flush=True)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
