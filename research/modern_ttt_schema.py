"""Shared fail-closed config and artifact validation for the pre-registered
Modern+Muon + TTT residual stack package (two phases on the confirmed
Modern+Muon 63M backbone, frozen 63M/400M-token recipe).

Phase A (screen, config ``modern_ttt_screen_config.json``):
  3 arms x screen seed 20270401 (requested 20270320 rejected fail-closed) = 3 runs:
    * ``modern_muon_control``  confirmed Modern+Muon 63M control
      (8L/768/12H/ff2048, 63,027,047 params)
    * ``ttt_2l``       residual TTT memory on layers 0,4 (chunk 32, heads 12),
      ff=1721 (63,022,463 params)
    * ``ttt_4l``       residual TTT memory on layers 0,2,4,6 (--ttt-every 2,
      chunk 32, heads 12), ff=1394 (63,017,879 params)

Phase B (confirmation, two pre-frozen candidate configs):
  * ``modern_ttt_confirm_ttt_2l_config.json``: control vs
    ``ttt_2l`` on paired seeds 20270402-20270404 (6 runs)
  * ``modern_ttt_confirm_ttt_4l_config.json``: control vs
    ``ttt_4l`` on paired seeds 20270402-20270404 (6 runs)

The source closure is pinned at the source commit on the package branch
(``EXPECTED_SOURCE_COMMIT``, includes the trunk-init RNG preservation fix) on
top of base commit ``EXPECTED_BASE_COMMIT``; all three arms share the
identical pinned source files.

Dependencies: Python standard library plus generic helpers reused from
``arch2_confirmation_schema`` (copied into the pod bundle alongside this
module). All local JSON loads reject duplicate keys.
"""
from __future__ import annotations

import hashlib
import json
import math
from pathlib import Path

try:  # imported as ``research.modern_ttt_schema`` or on the pod
    from research.arch2_confirmation_schema import (
        _arg_value,
        _check_exact_mapping,
        _contains_sequence,
        _flag_counts,
        config_subset_mismatches,
        finite_number,
        is_strict_int,
        run_id_for,
    )
except ImportError:  # pragma: no cover - direct script execution on the pod
    from arch2_confirmation_schema import (  # type: ignore
        _arg_value,
        _check_exact_mapping,
        _contains_sequence,
        _flag_counts,
        config_subset_mismatches,
        finite_number,
        is_strict_int,
        run_id_for,
    )

EXPECTED_SCHEMA_VERSION = 1
EXPECTED_HARNESS = "modern_ttt"
EXPECTED_BASE_COMMIT = "c0cb77b25613469218684a82861445c48198a8c4"
EXPECTED_SOURCE_COMMIT = "1e6f424f6c53ebfe8ad342ac0e8811ab1b1a200e"
EXPECTED_CREATED_UTC = "2026-12-29T00:00:00Z"
EXPECTED_WORKSPACE = "/workspace/modernttt"

# Requested block 20270320-20270323 rejected fail-closed (see SEED_SCAN);
# frozen replacement block 20270401-20270404 had zero prior hits.
REQUESTED_SCREEN_SEED = 20270320
REQUESTED_CONFIRM_SEEDS = (20270321, 20270322, 20270323)
SELECTED_SCREEN_SEED = 20270401
SELECTED_CONFIRM_SEEDS = (20270402, 20270403, 20270404)

CONTROL_ARM = "modern_muon_control"
TTT_2L_ARM = "ttt_2l"
TTT_4L_ARM = "ttt_4l"
ALL_ARMS = (CONTROL_ARM, TTT_2L_ARM, TTT_4L_ARM)
CANDIDATE_TO_ARM = {"ttt_2l": TTT_2L_ARM, "ttt_4l": TTT_4L_ARM}
ARM_TO_CANDIDATE = {v: k for k, v in CANDIDATE_TO_ARM.items()}
TTT_2L_LAYERS = [0, 4]
TTT_4L_LAYERS = [0, 2, 4, 6]

SCREEN_KEY = "screen"
CONFIRM_TTT_2L_KEY = "confirmation_ttt_2l"
CONFIRM_TTT_4L_KEY = "confirmation_ttt_4l"
PHASE_KEYS = (SCREEN_KEY, CONFIRM_TTT_2L_KEY, CONFIRM_TTT_4L_KEY)
CONFIRM_PHASE_KEYS = (CONFIRM_TTT_2L_KEY, CONFIRM_TTT_4L_KEY)

EXPECTED_CONFIG_FILE = {
    SCREEN_KEY: "modern_ttt_screen_config.json",
    CONFIRM_TTT_2L_KEY: "modern_ttt_confirm_ttt_2l_config.json",
    CONFIRM_TTT_4L_KEY: "modern_ttt_confirm_ttt_4l_config.json",
}
EXPECTED_ROUND = {
    SCREEN_KEY: "modern_ttt_screen_v1",
    CONFIRM_TTT_2L_KEY: "modern_ttt_confirmation_v1",
    CONFIRM_TTT_4L_KEY: "modern_ttt_confirmation_v1",
}
EXPECTED_NAME = {
    SCREEN_KEY: "modern_ttt_screen_63m_20261229",
    CONFIRM_TTT_2L_KEY: "modern_ttt_confirm_ttt_2l_63m_20261229",
    CONFIRM_TTT_4L_KEY: "modern_ttt_confirm_ttt_4l_63m_20261229",
}
EXPECTED_PHASE = {
    SCREEN_KEY: "screen",
    CONFIRM_TTT_2L_KEY: "confirmation",
    CONFIRM_TTT_4L_KEY: "confirmation",
}
EXPECTED_CANDIDATE = {
    SCREEN_KEY: None,
    CONFIRM_TTT_2L_KEY: "ttt_2l",
    CONFIRM_TTT_4L_KEY: "ttt_4l",
}
EXPECTED_SEEDS = {
    SCREEN_KEY: (SELECTED_SCREEN_SEED,),
    CONFIRM_TTT_2L_KEY: SELECTED_CONFIRM_SEEDS,
    CONFIRM_TTT_4L_KEY: SELECTED_CONFIRM_SEEDS,
}
EXPECTED_ARMS = {
    SCREEN_KEY: (CONTROL_ARM, TTT_2L_ARM, TTT_4L_ARM),
    CONFIRM_TTT_2L_KEY: (CONTROL_ARM, TTT_2L_ARM),
    CONFIRM_TTT_4L_KEY: (CONTROL_ARM, TTT_4L_ARM),
}
EXPECTED_ALL_RUNS_REQUIRED = {
    SCREEN_KEY: 3,
    CONFIRM_TTT_2L_KEY: 6,
    CONFIRM_TTT_4L_KEY: 6,
}
EXPECTED_TTL_HOURS = {
    SCREEN_KEY: 12.0,
    CONFIRM_TTT_2L_KEY: 18.0,
    CONFIRM_TTT_4L_KEY: 18.0,
}
EXPECTED_SPEND_CAP_USD = {
    SCREEN_KEY: 4.5,
    CONFIRM_TTT_2L_KEY: 8.0,
    CONFIRM_TTT_4L_KEY: 8.0,
}
EXPECTED_ESTIMATED_WALL_HOURS = {
    SCREEN_KEY: 5.5,
    CONFIRM_TTT_2L_KEY: 13.5,
    CONFIRM_TTT_4L_KEY: 13.5,
}
EXPECTED_ESTIMATED_COST_USD = {
    SCREEN_KEY: 1.65,
    CONFIRM_TTT_2L_KEY: 4.05,
    CONFIRM_TTT_4L_KEY: 4.05,
}

BASELINE_PARAMS = 63389184
CAPACITY_TOLERANCE_PCT = 1.0
SCREEN_THRESHOLD_NATS = -0.01
CONFIRM_THRESHOLD_NATS = -0.01
THRESHOLD_FLOAT_TOL = 1e-12
PRACTICAL_TIE_THRESHOLD_NATS = 0.005

CONTROL_EXPECTED_PARAMS = 63027047
TTT_2L_EXPECTED_PARAMS = 63022463
TTT_4L_EXPECTED_PARAMS = 63017879
EXPECTED_PARAMS = {
    CONTROL_ARM: CONTROL_EXPECTED_PARAMS,
    TTT_2L_ARM: TTT_2L_EXPECTED_PARAMS,
    TTT_4L_ARM: TTT_4L_EXPECTED_PARAMS,
}
PARAM_DELTA_VS_BASELINE_PCT = {
    CONTROL_ARM: -0.571291,
    TTT_2L_ARM: -0.578523,
    TTT_4L_ARM: -0.585755,
}
CAPACITY_DELTA_PARAMS = {
    CONTROL_ARM: 0,
    TTT_2L_ARM: -4584,
    TTT_4L_ARM: -9168,
}

# Frozen config file hashes (LF-normalized bytes and canonical JSON).
EXPECTED_CONFIG_LF_SHA256 = {
    "screen": "f01e175cdbb2dd085ad073115a3f4642a3b528a4648597ab96a12ae74848f1fc",
    "confirmation_ttt_2l": "f6f8642a81978ef0a366603f9d24767282382da4114277d263186f1d279a0a18",
    "confirmation_ttt_4l": "05159fdd71f862995ac98ec96c7d655297d8c2515bd3344fe60aab143034c4a2",
}
EXPECTED_CONFIG_CANONICAL_SHA256 = {
    "screen": "c27e4d2013e8c4c9a7582857bd9424f9a3cd2594078285785a31c381c6b50484",
    "confirmation_ttt_2l": "1987c97667a35397dfd4104a1152d943001ed34a57728dafc11b8e716b827cce",
    "confirmation_ttt_4l": "120099dfb380375a69afe5e7b35d3b3aa5250f7b35401b6ad2426bf324f234af",
}
UMBRELLA_CONFIG_FILE = "modern_ttt_config.json"
EXPECTED_UMBRELLA_LF_SHA256 = "a53d95c79376abad5ade93d7b9ab2c99ef79f34a03132aff7ff8d53b6e02d309"
EXPECTED_UMBRELLA_CANONICAL_SHA256 = "3d4c28225cf97892d73f77b1757b7f389e44bdd21f423fc4d0f2c3936f3df8c4"

SOURCE_BASE = {'branch': 'research/modern-ttt-screen',
 'commit': '1e6f424f6c53ebfe8ad342ac0e8811ab1b1a200e',
 'doc': 'docs/MODERN_TTT_SCREEN_PREREG.md',
 'worktree': 'C:/Users/biris/AppData/Local/Temp/opencode/modern_ttt_wt',
 'worktree_name': 'modern_ttt_wt'}

COMMON_SOURCE_FILES = ['src/atomzero/__init__.py',
 'src/atomzero/transformer.py',
 'src/atomzero/lora.py',
 'research/__init__.py',
 'research/train_dense_lm.py',
 'research/eval_pretrain.py',
 'research/adapter_runtime.py']

EXTRA_SOURCE_FILES = ['src/atomzero/gated_deltanet.py', 'src/atomzero/muon.py', 'src/atomzero/ttt_memory.py']

ARM_SOURCE_FILES = COMMON_SOURCE_FILES + EXTRA_SOURCE_FILES

EXPECTED_SOURCE_MANIFEST = {'arm_files': {'modern_muon_control': ['src/atomzero/__init__.py',
                                       'src/atomzero/transformer.py',
                                       'src/atomzero/lora.py',
                                       'research/__init__.py',
                                       'research/train_dense_lm.py',
                                       'research/eval_pretrain.py',
                                       'research/adapter_runtime.py',
                                       'src/atomzero/gated_deltanet.py',
                                       'src/atomzero/muon.py',
                                       'src/atomzero/ttt_memory.py',
                                       'src/atomzero/jepa_lm.py',
                                       'src/atomzero/jepa.py'],
               'ttt_2l': ['src/atomzero/__init__.py',
                          'src/atomzero/transformer.py',
                          'src/atomzero/lora.py',
                          'research/__init__.py',
                          'research/train_dense_lm.py',
                          'research/eval_pretrain.py',
                          'research/adapter_runtime.py',
                          'src/atomzero/gated_deltanet.py',
                          'src/atomzero/muon.py',
                          'src/atomzero/ttt_memory.py',
                          'src/atomzero/jepa_lm.py',
                          'src/atomzero/jepa.py'],
               'ttt_4l': ['src/atomzero/__init__.py',
                          'src/atomzero/transformer.py',
                          'src/atomzero/lora.py',
                          'research/__init__.py',
                          'research/train_dense_lm.py',
                          'research/eval_pretrain.py',
                          'research/adapter_runtime.py',
                          'src/atomzero/gated_deltanet.py',
                          'src/atomzero/muon.py',
                          'src/atomzero/ttt_memory.py',
                          'src/atomzero/jepa_lm.py',
                          'src/atomzero/jepa.py']},
 'commit': '1e6f424f6c53ebfe8ad342ac0e8811ab1b1a200e',
 'files': {'research/__init__.py': {'blob_sha1': '5000358f9858ff2937a91ff6d7ab2655245b8ed0',
                                    'sha256_lf': '56816291cd7f8ce2911bd9381123b83067ad9facd2bfc818b2bebca73c492bab'},
           'research/adapter_runtime.py': {'blob_sha1': '211ab1688c9d90ac6a5f47a6ada27bfe69b6a03a',
                                           'sha256_lf': '0a38826614b5f9e16557d11180d6bc6652c7935bcab3a5b5199c7889aa000f91'},
           'research/eval_pretrain.py': {'blob_sha1': '5f62f2c4bd126f62db57bec0965ca0cd39345c6f',
                                         'sha256_lf': 'a2113647e57a9d2830e4b15413fcedd018696858c6f475115dcd8ae01613b0a3'},
           'research/train_dense_lm.py': {'blob_sha1': 'b9c2a97dc48a333bb8696eea4c66f60908707a77',
                                          'sha256_lf': 'b8b51f4cd57e824d5c02fcbad6a80ce5d8133e0bd176a9fb01298d73082c1ed7'},
           'src/atomzero/__init__.py': {'blob_sha1': '2d83268ca3cbba4c1bdf25e6acc8340f708fd6ba',
                                        'sha256_lf': '592ee5c0fc91b2c2836aa090d8007737f04ad9b52616a5efd9811efce82ccf45'},
           'src/atomzero/gated_deltanet.py': {'blob_sha1': 'eed6180fc58d38fc6accf867f5e6ea2e53f8a232',
                                              'sha256_lf': 'd3a5177346573057d29bb908aff31f8549b93bda1a0f7307b4aee71913127e8c'},
           'src/atomzero/jepa.py': {'blob_sha1': '5a2c66c1d3d4bebe0a838ab4ed43bea7914c0c6e',
                                    'sha256_lf': '5d87eedf39f45b05511ac24180319ec01db0387aeca27e7ccdbc154218835553'},
           'src/atomzero/jepa_lm.py': {'blob_sha1': 'b7a2facc6a4820e25a67e89f945a6b684a786a38',
                                       'sha256_lf': '171b45380fdfc67c8ce66d81df6d44f10369a39d55ce1bef2f5f1b3f713ac285'},
           'src/atomzero/lora.py': {'blob_sha1': '45fe47633eccea16db811af6c9b773815fb02a9f',
                                    'sha256_lf': '3b6b8cd4fa4e4c34b4357dd7ade7b0a920321b51bdd02a81cd2098279bc39ed3'},
           'src/atomzero/muon.py': {'blob_sha1': '1b5cb9422518cb7c663a9908b92beda516617f49',
                                    'sha256_lf': '3a6914aa2bbfd4be73748837c6879656a771d4c314d7339ea5132a95f9b5cd1f'},
           'src/atomzero/transformer.py': {'blob_sha1': '8b98b8a6dfb675a37315f73b5d23d81e78efd95a',
                                           'sha256_lf': 'd41e101d68a8fd035ba00ad1df8e04849fb365f01a54120422f9feba7ffd5234'},
           'src/atomzero/ttt_memory.py': {'blob_sha1': '46a795824a6af36cd2a5f8c16c93a3680bdeec46',
                                          'sha256_lf': '8416215c902bed581f176fe74f2a910de9515bb4c66f618f10fdface5bc41771'}}}


def _manifest_sha() -> str:
    raw = json.dumps(EXPECTED_SOURCE_MANIFEST, sort_keys=True,
                     separators=(",", ":")).encode("utf-8")
    return hashlib.sha256(raw).hexdigest()


EXPECTED_SOURCE_MANIFEST_SHA256 = _manifest_sha()

EXPECTED_RECIPE = {'batch': 32,
 'causal_sdpa': True,
 'grad_accum': 8,
 'gradient_checkpointing': False,
 'log_every': 20,
 'lr': 0.0006,
 'save_every': 500,
 'seq': 512,
 'steps': 3052,
 'tokens': 400031744,
 'tokens_per_step': 131072,
 'val_chunks': 64,
 'val_every': 100,
 'warmup': 16}

EXPECTED_CORPUS_SOURCE = (
    "https://huggingface.co/datasets/byjameson/atom-zero-corpus-v6/"
    "resolve/main/tokens.bin"
)
EXPECTED_CORPUS = {'dataset': 'byjameson/atom-zero-corpus-v6',
 'dtype': 'uint16-le',
 'full_file_bytes': 12000007500,
 'full_file_sha256': '76503c41d1481f5419a36ad4f1fbc4d6c9bd8f01f2a592bd61750b2a55bb7b0e',
 'local_shard_path': 'data/corpus_v6_shard_1gb.bin',
 'shard_bytes': 1000000000,
 'shard_sha256': 'ee24177e0309033c7b5e0231e92bee9bf7b40b7ed155cbfa2453a205e70e428e',
 'shard_tokens': 500000000,
 'source': 'https://huggingface.co/datasets/byjameson/atom-zero-corpus-v6/resolve/main/tokens.bin',
 'vocab': 8192}

EXPECTED_EVAL = {'device': 'cuda',
 'metric': 'loss',
 'script': 'research/eval_pretrain.py',
 'seq': 512,
 'tokenizer': 'data/chat_en_bpe8k.json',
 'windows': 64}

EXPECTED_OPTIMIZER = {'adamw_betas': [0.9, 0.95],
 'adamw_lr': 0.0006,
 'adamw_weight_decay': 0.1,
 'muon_lr': 0.02,
 'muon_momentum': 0.95,
 'muon_nesterov': True,
 'muon_ns_steps': 5,
 'muon_scale': 'standard',
 'muon_wd': 0.1,
 'name': 'muon',
 'optimizer_routing': 'Muon on all 2D hidden matrices (attention in/out projections, '
                      'SwiGLU gate/up/down, 2D attn_gate.weight, and TTT '
                      'q_proj/k_proj/v_proj/gate_proj/out_proj/beta_proj 2D weights); '
                      'AdamW on embeddings/tied head, RMSNorm/LayerNorm/QK-norm scales '
                      'and biases, TTT 3D init_state, beta_proj/gate_proj biases and '
                      'all other 1D parameters'}

EXPECTED_CHECKPOINT_OPTIMIZER_CONFIG = {
    "muon_lr": 0.02,
    "muon_momentum": 0.95,
    "muon_ns_steps": 5,
    "muon_nesterov": True,
    "muon_wd": 0.1,
    "muon_scale": "standard",
    "betas": [0.9, 0.95],
    "eps": 1e-8,
    "weight_decay": 0.1,
}
CHECKPOINT_OPTIMIZER_METADATA_KEYS = (
    "optimizer_name",
    "optimizer_config",
    "base_lr",
    "warmup",
    "total_steps",
)
CHECKPOINT_RECORD_KEYS = (
    "step",
    "seen",
    "params",
    "config_matches_expected",
) + CHECKPOINT_OPTIMIZER_METADATA_KEYS
CHECKPOINT_RAW_INFO_KEYS = (
    "step",
    "seen",
    "params",
    "config",
) + CHECKPOINT_OPTIMIZER_METADATA_KEYS
EXPECTED_RUNNER = {
    "max_run_attempts": 2,
    "eval_attempts": 3,
    "download_chunk_bytes": 67108864,
    "download_attempts_per_chunk": 8,
    "preflight_check_cli_help": True,
}
EXPECTED_TOP_LEVEL_KEYS = {
    "schema_version", "harness", "round", "phase", "phase_key", "candidate",
    "name", "created_utc", "purpose", "base_commit", "seed_scan", "seeds",
    "run_order", "capacity_match", "optimizer", "source_manifest", "corpus",
    "recipe", "eval", "arms", "decision", "resume", "runner", "budget",
}

FULL_LAYER_TYPES = [
    "full", "full", "full", "full", "full", "full", "full", "full",
]

MUON_CLI_ARGS = [
    "--optimizer", "muon",
    "--muon-lr", "0.02",
    "--muon-momentum", "0.95",
    "--muon-ns-steps", "5",
    "--muon-wd", "0.1",
    "--muon-scale", "standard",
]

SEED_SCAN = {'collision_detail': 'Fail-closed 2026-12-29 scan for requested block '
                     '20270320-20270323 found no active trainer run with these seeds '
                     'in the main repo, temp artifacts or git history, but 20270320 is '
                     'not clean: the frozen scale_protocol_wt package lists it in '
                     'requested_seeds/fresh_seeds/umbrella seeds (and its '
                     'runner/builder accept seed 20270320), and 20270321-20270323 lie '
                     'inside scale_protocol_wt spare_fallback_seeds 20270320-20270331 '
                     '(declared spare/unallocated in SCALE_PROTOCOL_PREREG.md section '
                     '5) while the contiguous requested block overlaps the scale '
                     'protocol allocated_seed_block [20270317, 20270331] and the '
                     'planned EMA block 20270324-20270327 and stack block '
                     '20270328-20270330. Per the fail-closed rule the package '
                     'therefore does NOT freeze 20270320-20270323; it shifts to the '
                     'next contiguous 4-seed block outside every existing/planned '
                     'allocation: screen 20270401, paired confirmation '
                     '20270402-20270404. A fresh scan for 20270401-20270404 found zero '
                     'operational references (0 main repo hits, 0 worktree hits, 0 '
                     'temp top-level/artifact hits, 0 git-history commits across all '
                     'refs). No current active confirmation (all use seeds <= 20270316 '
                     'or earlier disjoint blocks) overlaps.',
 'collisions_found': ['20270320 is claimed as a fresh/requested seed by '
                      'scale_protocol_wt metadata: research/scale_protocol_schema.py '
                      'SEED_SCAN requested_seeds/fresh_seeds include 20270320, '
                      'research/scale_protocol_config.json seeds/seed_scan include '
                      '20270320, research/scale_protocol_seed_scan.json '
                      'requested_seeds/fresh_seeds include 20270320, and '
                      'scale_protocol_runner.py/_build allow seed 20270320.',
                      '20270321-20270323 appear in scale_protocol_wt '
                      'spare_fallback_seeds/spare_seeds (20270320-20270331); '
                      'SCALE_PROTOCOL_PREREG.md section 5 says the spare block is '
                      "unallocated, but scale_protocol_wt's machine-readable "
                      'fresh_seeds/requested_seeds already include 20270320 and '
                      'tied_future_head_archive/config_sweep_2 docs describe '
                      'scale_protocol_wt as using 20270317-20270320.',
                      'Descriptive fallback/prose mentions of 20270320 in main repo: '
                      'research/qk_conv_{screen,confirm_qk,confirm_qkv,config}.json '
                      "and qk_conv_schema.py fallback_rule '>= 20270320'; "
                      "docs/DEPTH_MIX_SCREEN_RESULTS.md lists 'scale-protocol "
                      "20270317-20270320'. Git history -S finds only package/fallback "
                      'commits (20270320: 82f28fae, 8cc04f11, 9cdfc270, 7414223b, '
                      'f37e129c, 334539e4; 20270321-23: f37e129c), no operational '
                      'run.'],
 'fallback_rule': 'Fail-closed: request 20270320-20270323 was rejected because '
                  '20270320 is part of scale_protocol_wt requested/fresh seeds and the '
                  'contiguous block overlaps the declared scale allocated '
                  'block/planned EMA and stack blocks; the frozen replacement block '
                  '20270401-20270404 is the next contiguous 4-seed block after the '
                  'highest planned/allocated block boundary 20270331 and had zero '
                  'prior hits. If any prior config, result, fixture, worktree or '
                  'git-history reference had assigned 20270401-20270404 to another '
                  'run, the package would stop and shift again before freezing.',
 'method': '2026-12-29 independent fail-closed seed scan: ripgrep --hidden --no-ignore '
           '--max-filesize 5M across 15 text globs over (a) main repo '
           'tracked+untracked files, (b) all 72 registered/unregistered '
           '%TEMP%/opencode/*_wt worktrees, (c) recursive %TEMP%/opencode '
           'artifacts/docs/scripts/json/logs excluding only this worktree/build '
           'temp/.git/__pycache__, plus (d) git log --all --oneline -S for each seed '
           'and git grep/log --all. Exact requested regex 202703(20|21|22|23): main '
           'repo 6 descriptive fallback/prose lines in 6 files; worktrees 206 lines in '
           '42 files (scale_protocol_wt configs/schema/receipt seed metadata, '
           'config_sweep_2_wt/tied_future_head_archive/peri_norm_wt/qk_conv_wt '
           'fallback prose, depth_mix results); temp 18,427 lines across 2,213 files, '
           'all copies/metadata/fallback prose of those packages; git history only the '
           'package commits listed (no operational use). Exact shifted block regex '
           '2027040[1-4]: 0 hits in main repo, 0 in worktrees, 0 in temp '
           'top-level/artifacts, 0 git --all -S commits. Raw receipts: '
           '%TEMP%/opencode/modern_ttt_build_tmp/seed_scan_receipt.json.',
 'requested_confirmation_seeds': [20270321, 20270322, 20270323],
 'requested_screen_seed': 20270320,
 'reserved_seeds_avoided': ['20261226-20261232',
                            '20270101-20270107',
                            '20270108-20270110',
                            '20270115-20270118',
                            '20270123-20270126',
                            '20270131-20270203',
                            '20270204-20270223',
                            '20270224-20270227',
                            '20270228-20270231',
                            '20270301-20270304',
                            '20270305-20270308',
                            '20270309-20270312',
                            '20270313-20270316',
                            '20270317-20270331 (scale protocol allocated block/spares; '
                            '20270320 claimed in fresh_seeds)',
                            '20270324-20270327 (planned EMA block)',
                            '20270328-20270330 (planned stack block)'],
 'selected_confirmation_seeds': [20270402, 20270403, 20270404],
 'selected_screen_seed': 20270401}

ARM_SPECS = {'modern_muon_control': {'caveats': ['Current best confirmed 63M backbone (Modern block + '
                                     'Muon, ff=2048, 63,027,047 params); paired control '
                                     'for both TTT residual contrasts.',
                                     'Same frozen train/eval recipe, shard, tokenizer and '
                                     'Muon flags as both candidate arms; geometry args are '
                                     'explicit --layers 8 --dim 768 --heads 12 --ff 2048; '
                                     'default-off path is bit-identical to base commit '
                                     'c0cb77b2.',
                                     'Wall time, tok/s and peak memory are descriptive '
                                     'context only and are not gate inputs.'],
                         'cli_args': ['--modern-block',
                                      '--optimizer',
                                      'muon',
                                      '--muon-lr',
                                      '0.02',
                                      '--muon-momentum',
                                      '0.95',
                                      '--muon-ns-steps',
                                      '5',
                                      '--muon-wd',
                                      '0.1',
                                      '--muon-scale',
                                      'standard'],
                         'description': 'Confirmed Modern+Muon 63M control: '
                                        '8L/dim768/12H/ff2048 (head_dim 64), '
                                        '--modern-block (RoPE, RMSNorm, SwiGLU, QK-norm, '
                                        'value residual, gated attention), 63,027,047 '
                                        'params, exact Muon flags --optimizer muon '
                                        '--muon-lr 0.02 --muon-momentum 0.95 '
                                        '--muon-ns-steps 5 --muon-wd 0.1 --muon-scale '
                                        'standard. TTT default-off (config '
                                        'ttt.enabled=false; config_dict identical to base '
                                        "plus depth_mix='none').",
                         'documented_defaults': {'adamw_betas': [0.9, 0.95],
                                                 'adamw_lr': 0.0006,
                                                 'adamw_weight_decay': 0.1,
                                                 'capacity_delta_params_vs_control': 0,
                                                 'depth_mix': 'none',
                                                 'dim': 768,
                                                 'ff': 2048,
                                                 'gated_attn': True,
                                                 'head_dim': 64,
                                                 'heads': 12,
                                                 'layers': 8,
                                                 'logit_softcap': 0.0,
                                                 'modern_block': True,
                                                 'muon_lr': 0.02,
                                                 'muon_momentum': 0.95,
                                                 'muon_nesterov': True,
                                                 'muon_ns_steps': 5,
                                                 'muon_scale': 'standard',
                                                 'muon_wd': 0.1,
                                                 'optimizer': 'muon',
                                                 'params': 63027047,
                                                 'params_added_by_ttt': 0,
                                                 'qk_norm': True,
                                                 'rmsnorm': True,
                                                 'rope': True,
                                                 'swiglu': True,
                                                 'ttt_chunk': 32,
                                                 'ttt_enabled': False,
                                                 'ttt_eps': 1e-06,
                                                 'ttt_heads': 12,
                                                 'ttt_layers': [],
                                                 'ttt_learnable_init': True,
                                                 'ttt_mode': 'residual',
                                                 'value_residual': True,
                                                 'warmup': 16},
                         'expected_config_subset': {'bigram_buckets': 2048,
                                                    'bigram_hash': False,
                                                    'causal_sdpa': True,
                                                    'depth_mix': 'none',
                                                    'dim': 768,
                                                    'ff': 2048,
                                                    'gated_attn': True,
                                                    'heads': 12,
                                                    'hybrid_layers': None,
                                                    'layer_types': ['full',
                                                                    'full',
                                                                    'full',
                                                                    'full',
                                                                    'full',
                                                                    'full',
                                                                    'full',
                                                                    'full'],
                                                    'layers': 8,
                                                    'linear_attn_chunk_size': 64,
                                                    'linear_attn_conv_kernel': 4,
                                                    'linear_attn_impl': 'chunk',
                                                    'linear_attn_ratio': 0.0,
                                                    'logit_softcap': 0.0,
                                                    'max_seq': 512,
                                                    'modern_block': True,
                                                    'modern_deltanet': False,
                                                    'qk_norm': True,
                                                    'rmsnorm': True,
                                                    'rope': True,
                                                    'smear_gate': False,
                                                    'speedrun_tricks': False,
                                                    'swiglu': True,
                                                    'ttt': {'enabled': False},
                                                    'unet_skips': False,
                                                    'value_residual': True,
                                                    'vocab': 8192},
                         'expected_params': 63027047,
                         'extra_files': ['src/atomzero/gated_deltanet.py',
                                         'src/atomzero/muon.py',
                                         'src/atomzero/ttt_memory.py',
                                         'src/atomzero/jepa_lm.py',
                                         'src/atomzero/jepa.py'],
                         'family': 'control',
                         'model': {'dim': 768, 'ff': 2048, 'heads': 12, 'layers': 8},
                         'param_delta_vs_baseline_pct': -0.571291,
                         'param_matched': True,
                         'source': {'branch': 'research/modern-ttt-screen',
                                    'commit': '1e6f424f6c53ebfe8ad342ac0e8811ab1b1a200e',
                                    'doc': 'docs/MODERN_TTT_SCREEN_PREREG.md',
                                    'worktree': 'C:/Users/biris/AppData/Local/Temp/opencode/modern_ttt_wt',
                                    'worktree_name': 'modern_ttt_wt'}},
 'ttt_2l': {'caveats': ['Capacity match: TTT branch adds 3,011,340 params/layer x 2 = '
                        '6,022,680 (q/k/v/gate/out weights 5*768*768 + beta_proj 768*12+12 '
                        '+ gate_proj bias 768 + in/out LayerNorm 4*768 + init_state '
                        '12*64*64); ff 2048->1721 removes 24*768*327 = 6,027,264; net '
                        '-4,584 params -> 63,022,463, within frozen 1.0% tolerance of '
                        'dense reference 63,389,184 (paired delta -4,584 / -0.007273% vs '
                        'control).',
                        'Residual TTT fast-weight memory attached after MLP on '
                        'full-attention blocks 0 and 4: in_norm -> q/k/v/beta/gate -> '
                        'chunk-32 exact causal delta scan -> out_norm * gate -> out_proj; '
                        'mode residual keeps all attention+MLP. Flags match confirmed '
                        'Architecture Screen 2 ttt_res_e2 semantics (chunk 32, heads 12, '
                        'eps 1e-6, learnable init, residual).',
                        'TTT modules are attached after trunk construction/initialization '
                        'with RNG restored, so trunk init weights and post-construction '
                        'RNG state match control bit-for-bit for identical geometry (fix '
                        'commit 1e6f424f); ff adjustment changes shared trunk RNG draws as '
                        'in other ff-matched packages. 2D TTT linear matrices '
                        '(q/k/v/gate/out/beta_proj) route to Muon; biases, LayerNorms and '
                        '3D init_state route to AdamW. Wall time and VRAM are descriptive '
                        'only.'],
            'cli_args': ['--modern-block',
                         '--memory-module',
                         'ttt',
                         '--ttt-layers',
                         '0,4',
                         '--ttt-mode',
                         'residual',
                         '--ttt-chunk',
                         '32',
                         '--ttt-heads',
                         '12',
                         '--optimizer',
                         'muon',
                         '--muon-lr',
                         '0.02',
                         '--muon-momentum',
                         '0.95',
                         '--muon-ns-steps',
                         '5',
                         '--muon-wd',
                         '0.1',
                         '--muon-scale',
                         'standard'],
            'description': 'Modern+Muon plus residual TTT fast-weight memory on 2 layers '
                           '(0-indexed layers 0 and 4, --ttt-layers 0,4), chunk 32, TTT '
                           'heads 12 (head_dim 64), eps 1e-6, learnable init on, ff=1721; '
                           '63,022,463 params (-4,584 / -0.007273% vs control; -0.578523% '
                           'vs dense 63,389,184). TTT adds 2 x 3,011,340 = 6,022,680 '
                           'params; SwiGLU ff 2048->1721 removes 24*768*327 = 6,027,264 '
                           'params. Same Modern block + Muon flags and frozen recipe as '
                           'control.',
            'documented_defaults': {'adamw_betas': [0.9, 0.95],
                                    'adamw_lr': 0.0006,
                                    'adamw_weight_decay': 0.1,
                                    'capacity_delta_params_vs_control': -4584,
                                    'depth_mix': 'none',
                                    'dim': 768,
                                    'ff': 1721,
                                    'gated_attn': True,
                                    'head_dim': 64,
                                    'heads': 12,
                                    'layers': 8,
                                    'logit_softcap': 0.0,
                                    'modern_block': True,
                                    'muon_lr': 0.02,
                                    'muon_momentum': 0.95,
                                    'muon_nesterov': True,
                                    'muon_ns_steps': 5,
                                    'muon_scale': 'standard',
                                    'muon_wd': 0.1,
                                    'optimizer': 'muon',
                                    'params': 63022463,
                                    'params_added_by_ttt': 6022680,
                                    'qk_norm': True,
                                    'rmsnorm': True,
                                    'rope': True,
                                    'swiglu': True,
                                    'ttt_chunk': 32,
                                    'ttt_enabled': True,
                                    'ttt_eps': 1e-06,
                                    'ttt_heads': 12,
                                    'ttt_layers': [0, 4],
                                    'ttt_learnable_init': True,
                                    'ttt_mode': 'residual',
                                    'value_residual': True,
                                    'warmup': 16},
            'expected_config_subset': {'bigram_buckets': 2048,
                                       'bigram_hash': False,
                                       'causal_sdpa': True,
                                       'depth_mix': 'none',
                                       'dim': 768,
                                       'ff': 1721,
                                       'gated_attn': True,
                                       'heads': 12,
                                       'hybrid_layers': None,
                                       'layer_types': ['full',
                                                       'full',
                                                       'full',
                                                       'full',
                                                       'full',
                                                       'full',
                                                       'full',
                                                       'full'],
                                       'layers': 8,
                                       'linear_attn_chunk_size': 64,
                                       'linear_attn_conv_kernel': 4,
                                       'linear_attn_impl': 'chunk',
                                       'linear_attn_ratio': 0.0,
                                       'logit_softcap': 0.0,
                                       'max_seq': 512,
                                       'modern_block': True,
                                       'modern_deltanet': False,
                                       'qk_norm': True,
                                       'rmsnorm': True,
                                       'rope': True,
                                       'smear_gate': False,
                                       'speedrun_tricks': False,
                                       'swiglu': True,
                                       'ttt': {'chunk': 32,
                                               'enabled': True,
                                               'eps': 1e-06,
                                               'heads': 12,
                                               'layers': [0, 4],
                                               'learnable_init': True,
                                               'mode': 'residual'},
                                       'unet_skips': False,
                                       'value_residual': True,
                                       'vocab': 8192},
            'expected_params': 63022463,
            'extra_files': ['src/atomzero/gated_deltanet.py',
                            'src/atomzero/muon.py',
                            'src/atomzero/ttt_memory.py',
                            'src/atomzero/jepa_lm.py',
                            'src/atomzero/jepa.py'],
            'family': 'ttt_residual',
            'model': {'dim': 768, 'ff': 1721, 'heads': 12, 'layers': 8},
            'param_delta_vs_baseline_pct': -0.578523,
            'param_matched': True,
            'source': {'branch': 'research/modern-ttt-screen',
                       'commit': '1e6f424f6c53ebfe8ad342ac0e8811ab1b1a200e',
                       'doc': 'docs/MODERN_TTT_SCREEN_PREREG.md',
                       'worktree': 'C:/Users/biris/AppData/Local/Temp/opencode/modern_ttt_wt',
                       'worktree_name': 'modern_ttt_wt'}},
 'ttt_4l': {'caveats': ['Capacity match: TTT branch adds 3,011,340 params/layer x 4 = '
                        '12,045,360; ff 2048->1394 removes 24*768*654 = 12,054,528; net '
                        '-9,168 params -> 63,017,879, within frozen 1.0% tolerance of '
                        'dense reference 63,389,184 (paired delta -9,168 / -0.014546% vs '
                        'control). CPU-verified exact count is 63,017,879 (the synthesis '
                        'planning estimate 63,019,799 was off by 1,920 and is not '
                        'achievable at integer ff: one ff step = 18,432 params; ff=1394 is '
                        'the nearest valid ff to control, ff=1395 overshoots to '
                        '63,036,311).',
                        'Residual TTT fast-weight memory attached after MLP on '
                        'full-attention blocks 0,2,4,6 (--ttt-every 2): in_norm -> '
                        'q/k/v/beta/gate -> chunk-32 exact causal delta scan -> out_norm * '
                        'gate -> out_proj; mode residual keeps all attention+MLP. Same TTT '
                        'semantics as confirmed Architecture Screen 2 ttt_res_e2 with '
                        'schedule 0,2,4,6.',
                        'TTT modules are attached after trunk construction/initialization '
                        'with RNG restored, so trunk init weights and post-construction '
                        'RNG state match control bit-for-bit for identical geometry (fix '
                        'commit 1e6f424f); ff adjustment changes shared trunk RNG draws as '
                        'in other ff-matched packages. 2D TTT linear matrices '
                        '(q/k/v/gate/out/beta_proj) route to Muon; biases, LayerNorms and '
                        '3D init_state route to AdamW. Wall time and VRAM are descriptive '
                        'only.'],
            'cli_args': ['--modern-block',
                         '--memory-module',
                         'ttt',
                         '--ttt-every',
                         '2',
                         '--ttt-mode',
                         'residual',
                         '--ttt-chunk',
                         '32',
                         '--ttt-heads',
                         '12',
                         '--optimizer',
                         'muon',
                         '--muon-lr',
                         '0.02',
                         '--muon-momentum',
                         '0.95',
                         '--muon-ns-steps',
                         '5',
                         '--muon-wd',
                         '0.1',
                         '--muon-scale',
                         'standard'],
            'description': 'Modern+Muon plus residual TTT fast-weight memory on 4 layers '
                           '(0-indexed layers 0,2,4,6 via --ttt-every 2), chunk 32, TTT '
                           'heads 12 (head_dim 64), eps 1e-6, learnable init on, ff=1394; '
                           '63,017,879 params (-9,168 / -0.014546% vs control; -0.585755% '
                           'vs dense 63,389,184). TTT adds 4 x 3,011,340 = 12,045,360 '
                           'params; SwiGLU ff 2048->1394 removes 24*768*654 = 12,054,528 '
                           'params. Same Modern block + Muon flags and frozen recipe as '
                           'control.',
            'documented_defaults': {'adamw_betas': [0.9, 0.95],
                                    'adamw_lr': 0.0006,
                                    'adamw_weight_decay': 0.1,
                                    'capacity_delta_params_vs_control': -9168,
                                    'depth_mix': 'none',
                                    'dim': 768,
                                    'ff': 1394,
                                    'gated_attn': True,
                                    'head_dim': 64,
                                    'heads': 12,
                                    'layers': 8,
                                    'logit_softcap': 0.0,
                                    'modern_block': True,
                                    'muon_lr': 0.02,
                                    'muon_momentum': 0.95,
                                    'muon_nesterov': True,
                                    'muon_ns_steps': 5,
                                    'muon_scale': 'standard',
                                    'muon_wd': 0.1,
                                    'optimizer': 'muon',
                                    'params': 63017879,
                                    'params_added_by_ttt': 12045360,
                                    'qk_norm': True,
                                    'rmsnorm': True,
                                    'rope': True,
                                    'swiglu': True,
                                    'ttt_chunk': 32,
                                    'ttt_enabled': True,
                                    'ttt_eps': 1e-06,
                                    'ttt_heads': 12,
                                    'ttt_layers': [0, 2, 4, 6],
                                    'ttt_learnable_init': True,
                                    'ttt_mode': 'residual',
                                    'value_residual': True,
                                    'warmup': 16},
            'expected_config_subset': {'bigram_buckets': 2048,
                                       'bigram_hash': False,
                                       'causal_sdpa': True,
                                       'depth_mix': 'none',
                                       'dim': 768,
                                       'ff': 1394,
                                       'gated_attn': True,
                                       'heads': 12,
                                       'hybrid_layers': None,
                                       'layer_types': ['full',
                                                       'full',
                                                       'full',
                                                       'full',
                                                       'full',
                                                       'full',
                                                       'full',
                                                       'full'],
                                       'layers': 8,
                                       'linear_attn_chunk_size': 64,
                                       'linear_attn_conv_kernel': 4,
                                       'linear_attn_impl': 'chunk',
                                       'linear_attn_ratio': 0.0,
                                       'logit_softcap': 0.0,
                                       'max_seq': 512,
                                       'modern_block': True,
                                       'modern_deltanet': False,
                                       'qk_norm': True,
                                       'rmsnorm': True,
                                       'rope': True,
                                       'smear_gate': False,
                                       'speedrun_tricks': False,
                                       'swiglu': True,
                                       'ttt': {'chunk': 32,
                                               'enabled': True,
                                               'eps': 1e-06,
                                               'heads': 12,
                                               'layers': [0, 2, 4, 6],
                                               'learnable_init': True,
                                               'mode': 'residual'},
                                       'unet_skips': False,
                                       'value_residual': True,
                                       'vocab': 8192},
            'expected_params': 63017879,
            'extra_files': ['src/atomzero/gated_deltanet.py',
                            'src/atomzero/muon.py',
                            'src/atomzero/ttt_memory.py',
                            'src/atomzero/jepa_lm.py',
                            'src/atomzero/jepa.py'],
            'family': 'ttt_residual',
            'model': {'dim': 768, 'ff': 1394, 'heads': 12, 'layers': 8},
            'param_delta_vs_baseline_pct': -0.585755,
            'param_matched': True,
            'source': {'branch': 'research/modern-ttt-screen',
                       'commit': '1e6f424f6c53ebfe8ad342ac0e8811ab1b1a200e',
                       'doc': 'docs/MODERN_TTT_SCREEN_PREREG.md',
                       'worktree': 'C:/Users/biris/AppData/Local/Temp/opencode/modern_ttt_wt',
                       'worktree_name': 'modern_ttt_wt'}}}

COMMON_TRAIN_FLAGS = (
    "--corpus", "--out", "--dim", "--layers", "--heads", "--ff", "--seq",
    "--batch", "--grad-accum", "--steps", "--lr", "--warmup", "--seed",
    "--log-every", "--save-every", "--val-every", "--causal-sdpa",
    "--no-checkpoint",
)
TRAIN_FLAG_ONLY = ("--causal-sdpa", "--no-checkpoint")
EVAL_FLAGS_WITH_VALUE = (
    "--checkpoint", "--corpus", "--tokenizer", "--seq", "--windows",
    "--device", "--out",
)
FROZEN_RECIPE_FLAGS = {
    "--corpus", "--out", "--dim", "--layers", "--heads", "--ff", "--seq",
    "--batch", "--grad-accum", "--steps", "--lr", "--warmup", "--seed",
    "--log-every", "--save-every", "--val-every", "--causal-sdpa",
    "--no-checkpoint", "--resume", "--total-steps", "--max-tokens", "--init",
    "--hf-ckpt-repo", "--ddp", "--grad-bucket",
}
FORBIDDEN_RECIPE_FLAGS = (
    "--max-tokens", "--total-steps", "--init", "--hf-ckpt-repo",
    "--ddp", "--grad-bucket",
)
REQUIRED_RUN_FIELDS = (
    "schema_version", "harness", "round", "phase", "phase_key", "candidate",
    "name", "run_id", "arm", "seed", "run_index", "tokens", "steps",
    "train_wall_seconds", "tok_s", "peak_memory_mib",
    "peak_gpu_memory_mib", "peak_rss_mb", "cmd", "eval_cmd", "source",
    "source_commit", "family", "params", "params_expected",
    "baseline_params", "eval_loss", "corpus", "model", "cli_args",
    "expected_config_subset", "architecture_config",
    "config_matches_expected", "param_delta_vs_baseline_pct",
    "config_sha256", "config_sha256_lf", "config_canonical_sha256",
    "source_manifest_sha256", "checkpoint",
)
ALLOWED_ARTIFACT_METADATA = {"runner.log", "corpus_meta.json",
                             "pod_summary.json"}


class DuplicateKeyError(ValueError):
    """Raised when a JSON object contains duplicate keys."""


def _reject_duplicate_pairs(pairs):
    obj = {}
    for key, value in pairs:
        if key in obj:
            raise DuplicateKeyError(f"duplicate JSON key {key!r}")
        obj[key] = value
    return obj


def load_json_strict(path: str | Path, label: str | None = None
                     ) -> tuple[object | None, str | None]:
    p = Path(path)
    name = label or str(p)
    if not p.is_file():
        return None, f"missing {name}"
    try:
        text = p.read_text(encoding="utf-8")
    except Exception as exc:  # noqa: BLE001
        return None, f"cannot read {name}: {exc!r}"
    try:
        return json.loads(text, object_pairs_hook=_reject_duplicate_pairs), None
    except DuplicateKeyError as exc:
        return None, f"corrupt {name}: {exc}"
    except Exception as exc:  # noqa: BLE001
        return None, f"corrupt {name}: {exc!r}"


def load_config_file(path: str | Path) -> tuple[dict | None, str | None]:
    obj, err = load_json_strict(path, f"config {path}")
    if err:
        return None, err
    if not isinstance(obj, dict):
        return None, f"config {path} is not a JSON object"
    return obj, None


def sha256_bytes(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def config_canonical_sha256(cfg) -> str:
    raw = json.dumps(cfg, sort_keys=True,
                     separators=(",", ":")).encode("utf-8")
    return sha256_bytes(raw)


def source_manifest_sha256(manifest) -> str:
    raw = json.dumps(manifest, sort_keys=True,
                     separators=(",", ":")).encode("utf-8")
    return sha256_bytes(raw)


def lf_normalized_sha256(raw: bytes) -> str:
    return sha256_bytes(raw.replace(b"\r\n", b"\n"))


def expected_tokens(cfg: dict) -> int:
    recipe = cfg["recipe"]
    return (int(recipe["steps"]) * int(recipe["batch"])
            * int(recipe["grad_accum"]) * int(recipe["seq"]))


def expected_run_order_from_cfg(cfg: dict) -> list[tuple[str, int]]:
    return [(str(item["arm"]), int(item["seed"]))
            for item in cfg["run_order"]]


def expected_run_order_for(phase_key: str) -> tuple[tuple[str, int], ...]:
    seeds = EXPECTED_SEEDS[phase_key]
    arms = EXPECTED_ARMS[phase_key]
    if phase_key == SCREEN_KEY:
        return tuple((arm, seeds[0]) for arm in arms)
    return tuple((arm, seed) for seed in seeds for arm in arms)


def expected_run_ids(cfg: dict) -> list[str]:
    return [run_id_for(arm, seed)
            for arm, seed in expected_run_order_from_cfg(cfg)]


def arm_spec_for(cfg: dict, arm_name: str) -> dict:
    return cfg["arms"][arm_name]


def resolve_config_path(phase: str | None, candidate: str | None,
                        config_path: str | Path | None = None,
                        base_dir: str | Path | None = None
                        ) -> tuple[Path, str | None]:
    """Resolve (config path, phase_key) from CLI args, fail-closed."""
    base = Path(base_dir) if base_dir is not None else Path(__file__).resolve().parent
    if config_path is not None and str(config_path).strip():
        path = Path(config_path)
        cfg, err = load_config_file(path)
        if err or cfg is None:
            return path, None
        key = cfg.get("phase_key")
        if key not in PHASE_KEYS:
            return path, None
        if phase is not None and phase != EXPECTED_PHASE[key]:
            raise ValueError(
                f"--phase {phase!r} does not match config phase "
                f"{EXPECTED_PHASE[key]!r}")
        if candidate is not None:
            want = EXPECTED_CANDIDATE[key]
            if want is None or candidate != want:
                raise ValueError(
                    f"--candidate {candidate!r} does not match config "
                    f"candidate {want!r}")
        return path, key
    if phase == "screen":
        if candidate not in (None, ""):
            raise ValueError("--candidate is only valid with --phase confirmation")
        return base / EXPECTED_CONFIG_FILE[SCREEN_KEY], SCREEN_KEY
    if phase == "confirmation":
        if candidate not in CANDIDATE_TO_ARM:
            raise ValueError(
                "--phase confirmation requires --candidate "
                "ttt_2l|ttt_4l")
        key = f"confirmation_{candidate}"
        return base / EXPECTED_CONFIG_FILE[key], key
    raise ValueError(
        "specify --phase screen or --phase confirmation --candidate "
        "ttt_2l|ttt_4l")


def frozen_config_problems(cfg, raw_bytes: bytes | None = None,
                           phase_key: str | None = None) -> list[str]:
    """Validate frozen config hashes/manifest fail-closed."""
    problems: list[str] = []
    if not isinstance(cfg, dict):
        return ["config is not an object"]
    key = phase_key if phase_key in PHASE_KEYS else cfg.get("phase_key")
    if key not in PHASE_KEYS:
        return [f"unknown config phase_key {key!r}"]
    got_canon = config_canonical_sha256(cfg)
    want_canon = EXPECTED_CONFIG_CANONICAL_SHA256[key]
    if got_canon != want_canon:
        problems.append(
            f"config canonical sha256={got_canon!r} expected {want_canon!r}")
    if raw_bytes is not None:
        got_lf = lf_normalized_sha256(raw_bytes)
        want_lf = EXPECTED_CONFIG_LF_SHA256[key]
        if got_lf != want_lf:
            problems.append(
                f"config LF sha256={got_lf!r} expected {want_lf!r}")
    manifest = cfg.get("source_manifest")
    if manifest != EXPECTED_SOURCE_MANIFEST:
        problems.append("source_manifest does not match frozen manifest")
    got_manifest = (source_manifest_sha256(manifest)
                    if isinstance(manifest, dict) else None)
    if got_manifest != EXPECTED_SOURCE_MANIFEST_SHA256:
        problems.append(
            f"source_manifest sha256={got_manifest!r} expected "
            f"{EXPECTED_SOURCE_MANIFEST_SHA256!r}")
    return problems


def _check_source(source, label: str, expected: dict,
                  problems: list[str]) -> None:
    if not isinstance(source, dict):
        problems.append(f"{label} must be an object")
        return
    if set(source) != set(expected):
        problems.append(
            f"{label} keys={sorted(source)!r} expected {sorted(expected)!r}")
    for key in ("branch", "worktree_name", "worktree", "commit", "doc"):
        want = expected[key]
        if source.get(key) != want:
            problems.append(
                f"{label}.{key}={source.get(key)!r} expected {want!r}")
    wt = source.get("worktree")
    wt_name = source.get("worktree_name")
    if isinstance(wt, str) and wt.strip() and isinstance(wt_name, str) \
            and wt_name and Path(wt).name != wt_name:
        problems.append(
            f"{label}.worktree basename {Path(wt).name!r} != "
            f"worktree_name {wt_name!r}")


def _expected_capacity_match(phase_key: str) -> dict:
    if phase_key == SCREEN_KEY:
        return {
            "baseline_params": BASELINE_PARAMS,
            "tolerance_pct": CAPACITY_TOLERANCE_PCT,
            "control_arm": CONTROL_ARM,
            "candidate_arms": [TTT_2L_ARM, TTT_4L_ARM],
            "expected_params": {
                CONTROL_ARM: CONTROL_EXPECTED_PARAMS,
                TTT_2L_ARM: TTT_2L_EXPECTED_PARAMS,
                TTT_4L_ARM: TTT_4L_EXPECTED_PARAMS,
            },
            "delta_params_vs_control": {
                CONTROL_ARM: 0,
                TTT_2L_ARM: TTT_2L_EXPECTED_PARAMS - CONTROL_EXPECTED_PARAMS,
                TTT_4L_ARM: TTT_4L_EXPECTED_PARAMS - CONTROL_EXPECTED_PARAMS,
            },
            "delta_pct_vs_control": {
                arm: round(
                    100.0 * (EXPECTED_PARAMS[arm] - CONTROL_EXPECTED_PARAMS)
                    / CONTROL_EXPECTED_PARAMS, 6)
                for arm in ALL_ARMS
            },
        }
    cand = CANDIDATE_TO_ARM[EXPECTED_CANDIDATE[phase_key]]
    return {
        "baseline_params": BASELINE_PARAMS,
        "tolerance_pct": CAPACITY_TOLERANCE_PCT,
        "control_arm": CONTROL_ARM,
        "candidate_arm": cand,
        "expected_params": {
            CONTROL_ARM: CONTROL_EXPECTED_PARAMS,
            cand: EXPECTED_PARAMS[cand],
        },
        "delta_params_vs_control": {
            CONTROL_ARM: 0,
            cand: EXPECTED_PARAMS[cand] - CONTROL_EXPECTED_PARAMS,
        },
        "delta_pct_vs_control": {
            CONTROL_ARM: 0.0,
            cand: round(
                100.0 * (EXPECTED_PARAMS[cand] - CONTROL_EXPECTED_PARAMS)
                / CONTROL_EXPECTED_PARAMS, 6),
        },
        "paired_delta_params_candidate_minus_control": (
            EXPECTED_PARAMS[cand] - CONTROL_EXPECTED_PARAMS),
        "paired_delta_pct_vs_control": round(
            100.0 * (EXPECTED_PARAMS[cand] - CONTROL_EXPECTED_PARAMS)
            / CONTROL_EXPECTED_PARAMS, 6),
    }


def capacity_match_problems(cfg: dict) -> list[str]:
    problems: list[str] = []
    if not isinstance(cfg, dict):
        return ["config is not an object"]
    key = cfg.get("phase_key")
    if key not in PHASE_KEYS:
        return [f"unknown phase_key {key!r}"]
    cm = cfg.get("capacity_match")
    if not isinstance(cm, dict):
        return ["capacity_match must be an object"]
    want_cm = _expected_capacity_match(key)
    exact_map_keys = {"expected_params", "delta_params_vs_control",
                      "delta_pct_vs_control"}
    for k, v in want_cm.items():
        if k in exact_map_keys:
            if cm.get(k) != v:
                problems.append(
                    f"capacity_match.{k}={cm.get(k)!r} expected {v!r}")
        else:
            got = cm.get(k)
            if isinstance(v, float):
                if not finite_number(got) or abs(float(got) - v) > 1e-12:
                    problems.append(
                        f"capacity_match.{k}={got!r} expected {v!r}")
            elif got != v:
                problems.append(
                    f"capacity_match.{k}={got!r} expected {v!r}")
    criterion = cm.get("criterion")
    if not isinstance(criterion, str) or not criterion.strip():
        problems.append("capacity_match.criterion must be non-empty string")
    extra = sorted(set(cm) - set(want_cm) - {"criterion"})
    if extra:
        problems.append(f"capacity_match unexpected keys {extra}")
    arms = cfg.get("arms")
    if not isinstance(arms, dict):
        return problems + ["arms must be an object"]
    tol = cm.get("tolerance_pct")
    for arm_name, arm in arms.items():
        if not isinstance(arm, dict):
            continue
        params = arm.get("expected_params")
        if not is_strict_int(params) or params <= 0:
            problems.append(
                f"arms.{arm_name}.expected_params must be positive int")
            continue
        if params != EXPECTED_PARAMS.get(arm_name):
            problems.append(
                f"arms.{arm_name}.expected_params={params} expected "
                f"{EXPECTED_PARAMS.get(arm_name)}")
        if finite_number(tol):
            delta_pct = (params - BASELINE_PARAMS) / BASELINE_PARAMS * 100.0
            if abs(delta_pct) > float(tol) + 1e-12:
                problems.append(
                    f"arms.{arm_name} params={params} is {delta_pct:.6f}% "
                    f"from dense baseline, exceeds tolerance {tol}%")
            got_pct = arm.get("param_delta_vs_baseline_pct")
            if finite_number(got_pct) and abs(float(got_pct) - delta_pct) > 5e-4:
                problems.append(
                    f"arms.{arm_name}.param_delta_vs_baseline_pct="
                    f"{got_pct!r} inconsistent with computed {delta_pct:.6f}%")
    if not isinstance(tol, (int, float)) or isinstance(tol, bool) \
            or abs(float(tol) - CAPACITY_TOLERANCE_PCT) > 1e-12:
        problems.append(
            f"capacity_match.tolerance_pct={tol!r} expected "
            f"{CAPACITY_TOLERANCE_PCT}")
    return problems


def _validate_seed_scan(cfg: dict, phase_key: str, problems: list[str]) -> None:
    ss = cfg.get("seed_scan")
    if not isinstance(ss, dict):
        problems.append("seed_scan must be an object")
        return
    want_keys = set(SEED_SCAN)
    if set(ss) != want_keys:
        problems.append(
            f"seed_scan keys={sorted(ss)!r} expected {sorted(want_keys)!r}")
    for key in ("requested_screen_seed", "requested_confirmation_seeds",
                "collisions_found", "collision_detail", "fallback_rule",
                "selected_screen_seed", "selected_confirmation_seeds",
                "reserved_seeds_avoided", "method"):
        if ss.get(key) != SEED_SCAN[key]:
            problems.append(f"seed_scan.{key} mismatch")
    selected = ([SELECTED_SCREEN_SEED] if phase_key == SCREEN_KEY
                else list(SELECTED_CONFIRM_SEEDS))
    if cfg.get("seeds") != selected:
        problems.append(f"seeds={cfg.get('seeds')!r} expected {selected!r}")


def _validate_arms(cfg: dict, phase_key: str, problems: list[str]) -> None:
    arms = cfg.get("arms")
    if not isinstance(arms, dict):
        problems.append("arms must be an object")
        return
    expected_arms = EXPECTED_ARMS[phase_key]
    if tuple(arms.keys()) != expected_arms:
        problems.append(
            f"arms keys={list(arms.keys())!r} expected {list(expected_arms)!r}")
    for arm_name in expected_arms:
        arm = arms.get(arm_name)
        spec = ARM_SPECS[arm_name]
        if not isinstance(arm, dict):
            problems.append(f"arms.{arm_name} missing or not an object")
            continue
        if set(arm) != {
                "family", "description", "source", "extra_files", "model",
                "expected_params", "param_delta_vs_baseline_pct",
                "param_matched", "cli_args", "documented_defaults",
                "expected_config_subset", "caveats"}:
            problems.append(
                f"arms.{arm_name} keys={sorted(arm)!r} unexpected")
        for key in ("family", "model", "expected_params",
                    "param_delta_vs_baseline_pct", "param_matched",
                    "extra_files", "cli_args", "documented_defaults",
                    "expected_config_subset"):
            want = spec[key]
            got = arm.get(key)
            if key == "param_delta_vs_baseline_pct":
                if not finite_number(got) or abs(float(got) - float(want)) > 1e-9:
                    problems.append(
                        f"arms.{arm_name}.{key}={got!r} expected {want!r}")
            elif key == "param_matched":
                if got is not True:
                    problems.append(f"arms.{arm_name}.param_matched must be true")
            elif got != want:
                problems.append(
                    f"arms.{arm_name}.{key}={got!r} expected {want!r}")
        if not isinstance(arm.get("description"), str) \
                or not arm["description"].strip():
            problems.append(f"arms.{arm_name}.description must be non-empty")
        cli_args = arm.get("cli_args")
        if isinstance(cli_args, list):
            seen_flags = set()
            for tok in cli_args:
                if not isinstance(tok, str) or not tok.startswith("--"):
                    continue
                flag = tok.split("=", 1)[0]
                if flag in FROZEN_RECIPE_FLAGS:
                    problems.append(
                        f"arms.{arm_name}.cli_args overrides frozen "
                        f"recipe flag {flag}")
                if flag in seen_flags:
                    problems.append(
                        f"arms.{arm_name}.cli_args repeats flag {flag}")
                seen_flags.add(flag)
        _check_source(arm.get("source"), f"arms.{arm_name}.source",
                      spec["source"], problems)
        if not isinstance(arm.get("caveats"), list) or not arm["caveats"] \
                or not all(isinstance(x, str) and x.strip()
                           for x in arm["caveats"]):
            problems.append(f"arms.{arm_name}.caveats must be non-empty")


def _validate_decision(cfg: dict, phase_key: str, problems: list[str]) -> None:
    decision = cfg.get("decision")
    if not isinstance(decision, dict):
        problems.append("decision must be an object")
        return
    if phase_key == SCREEN_KEY:
        if decision.get("all_runs_required") != 3:
            problems.append("decision.all_runs_required must be 3")
        if decision.get("control_arm") != CONTROL_ARM:
            problems.append(
                f"decision.control_arm={decision.get('control_arm')!r} "
                f"expected {CONTROL_ARM!r}")
        cands = decision.get("candidates")
        if not isinstance(cands, dict) \
                or set(cands) != {"ttt_2l", "ttt_4l"}:
            problems.append("decision.candidates must map ttt_2l/ttt_4l")
        else:
            for cand, arm in CANDIDATE_TO_ARM.items():
                rec = cands.get(cand)
                if not isinstance(rec, dict) or rec.get("arm") != arm:
                    problems.append(
                        f"decision.candidates.{cand}.arm must be {arm!r}")
                elif rec.get("screen_threshold_nats") != SCREEN_THRESHOLD_NATS:
                    problems.append(
                        f"decision.candidates.{cand}.screen_threshold_nats "
                        f"must be {SCREEN_THRESHOLD_NATS}")
                elif not isinstance(rec.get("pass_rule"), str) \
                        or not rec["pass_rule"].strip():
                    problems.append(
                        f"decision.candidates.{cand}.pass_rule must be "
                        "non-empty")
        if decision.get("screen_threshold_nats") != SCREEN_THRESHOLD_NATS:
            problems.append(
                f"decision.screen_threshold_nats="
                f"{decision.get('screen_threshold_nats')!r} expected "
                f"{SCREEN_THRESHOLD_NATS!r}")
        if decision.get("threshold_float_tolerance_nats") != \
                THRESHOLD_FLOAT_TOL:
            problems.append("decision.threshold_float_tolerance_nats mismatch")
        tb = decision.get("tie_break")
        if not isinstance(tb, dict):
            problems.append("decision.tie_break must be an object")
        else:
            if tb.get("practical_tie_threshold_nats") != \
                    PRACTICAL_TIE_THRESHOLD_NATS:
                problems.append(
                    "decision.tie_break.practical_tie_threshold_nats must be "
                    f"{PRACTICAL_TIE_THRESHOLD_NATS}")
            if tb.get("practical_tie_choice") != "ttt_2l":
                problems.append(
                    "decision.tie_break.practical_tie_choice must be "
                    "ttt_2l")
            for k in ("both_pass_rule", "note"):
                if not isinstance(tb.get(k), str) or not tb[k].strip():
                    problems.append(
                        f"decision.tie_break.{k} must be non-empty string")
        for key in ("pass_rule", "fail_rule", "no_data_rule", "no_claim",
                    "fairness", "no_go_rule"):
            val = decision.get(key)
            if not isinstance(val, str) or not val.strip():
                problems.append(f"decision.{key} must be non-empty string")
        no_claim = str(decision.get("no_claim") or "").lower()
        for token in ("not a release", "asi", "terminal-bench"):
            if token not in no_claim:
                problems.append(
                    f"decision.no_claim must contain {token!r} wording")
        if decision.get("no_go_if_neither_passes") is not True:
            problems.append("decision.no_go_if_neither_passes must be true")
        if decision.get("candidate_selection") != (
                "both pass -> lower screen eval loss; if |eval loss "
                "difference| <= 0.005 nats (1e-12 tolerance) choose "
                "ttt_2l; one passes -> that candidate; neither -> NO-GO"):
            problems.append("decision.candidate_selection must match frozen rule")
        if not isinstance(decision.get("report_metrics"), list) \
                or not decision["report_metrics"]:
            problems.append("decision.report_metrics must be non-empty list")
        if not isinstance(decision.get("caveats"), list) \
                or not decision["caveats"]:
            problems.append("decision.caveats must be non-empty list")
        return

    # Confirmation decision.
    cand = EXPECTED_CANDIDATE[phase_key]
    arm = CANDIDATE_TO_ARM[cand]
    if decision.get("all_runs_required") != 6:
        problems.append("decision.all_runs_required must be 6")
    if decision.get("seeds_required") != 3:
        problems.append("decision.seeds_required must be 3")
    if decision.get("comparator_arm") != CONTROL_ARM:
        problems.append(
            f"decision.comparator_arm={decision.get('comparator_arm')!r} "
            f"expected {CONTROL_ARM!r}")
    if decision.get("candidate_arm") != arm:
        problems.append(
            f"decision.candidate_arm={decision.get('candidate_arm')!r} "
            f"expected {arm!r}")
    if decision.get("candidate") != cand:
        problems.append(
            f"decision.candidate={decision.get('candidate')!r} expected {cand!r}")
    if decision.get("require_all_per_seed_deltas_negative") is not True:
        problems.append(
            "decision.require_all_per_seed_deltas_negative must be true")
    thr = decision.get("mean_delta_threshold_nats")
    if not finite_number(thr) or abs(float(thr) - CONFIRM_THRESHOLD_NATS) > 1e-12:
        problems.append(
            f"decision.mean_delta_threshold_nats={thr!r} expected "
            f"{CONFIRM_THRESHOLD_NATS!r}")
    if decision.get("threshold_float_tolerance_nats") != THRESHOLD_FLOAT_TOL:
        problems.append("decision.threshold_float_tolerance_nats mismatch")
    for key in ("pass_rule", "fail_rule", "no_data_rule", "no_claim",
                "fairness"):
        val = decision.get(key)
        if not isinstance(val, str) or not val.strip():
            problems.append(f"decision.{key} must be non-empty string")
    no_claim = str(decision.get("no_claim") or "").lower()
    for token in ("confirmation", "not a release", "asi", "terminal-bench"):
        if token not in no_claim:
            problems.append(
                f"decision.no_claim must contain {token!r} wording")
    if not isinstance(decision.get("report_metrics"), list) \
            or not decision["report_metrics"]:
        problems.append("decision.report_metrics must be non-empty list")
    caveats = decision.get("caveats")
    if not isinstance(caveats, list) or not caveats:
        problems.append("decision.caveats must be non-empty list")
    else:
        joined = " ".join(str(x).lower() for x in caveats)
        if "seq 512" not in joined or "long-context" not in joined:
            problems.append(
                "decision.caveats must state long-context claims are not "
                "supported by seq 512")
        if cand not in ("ttt_2l", "ttt_4l"):
            problems.append(f"decision.candidate={cand!r} invalid")
        if "ttt" not in joined:
            problems.append(
                "decision.caveats must mention the TTT residual stack")


def validate_config(cfg) -> list[str]:
    """Validate a frozen phase config; return a list of problems."""
    problems: list[str] = []
    if not isinstance(cfg, dict):
        return ["config is not an object"]
    extra_keys = sorted(set(cfg) - EXPECTED_TOP_LEVEL_KEYS)
    if extra_keys:
        problems.append(f"config has unexpected top-level keys {extra_keys}")
    missing_keys = sorted(EXPECTED_TOP_LEVEL_KEYS - set(cfg))
    if missing_keys:
        problems.append(f"config missing top-level keys {missing_keys}")
    phase_key = cfg.get("phase_key")
    if phase_key not in PHASE_KEYS:
        problems.append(
            f"phase_key={phase_key!r} expected one of {list(PHASE_KEYS)}")
        return problems

    if cfg.get("schema_version") != EXPECTED_SCHEMA_VERSION:
        problems.append(
            f"schema_version={cfg.get('schema_version')!r} expected "
            f"{EXPECTED_SCHEMA_VERSION}")
    if cfg.get("harness") != EXPECTED_HARNESS:
        problems.append(
            f"harness={cfg.get('harness')!r} expected {EXPECTED_HARNESS!r}")
    if cfg.get("round") != EXPECTED_ROUND[phase_key]:
        problems.append(
            f"round={cfg.get('round')!r} expected {EXPECTED_ROUND[phase_key]!r}")
    if cfg.get("phase") != EXPECTED_PHASE[phase_key]:
        problems.append(
            f"phase={cfg.get('phase')!r} expected {EXPECTED_PHASE[phase_key]!r}")
    if cfg.get("candidate") != EXPECTED_CANDIDATE[phase_key]:
        problems.append(
            f"candidate={cfg.get('candidate')!r} expected "
            f"{EXPECTED_CANDIDATE[phase_key]!r}")
    if cfg.get("name") != EXPECTED_NAME[phase_key]:
        problems.append(
            f"name={cfg.get('name')!r} expected {EXPECTED_NAME[phase_key]!r}")
    if cfg.get("created_utc") != EXPECTED_CREATED_UTC:
        problems.append(
            f"created_utc={cfg.get('created_utc')!r} expected "
            f"{EXPECTED_CREATED_UTC!r}")
    if cfg.get("base_commit") != EXPECTED_BASE_COMMIT:
        problems.append(
            f"base_commit={cfg.get('base_commit')!r} expected "
            f"{EXPECTED_BASE_COMMIT!r}")
    if not isinstance(cfg.get("purpose"), str) or not cfg["purpose"].strip():
        problems.append("purpose must be a non-empty string")

    _validate_seed_scan(cfg, phase_key, problems)

    expected_order = expected_run_order_for(phase_key)
    run_order = cfg.get("run_order")
    if not isinstance(run_order, list):
        problems.append("run_order must be a list")
    elif len(run_order) != EXPECTED_ALL_RUNS_REQUIRED[phase_key]:
        problems.append(
            f"run_order length {len(run_order)} expected "
            f"{EXPECTED_ALL_RUNS_REQUIRED[phase_key]}")
    else:
        parsed = []
        for idx, item in enumerate(run_order):
            if not isinstance(item, dict) or set(item) != {"arm", "seed"}:
                problems.append(
                    f"run_order[{idx}] must be an object with arm/seed")
                continue
            parsed.append((item.get("arm"), item.get("seed")))
        if tuple(parsed) != expected_order:
            problems.append(
                f"run_order={parsed!r} expected "
                f"{[list(x) for x in expected_order]!r}")
    # Duplicate seed/arm pairs rejected by the exact expected order check too;
    # check explicit duplicates for clearer diagnostics.
    if isinstance(run_order, list):
        seen = set()
        for item in run_order:
            if isinstance(item, dict):
                key = (item.get("arm"), item.get("seed"))
                if key in seen:
                    problems.append(f"run_order duplicate entry {key!r}")
                seen.add(key)

    manifest = cfg.get("source_manifest")
    if manifest != EXPECTED_SOURCE_MANIFEST:
        problems.append("source_manifest mismatch")
    manifest_sha = (source_manifest_sha256(manifest)
                    if isinstance(manifest, dict) else None)
    if manifest_sha != EXPECTED_SOURCE_MANIFEST_SHA256:
        problems.append(
            "source_manifest sha256 mismatch expected "
            f"{EXPECTED_SOURCE_MANIFEST_SHA256!r}")

    _validate_arms(cfg, phase_key, problems)
    problems.extend(capacity_match_problems(cfg))

    opt = cfg.get("optimizer")
    if not isinstance(opt, dict):
        problems.append("optimizer must be an object")
    else:
        for key, want in EXPECTED_OPTIMIZER.items():
            got = opt.get(key)
            if key == "adamw_lr":
                if not finite_number(got) or abs(float(got) - want) > 1e-12:
                    problems.append(f"optimizer.{key}={got!r} expected {want!r}")
            elif got != want:
                problems.append(f"optimizer.{key}={got!r} expected {want!r}")
        extra = sorted(set(opt) - set(EXPECTED_OPTIMIZER) - {"note"})
        if extra:
            problems.append(f"optimizer unexpected keys {extra}")
        if not isinstance(opt.get("note"), str) or not opt["note"].strip():
            problems.append("optimizer.note must be non-empty string")

    recipe = cfg.get("recipe")
    if not isinstance(recipe, dict):
        problems.append("recipe must be an object")
    else:
        for key, want in EXPECTED_RECIPE.items():
            got = recipe.get(key)
            if isinstance(want, bool):
                if got is not want:
                    problems.append(f"recipe.{key}={got!r} expected {want!r}")
            elif isinstance(want, float):
                if not finite_number(got) or abs(float(got) - want) > 1e-12:
                    problems.append(f"recipe.{key}={got!r} expected {want!r}")
            elif got != want:
                problems.append(f"recipe.{key}={got!r} expected {want!r}")
        extra = sorted(set(recipe) - set(EXPECTED_RECIPE) - {"note"})
        if extra:
            problems.append(f"recipe unexpected keys {extra}")
        if not isinstance(recipe.get("note"), str) or not recipe["note"].strip():
            problems.append("recipe.note must be non-empty string")
        try:
            computed = (int(recipe["steps"]) * int(recipe["batch"])
                        * int(recipe["grad_accum"]) * int(recipe["seq"]))
            if computed != int(recipe["tokens"]) \
                    or computed != EXPECTED_RECIPE["tokens"]:
                problems.append("recipe tokens mismatch")
            if computed != int(recipe["tokens_per_step"]) * int(recipe["steps"]):
                problems.append("recipe tokens != tokens_per_step * steps")
        except Exception as exc:  # noqa: BLE001
            problems.append(f"recipe numeric fields invalid: {exc!r}")

    corpus = cfg.get("corpus")
    if not isinstance(corpus, dict):
        problems.append("corpus must be an object")
    else:
        for key, want in EXPECTED_CORPUS.items():
            if corpus.get(key) != want:
                problems.append(f"corpus.{key}={corpus.get(key)!r} expected {want!r}")
        extra = sorted(set(corpus) - set(EXPECTED_CORPUS) - {"note"})
        if extra:
            problems.append(f"corpus unexpected keys {extra}")
        if not isinstance(corpus.get("note"), str) or not corpus["note"].strip():
            problems.append("corpus.note must be non-empty string")

    ev = cfg.get("eval")
    if not isinstance(ev, dict):
        problems.append("eval must be an object")
    else:
        for key, want in EXPECTED_EVAL.items():
            if ev.get(key) != want:
                problems.append(f"eval.{key}={ev.get(key)!r} expected {want!r}")
        extra = sorted(set(ev) - set(EXPECTED_EVAL) - {"note"})
        if extra:
            problems.append(f"eval unexpected keys {extra}")
        if not isinstance(ev.get("note"), str) or not ev["note"].strip():
            problems.append("eval.note must be non-empty string")

    _validate_decision(cfg, phase_key, problems)

    budget = cfg.get("budget")
    if not isinstance(budget, dict):
        problems.append("budget must be an object")
    else:
        if "RTX 4090" not in str(budget.get("pod_gpu", "")):
            problems.append("budget.pod_gpu must mention RTX 4090")
        if budget.get("pod_count") != 1:
            problems.append("budget.pod_count must be 1")
        if budget.get("sequential_runs") != EXPECTED_ALL_RUNS_REQUIRED[phase_key]:
            problems.append(
                f"budget.sequential_runs must be "
                f"{EXPECTED_ALL_RUNS_REQUIRED[phase_key]}")
        ttl = budget.get("ttl_hours")
        if not finite_number(ttl) or abs(float(ttl) - EXPECTED_TTL_HOURS[phase_key]) > 1e-9:
            problems.append(
                f"budget.ttl_hours={ttl!r} expected "
                f"{EXPECTED_TTL_HOURS[phase_key]}")
        cap = budget.get("spend_cap_usd")
        if not finite_number(cap) or abs(float(cap) - EXPECTED_SPEND_CAP_USD[phase_key]) > 1e-9:
            problems.append(
                f"budget.spend_cap_usd={cap!r} expected "
                f"{EXPECTED_SPEND_CAP_USD[phase_key]}")
        price = budget.get("price_per_hour_usd")
        if not finite_number(price) or float(price) <= 0:
            problems.append("budget.price_per_hour_usd must be > 0")
        est_h = budget.get("estimated_wall_hours")
        est_cost = budget.get("estimated_cost_usd")
        want_h = EXPECTED_ESTIMATED_WALL_HOURS[phase_key]
        want_cost = EXPECTED_ESTIMATED_COST_USD[phase_key]
        if not finite_number(est_h) or abs(float(est_h) - want_h) > 1e-9:
            problems.append(
                f"budget.estimated_wall_hours={est_h!r} expected {want_h}")
        if not finite_number(est_cost) or abs(float(est_cost) - want_cost) > 1e-9:
            problems.append(
                f"budget.estimated_cost_usd={est_cost!r} expected {want_cost}")
        if finite_number(est_cost) and finite_number(cap) \
                and float(est_cost) > float(cap):
            problems.append("budget.estimated_cost_usd exceeds spend_cap_usd")
        if not isinstance(budget.get("note"), str) or not budget["note"].strip():
            problems.append("budget.note must be non-empty string")
        extra = sorted(set(budget) - {
            "pod_gpu", "pod_count", "sequential_runs", "price_per_hour_usd",
            "estimated_wall_hours", "estimated_cost_usd", "ttl_hours",
            "spend_cap_usd", "note"})
        if extra:
            problems.append(f"budget unexpected keys {extra}")

    runner = cfg.get("runner")
    if not isinstance(runner, dict):
        problems.append("runner must be an object")
    else:
        if runner.get("workspace") != EXPECTED_WORKSPACE:
            problems.append(
                f"runner.workspace={runner.get('workspace')!r} expected "
                f"{EXPECTED_WORKSPACE!r}")
        for key, want in EXPECTED_RUNNER.items():
            val = runner.get(key)
            if isinstance(want, bool):
                if val is not want:
                    problems.append(f"runner.{key}={val!r} expected {want!r}")
            elif not is_strict_int(val, want):
                problems.append(f"runner.{key}={val!r} expected {want!r}")
        extra = sorted(set(runner) - set(EXPECTED_RUNNER) - {"workspace", "note"})
        if extra:
            problems.append(f"runner unexpected keys {extra}")
        if not isinstance(runner.get("note"), str) or not runner["note"].strip():
            problems.append("runner.note must be non-empty string")

    resume = cfg.get("resume")
    if not isinstance(resume, dict) or not resume:
        problems.append("resume must be a non-empty object")
    else:
        for key in ("skip_run_if", "partial_training", "failed_run_policy",
                    "note"):
            if not isinstance(resume.get(key), str) or not resume[key].strip():
                problems.append(f"resume.{key} must be non-empty string")

    got_canon = config_canonical_sha256(cfg)
    want_canon = EXPECTED_CONFIG_CANONICAL_SHA256[phase_key]
    if got_canon != want_canon:
        problems.append(
            f"config canonical sha256={got_canon!r} expected {want_canon!r}")
    return problems


def validate_umbrella_config(cfg, raw_bytes: bytes | None = None) -> list[str]:
    """Validate the umbrella index config containing both phases and arms."""
    problems: list[str] = []
    if not isinstance(cfg, dict):
        return ["umbrella config is not an object"]
    want_keys = {
        "schema_version", "harness", "kind", "created_utc", "base_commit",
        "source_commit", "requested_seeds", "selected_seeds", "seed_scan",
        "phases", "arms", "decision_summary",
    }
    if set(cfg) != want_keys:
        problems.append(
            f"umbrella keys={sorted(cfg)!r} expected {sorted(want_keys)!r}")
    if cfg.get("schema_version") != 1:
        problems.append("umbrella schema_version must be 1")
    if cfg.get("harness") != EXPECTED_HARNESS:
        problems.append("umbrella harness mismatch")
    if cfg.get("kind") != "umbrella_index":
        problems.append("umbrella kind must be umbrella_index")
    if cfg.get("created_utc") != EXPECTED_CREATED_UTC:
        problems.append("umbrella created_utc mismatch")
    if cfg.get("base_commit") != EXPECTED_BASE_COMMIT:
        problems.append("umbrella base_commit mismatch")
    if cfg.get("source_commit") != EXPECTED_SOURCE_COMMIT:
        problems.append("umbrella source_commit mismatch")
    if cfg.get("requested_seeds") != {
            "screen": REQUESTED_SCREEN_SEED,
            "confirmation": list(REQUESTED_CONFIRM_SEEDS)}:
        problems.append("umbrella requested_seeds mismatch")
    if cfg.get("selected_seeds") != {
            "screen": SELECTED_SCREEN_SEED,
            "confirmation": list(SELECTED_CONFIRM_SEEDS)}:
        problems.append("umbrella selected_seeds mismatch")
    if cfg.get("seed_scan") != SEED_SCAN:
        problems.append("umbrella seed_scan mismatch")
    phases = cfg.get("phases")
    if not isinstance(phases, dict) or set(phases) != set(PHASE_KEYS):
        problems.append("umbrella phases must contain screen + 2 confirmations")
    else:
        for key in PHASE_KEYS:
            rec = phases.get(key)
            if not isinstance(rec, dict):
                problems.append(f"umbrella phases.{key} must be object")
                continue
            want = {
                "phase": EXPECTED_PHASE[key],
                "phase_key": key,
                "candidate": EXPECTED_CANDIDATE[key],
                "config": f"research/{EXPECTED_CONFIG_FILE[key]}",
                "config_sha256_lf": EXPECTED_CONFIG_LF_SHA256[key],
                "config_canonical_sha256":
                    EXPECTED_CONFIG_CANONICAL_SHA256[key],
                "round": EXPECTED_ROUND[key],
                "name": EXPECTED_NAME[key],
                "seeds": list(EXPECTED_SEEDS[key]),
                "arms": list(EXPECTED_ARMS[key]),
                "expected_params": {
                    arm: EXPECTED_PARAMS[arm] for arm in EXPECTED_ARMS[key]},
                "expected_runs": EXPECTED_ALL_RUNS_REQUIRED[key],
                "budget": {
                    "ttl_hours": EXPECTED_TTL_HOURS[key],
                    "spend_cap_usd": EXPECTED_SPEND_CAP_USD[key],
                },
            }
            for k, v in want.items():
                if rec.get(k) != v:
                    problems.append(
                        f"umbrella phases.{key}.{k}={rec.get(k)!r} expected {v!r}")
            extra = sorted(set(rec) - set(want))
            if extra:
                problems.append(f"umbrella phases.{key} unexpected keys {extra}")
    arms = cfg.get("arms")
    if not isinstance(arms, dict) or set(arms) != set(ALL_ARMS):
        problems.append("umbrella arms must contain the three arms")
    else:
        for arm in ALL_ARMS:
            rec = arms.get(arm)
            if not isinstance(rec, dict):
                problems.append(f"umbrella arms.{arm} must be object")
                continue
            spec = ARM_SPECS[arm]
            want = {
                "model": spec["model"],
                "expected_params": spec["expected_params"],
                "param_delta_vs_baseline_pct":
                    spec["param_delta_vs_baseline_pct"],
                "cli_args": spec["cli_args"],
                "ff": spec["model"]["ff"],
                "modern_block": True,
                "ttt_enabled":
                    spec["expected_config_subset"]["ttt"]["enabled"],
                "ttt_layers":
                    spec["expected_config_subset"]["ttt"].get("layers", []),
                "ttt_mode": "residual",
                "ttt_chunk": 32,
                "ttt_heads": 12,
                "source_manifest_sha256": EXPECTED_SOURCE_MANIFEST_SHA256,
            }
            for k, v in want.items():
                if rec.get(k) != v:
                    problems.append(
                        f"umbrella arms.{arm}.{k}={rec.get(k)!r} expected {v!r}")
            extra = sorted(set(rec) - set(want))
            if extra:
                problems.append(f"umbrella arms.{arm} unexpected keys {extra}")
    ds = cfg.get("decision_summary")
    if not isinstance(ds, dict):
        problems.append("umbrella decision_summary must be object")
    else:
        for key in ("screen_gate", "confirmation_gate", "tie_break",
                    "candidate_launch_rule", "no_claim"):
            if not isinstance(ds.get(key), str) or not ds[key].strip():
                problems.append(f"umbrella decision_summary.{key} missing")
    if raw_bytes is not None:
        got_lf = lf_normalized_sha256(raw_bytes)
        if got_lf != EXPECTED_UMBRELLA_LF_SHA256:
            problems.append(
                f"umbrella LF sha256={got_lf!r} expected "
                f"{EXPECTED_UMBRELLA_LF_SHA256!r}")
    got_canon = config_canonical_sha256(cfg)
    if got_canon != EXPECTED_UMBRELLA_CANONICAL_SHA256:
        problems.append(
            f"umbrella canonical sha256={got_canon!r} expected "
            f"{EXPECTED_UMBRELLA_CANONICAL_SHA256!r}")
    return problems


def artifact_set_problems(artifacts_dir: str | Path, cfg: dict) -> list[str]:
    """Fail-closed check for missing/extra/duplicate run directories."""
    artifacts = Path(artifacts_dir)
    problems: list[str] = []
    if not artifacts.is_dir():
        return [f"artifacts directory not found: {artifacts}"]
    expected = set(expected_run_ids(cfg))
    allowed_dirs = expected
    allowed_files = set(ALLOWED_ARTIFACT_METADATA)
    for child in sorted(artifacts.iterdir(), key=lambda p: p.name):
        name = child.name
        if child.is_dir():
            if name not in allowed_dirs:
                problems.append(
                    f"unexpected extra artifact directory: {name}")
        elif child.is_file():
            if name not in allowed_files:
                problems.append(f"unexpected extra artifact file: {name}")
        else:
            problems.append(f"unexpected artifact entry: {name}")
    return problems


def training_log_problems(cfg: dict, arm_name: str, seed: int,
                          run_dir: str | Path) -> list[str]:
    """Fail-closed validation of ``ckpt/train_log.jsonl`` training evidence.

    The trainer writes one JSON object per logged training row into
    ``<out>/train_log.jsonl`` (with ``<out>`` being the run's ``ckpt`` dir);
    a completed run always ends with a row carrying the final
    ``step``/``tokens``/finite ``loss``.  This is training evidence, not a
    model checkpoint, and must be retained/validated separately from the
    checkpoint policy.
    """
    run_id = run_id_for(arm_name, seed)
    path = Path(run_dir) / "ckpt" / "train_log.jsonl"
    if not path.is_file():
        return [f"{run_id}: missing ckpt/train_log.jsonl training evidence"]
    try:
        size = path.stat().st_size
    except OSError as exc:
        return [f"{run_id}: cannot stat ckpt/train_log.jsonl: {exc!r}"]
    if size <= 0:
        return [f"{run_id}: empty ckpt/train_log.jsonl training evidence"]
    try:
        text = path.read_text(encoding="utf-8")
    except Exception as exc:  # noqa: BLE001
        return [f"{run_id}: cannot read ckpt/train_log.jsonl: {exc!r}"]
    steps = int(cfg["recipe"]["steps"])
    tokens = expected_tokens(cfg)
    problems: list[str] = []
    rows = 0
    final_row = None
    for lineno, line in enumerate(text.splitlines(), start=1):
        if not line.strip():
            continue
        try:
            obj = json.loads(line)
        except Exception as exc:  # noqa: BLE001
            problems.append(
                f"{run_id}: ckpt/train_log.jsonl line {lineno} invalid JSON: "
                f"{exc!r}")
            continue
        if not isinstance(obj, dict):
            problems.append(
                f"{run_id}: ckpt/train_log.jsonl line {lineno} is not a JSON "
                "object")
            continue
        rows += 1
        if is_strict_int(obj.get("step"), steps) \
                and is_strict_int(obj.get("tokens"), tokens):
            final_row = obj
    if rows == 0:
        problems.append(
            f"{run_id}: ckpt/train_log.jsonl has no training rows")
    elif final_row is None:
        problems.append(
            f"{run_id}: ckpt/train_log.jsonl missing final step={steps} "
            f"tokens={tokens} row")
    else:
        if not finite_number(final_row.get("loss")):
            problems.append(
                f"{run_id}: ckpt/train_log.jsonl final row loss invalid")
        if "val_loss" in final_row \
                and not finite_number(final_row.get("val_loss")):
            problems.append(
                f"{run_id}: ckpt/train_log.jsonl final row val_loss invalid")
    return problems


def _validate_train_cmd(cmd: list, cfg: dict, arm_name: str, seed: int,
                        problems: list[str]) -> None:
    arm = cfg["arms"][arm_name]
    recipe = cfg["recipe"]
    model = arm["model"]
    prefix = f"{run_id_for(arm_name, seed)}: cmd"
    if not isinstance(cmd, list) or not cmd \
            or not all(isinstance(x, str) for x in cmd):
        problems.append(f"{prefix} must be non-empty list[str]")
        return
    if not any(x.endswith("research/train_dense_lm.py")
               or x.endswith("train_dense_lm.py") for x in cmd):
        problems.append(f"{prefix} does not invoke research/train_dense_lm.py")
    expected_values = {
        "--dim": str(model["dim"]),
        "--layers": str(model["layers"]),
        "--heads": str(model["heads"]),
        "--ff": str(model["ff"]),
        "--seq": str(recipe["seq"]),
        "--batch": str(recipe["batch"]),
        "--grad-accum": str(recipe["grad_accum"]),
        "--steps": str(recipe["steps"]),
        "--warmup": str(recipe["warmup"]),
        "--seed": str(seed),
        "--log-every": str(recipe["log_every"]),
        "--save-every": str(recipe["save_every"]),
        "--val-every": str(recipe["val_every"]),
    }
    for flag, want in expected_values.items():
        got = _arg_value(cmd, flag)
        if got != want:
            problems.append(f"{prefix} {flag}={got!r} expected {want!r}")
    lr = _arg_value(cmd, "--lr")
    try:
        lr_val = float(lr)
    except (TypeError, ValueError):
        lr_val = None
    if lr_val is None or abs(lr_val - float(recipe["lr"])) > 1e-12:
        problems.append(f"{prefix} --lr={lr!r} expected {recipe['lr']}")
    for flag in ("--corpus", "--out"):
        if not _arg_value(cmd, flag):
            problems.append(f"{prefix} missing {flag} value")
    if recipe.get("causal_sdpa") and "--causal-sdpa" not in cmd:
        problems.append(f"{prefix} missing --causal-sdpa")
    if not recipe.get("causal_sdpa") and "--causal-sdpa" in cmd:
        problems.append(f"{prefix} unexpected --causal-sdpa")
    if recipe.get("gradient_checkpointing") is False \
            and "--no-checkpoint" not in cmd:
        problems.append(f"{prefix} missing --no-checkpoint")
    if recipe.get("gradient_checkpointing") is True \
            and "--no-checkpoint" in cmd:
        problems.append(f"{prefix} unexpected --no-checkpoint")
    expected_cli = [str(x) for x in arm.get("cli_args", [])]
    if not _contains_sequence(cmd, expected_cli):
        problems.append(
            f"{prefix} missing configured cli_args {arm.get('cli_args')}")
    expected_flags = set(COMMON_TRAIN_FLAGS)
    expected_cli_flags = {tok.split("=", 1)[0] for tok in expected_cli
                          if tok.startswith("--")}
    expected_flags |= expected_cli_flags
    counts = _flag_counts(cmd)
    for flag, count in counts.items():
        if flag not in expected_flags:
            problems.append(f"{prefix} unexpected flag {flag}")
        elif flag in TRAIN_FLAG_ONLY:
            if count != 1:
                problems.append(
                    f"{prefix} flag {flag} occurs {count} times expected 1")
        elif flag in expected_cli_flags:
            want_count = sum(1 for tok in expected_cli if tok == flag
                             or tok.startswith(flag + "="))
            if count != want_count:
                problems.append(
                    f"{prefix} arm flag {flag} occurs {count} times expected "
                    f"{want_count}")
        elif count != 1:
            problems.append(
                f"{prefix} flag {flag} occurs {count} times expected 1")
    for flag in expected_cli_flags:
        if flag not in counts:
            problems.append(f"{prefix} missing configured arm flag {flag}")
    for flag in FORBIDDEN_RECIPE_FLAGS:
        if flag in cmd:
            problems.append(f"{prefix} has forbidden recipe flag {flag}")


def _validate_eval_cmd(cmd: list, cfg: dict, arm_name: str, seed: int,
                       problems: list[str]) -> None:
    ev = cfg["eval"]
    run_id = run_id_for(arm_name, seed)
    prefix = f"{run_id}: eval_cmd"
    if not isinstance(cmd, list) or not cmd \
            or not all(isinstance(x, str) for x in cmd):
        problems.append(f"{prefix} must be non-empty list[str]")
        return
    if not any(x.endswith("research/eval_pretrain.py")
               or x.endswith("eval_pretrain.py") for x in cmd):
        problems.append(f"{prefix} does not invoke research/eval_pretrain.py")
    for flag, want in (("--seq", str(ev["seq"])),
                       ("--windows", str(ev["windows"])),
                       ("--device", str(ev["device"]))):
        got = _arg_value(cmd, flag)
        if got != want:
            problems.append(f"{prefix} {flag}={got!r} expected {want!r}")
    for flag in ("--checkpoint", "--corpus", "--tokenizer", "--out"):
        if not _arg_value(cmd, flag):
            problems.append(f"{prefix} missing {flag} value")
    ckpt = _arg_value(cmd, "--checkpoint") or ""
    if ckpt:
        if Path(ckpt).name != "ckpt":
            problems.append(f"{prefix} --checkpoint should point at ckpt dir")
        if run_id not in Path(ckpt).parts:
            problems.append(
                f"{prefix} --checkpoint path does not belong to {run_id}")
    out_path = _arg_value(cmd, "--out") or ""
    if out_path:
        if Path(out_path).name not in ("eval.json", "eval.json.tmp"):
            problems.append(f"{prefix} --out unexpected basename")
        if run_id not in Path(out_path).parts:
            problems.append(
                f"{prefix} --out path does not belong to {run_id}")
    tok = _arg_value(cmd, "--tokenizer") or ""
    if tok and Path(tok).name != Path(ev["tokenizer"]).name:
        problems.append(f"{prefix} --tokenizer basename mismatch")
    counts = _flag_counts(cmd)
    for flag, count in counts.items():
        if flag not in EVAL_FLAGS_WITH_VALUE:
            problems.append(f"{prefix} unexpected flag {flag}")
        elif count != 1:
            problems.append(
                f"{prefix} flag {flag} occurs {count} times expected 1")


def _validate_eval_config(entry_config, arm_name: str, cfg: dict,
                          problems: list[str]) -> None:
    model = cfg["arms"][arm_name]["model"]
    prefix = f"{arm_name}: eval.config"
    if not isinstance(entry_config, dict):
        problems.append(f"{prefix} missing or not an object")
        return
    for key, want in (("vocab", 8192), ("dim", model["dim"]),
                      ("layers", model["layers"]), ("heads", model["heads"]),
                      ("ff", model["ff"]), ("max_seq", cfg["eval"]["seq"])):
        if entry_config.get(key) != want:
            problems.append(
                f"{prefix}.{key}={entry_config.get(key)!r} expected {want!r}")
    subset = cfg["arms"][arm_name]["expected_config_subset"]
    if isinstance(subset, dict):
        problems.extend(
            f"{prefix} {p}"
            for p in config_subset_mismatches(entry_config, subset,
                                              "expected"))
        extra_keys = sorted(set(entry_config) - set(subset))
        if extra_keys:
            problems.append(f"{prefix} unexpected keys {extra_keys}")
    # All arms are Modern block; only opt-in TTT residual (control off).
    for flag in ("modern_block", "rope", "rmsnorm", "swiglu", "qk_norm",
                 "value_residual", "gated_attn"):
        if entry_config.get(flag) is not True:
            problems.append(f"{prefix}.{flag} must be true (modern block)")
    for flag in ("modern_deltanet", "speedrun_tricks", "smear_gate",
                 "unet_skips", "bigram_hash"):
        if entry_config.get(flag, False) is not False:
            problems.append(f"{prefix}.{flag} must be false")
    softcap = entry_config.get("logit_softcap", 0.0)
    if not finite_number(softcap) or abs(float(softcap)) > 1e-12:
        problems.append(f"{prefix}.logit_softcap must be 0")
    if entry_config.get("depth_mix") != "none":
        problems.append(f"{prefix}.depth_mix must be 'none'")
    if entry_config.get("layer_types") != list(FULL_LAYER_TYPES):
        problems.append(
            f"{prefix}.layer_types={entry_config.get('layer_types')!r} "
            f"expected {FULL_LAYER_TYPES!r}")
    ratio = entry_config.get("linear_attn_ratio", 0.0)
    if not finite_number(ratio) or abs(float(ratio)) > 1e-12:
        problems.append(f"{prefix}.linear_attn_ratio must be 0")
    if arm_name in ALL_ARMS:
        want_subset = ARM_SPECS[arm_name]["expected_config_subset"]
        want_ttt = want_subset.get("ttt")
        if entry_config.get("ttt") != want_ttt:
            problems.append(
                f"{prefix}.ttt={entry_config.get('ttt')!r} expected "
                f"{want_ttt!r}")
        if arm_name == CONTROL_ARM:
            if entry_config.get("ttt") != {"enabled": False}:
                problems.append(
                    f"{prefix} control ttt must be exactly {{'enabled': false}}")
        else:
            want_ttt_layers = TTT_2L_LAYERS if arm_name == TTT_2L_ARM \
                else TTT_4L_LAYERS
            expected_ttt = {
                "enabled": True,
                "layers": want_ttt_layers,
                "mode": "residual",
                "chunk": 32,
                "heads": 12,
                "eps": 1e-6,
                "learnable_init": True,
            }
            if entry_config.get("ttt") != expected_ttt:
                problems.append(
                    f"{prefix}.ttt={entry_config.get('ttt')!r} expected "
                    f"{expected_ttt!r}")


def _validate_eval_metrics(entry: dict, run_id: str,
                           problems: list[str]
                           ) -> tuple[float | None, str | None,
                                      float | None, float | None]:
    loss = None
    eval_key = None
    if "loss" not in entry:
        problems.append(f"{run_id}: eval.json missing literal 'loss' metric")
    else:
        loss_val = entry.get("loss")
        if not finite_number(loss_val):
            problems.append(f"{run_id}: invalid eval literal 'loss' {loss_val!r}")
        elif float(loss_val) <= 0:
            problems.append(f"{run_id}: eval loss must be > 0, got {loss_val!r}")
        else:
            loss = float(loss_val)
            eval_key = "loss"
    ppl = None
    if "ppl" not in entry:
        problems.append(f"{run_id}: eval.json missing ppl")
    else:
        ppl_val = entry.get("ppl")
        if not finite_number(ppl_val) or float(ppl_val) <= 0:
            problems.append(f"{run_id}: invalid eval ppl {ppl_val!r}")
        else:
            ppl = float(ppl_val)
    bpb = None
    if "bpb" not in entry:
        problems.append(f"{run_id}: eval.json missing bpb")
    else:
        bpb_val = entry.get("bpb")
        if not finite_number(bpb_val) or float(bpb_val) < 0:
            problems.append(f"{run_id}: invalid eval bpb {bpb_val!r}")
        else:
            bpb = float(bpb_val)
    return loss, eval_key, ppl, bpb


def validate_eval_report(cfg: dict, arm_name: str, seed: int,
                         eval_obj) -> tuple[dict | None, float | None,
                                            list[str]]:
    problems: list[str] = []
    run_id = run_id_for(arm_name, seed)
    arm = cfg.get("arms", {}).get(arm_name)
    if not isinstance(arm, dict):
        return None, None, [f"{run_id}: unknown arm {arm_name!r}"]
    expected_params = int(arm.get("expected_params"))
    tokens = expected_tokens(cfg)
    steps = int(cfg["recipe"]["steps"])
    ev = cfg["eval"]
    if not isinstance(eval_obj, (dict, list)):
        return None, None, [f"{run_id}: eval.json must be object or list"]
    if isinstance(eval_obj, list):
        if len(eval_obj) != 1:
            problems.append(
                f"{run_id}: eval.json list must contain exactly 1 entry, "
                f"got {len(eval_obj)}")
            return None, None, problems
        entry = eval_obj[0]
    else:
        entry = eval_obj
    if not isinstance(entry, dict):
        problems.append(f"{run_id}: eval entry must be a JSON object")
        return None, None, problems
    loss, _eval_key, _ppl, _bpb = _validate_eval_metrics(entry, run_id,
                                                         problems)
    for key in ("windows", "seq", "params", "step", "seen"):
        if key not in entry:
            problems.append(f"{run_id}: eval.json missing {key}")
    if entry.get("windows") != int(ev["windows"]):
        problems.append(
            f"{run_id}: eval windows={entry.get('windows')!r} expected "
            f"{ev['windows']}")
    if entry.get("seq") != int(ev["seq"]):
        problems.append(
            f"{run_id}: eval seq={entry.get('seq')!r} expected {ev['seq']}")
    if not is_strict_int(entry.get("step"), steps):
        problems.append(
            f"{run_id}: eval step={entry.get('step')!r} expected {steps}")
    if not is_strict_int(entry.get("seen"), tokens):
        problems.append(
            f"{run_id}: eval seen={entry.get('seen')!r} expected {tokens}")
    if not is_strict_int(entry.get("params"), expected_params):
        problems.append(
            f"{run_id}: eval params={entry.get('params')!r} expected "
            f"{expected_params}")
    _validate_eval_config(entry.get("config"), arm_name, cfg, problems)
    return entry, loss, problems


def count_unique_state_params(state) -> int:
    """Count unique state-dict parameters, tied-head aware."""
    if not isinstance(state, dict):
        return -1
    seen: set = set()
    total = 0
    for value in state.values():
        if not hasattr(value, "numel"):
            continue
        try:
            key = (value.untyped_storage().data_ptr(),
                   int(value.storage_offset()), tuple(value.shape))
        except Exception:  # noqa: BLE001
            key = id(value)
        if key in seen:
            continue
        seen.add(key)
        total += int(value.numel())
    return total


def _checkpoint_float_matches(value, expected: float,
                              tol: float = 1e-12) -> bool:
    return (finite_number(value)
            and abs(float(value) - float(expected)) <= tol)


def optimizer_config_problems(optimizer_config,
                              label: str = "checkpoint.optimizer_config"
                              ) -> list[str]:
    problems: list[str] = []
    if not isinstance(optimizer_config, dict):
        return [f"{label} missing or not an object"]
    expected = EXPECTED_CHECKPOINT_OPTIMIZER_CONFIG
    missing = sorted(set(expected) - set(optimizer_config))
    extra = sorted(set(optimizer_config) - set(expected))
    if missing:
        problems.append(f"{label} missing keys {missing}")
    if extra:
        problems.append(f"{label} unexpected keys {extra}")
    for key, want in expected.items():
        if key not in optimizer_config:
            continue
        got = optimizer_config.get(key)
        if isinstance(want, bool):
            if got is not want:
                problems.append(f"{label}.{key}={got!r} expected {want!r}")
        elif isinstance(want, int):
            if not is_strict_int(got, want):
                problems.append(f"{label}.{key}={got!r} expected {want!r}")
        elif isinstance(want, float):
            if not _checkpoint_float_matches(got, want):
                problems.append(f"{label}.{key}={got!r} expected {want!r}")
        elif isinstance(want, list):
            if not isinstance(got, list) or len(got) != len(want):
                problems.append(f"{label}.{key}={got!r} expected {want!r}")
            else:
                for idx, (gval, wval) in enumerate(zip(got, want)):
                    if not _checkpoint_float_matches(gval, wval):
                        problems.append(
                            f"{label}.{key}[{idx}]={gval!r} expected "
                            f"{wval!r}")
        elif got != want:
            problems.append(f"{label}.{key}={got!r} expected {want!r}")
    return problems


def optimizer_metadata_problems(cfg: dict, obj, label: str = "checkpoint"
                                ) -> list[str]:
    if not isinstance(obj, dict):
        return [f"{label} optimizer metadata missing or not an object"]
    recipe = cfg.get("recipe") if isinstance(cfg, dict) else None
    if not isinstance(recipe, dict):
        return [f"{label}: config recipe missing"]
    problems: list[str] = []
    if obj.get("optimizer_name") != "muon":
        problems.append(
            f"{label}.optimizer_name={obj.get('optimizer_name')!r} "
            "expected 'muon'")
    problems.extend(optimizer_config_problems(
        obj.get("optimizer_config"), f"{label}.optimizer_config"))
    base_lr = obj.get("base_lr")
    want_lr = float(recipe.get("lr"))
    if not _checkpoint_float_matches(base_lr, want_lr):
        problems.append(
            f"{label}.base_lr={base_lr!r} expected {want_lr!r}")
    warmup = obj.get("warmup")
    want_warmup = int(recipe.get("warmup"))
    if not is_strict_int(warmup, want_warmup):
        problems.append(
            f"{label}.warmup={warmup!r} expected {want_warmup}")
    total_steps = obj.get("total_steps")
    want_steps = int(recipe.get("steps"))
    if not is_strict_int(total_steps, want_steps):
        problems.append(
            f"{label}.total_steps={total_steps!r} expected {want_steps}")
    return problems


def checkpoint_config_problems(cfg: dict, arm_name: str, config,
                               label: str = "checkpoint.config"
                               ) -> list[str]:
    arm = (cfg.get("arms") if isinstance(cfg, dict) else {}) or {}
    arm_cfg = arm.get(arm_name)
    if not isinstance(arm_cfg, dict):
        return [f"{label}: unknown arm {arm_name!r}"]
    expected = arm_cfg.get("expected_config_subset")
    if not isinstance(config, dict):
        return [f"{label} missing or not an object"]
    if not isinstance(expected, dict):
        return [f"{label}: expected_config_subset missing"]
    problems = [
        f"{label} {p}"
        for p in config_subset_mismatches(config, expected, "expected")
    ]
    extra = sorted(set(config) - set(expected))
    if extra:
        problems.append(f"{label} unexpected keys {extra}")
    model = arm_cfg.get("model") or {}
    if isinstance(model, dict) and "ff" in model \
            and config.get("ff") != model.get("ff"):
        problems.append(
            f"{label}.ff={config.get('ff')!r} expected {model.get('ff')!r}")
    return problems


def _checkpoint_identity_problems(cfg: dict, arm_name: str, obj: dict,
                                  label: str,
                                  allow_nonfinal_step: bool = False
                                  ) -> list[str]:
    problems: list[str] = []
    arm = (cfg.get("arms") if isinstance(cfg, dict) else {}) or {}
    arm_cfg = arm.get(arm_name)
    if not isinstance(arm_cfg, dict):
        return [f"{label}: unknown arm {arm_name!r}"]
    recipe = cfg.get("recipe") if isinstance(cfg, dict) else None
    if not isinstance(recipe, dict):
        return [f"{label}: config recipe missing"]
    steps = int(recipe["steps"])
    tokens = expected_tokens(cfg)
    expected_params = int(arm_cfg["expected_params"])
    step = obj.get("step")
    if allow_nonfinal_step:
        if not is_strict_int(step) or step < 0 or step >= steps:
            problems.append(
                f"{label}.step={step!r} expected int in [0, {steps})")
    elif not is_strict_int(step, steps):
        problems.append(f"{label}.step={step!r} expected {steps}")
    seen = obj.get("seen")
    if allow_nonfinal_step:
        if not is_strict_int(seen) or seen < 0 or seen > tokens:
            problems.append(
                f"{label}.seen={seen!r} expected int in [0, {tokens}]")
    elif not is_strict_int(seen, tokens):
        problems.append(f"{label}.seen={seen!r} expected {tokens}")
    params = obj.get("params")
    if not is_strict_int(params, expected_params):
        problems.append(
            f"{label}.params={params!r} expected {expected_params}")
    problems.extend(optimizer_metadata_problems(cfg, obj, label))
    return problems


def checkpoint_info_problems(cfg: dict, arm_name: str, info,
                             label: str = "checkpoint") -> list[str]:
    """Validate raw checkpoint metadata (e.g. torch.load / _checkpoint_info)."""
    if not isinstance(info, dict):
        return [f"{label} info missing or not an object"]
    problems = _checkpoint_identity_problems(cfg, arm_name, info, label)
    problems.extend(checkpoint_config_problems(
        cfg, arm_name, info.get("config"), f"{label}.config"))
    return problems


def checkpoint_resume_problems(cfg: dict, arm_name: str, info,
                               label: str = "checkpoint") -> list[str]:
    """Validate an intermediate checkpoint before using ``--resume``."""
    if not isinstance(info, dict):
        return [f"{label} info missing or not an object"]
    problems = _checkpoint_identity_problems(
        cfg, arm_name, info, label, allow_nonfinal_step=True)
    problems.extend(checkpoint_config_problems(
        cfg, arm_name, info.get("config"), f"{label}.config"))
    return problems


def checkpoint_record_problems(cfg: dict, arm_name: str, record,
                               label: str = "checkpoint") -> list[str]:
    """Fail-closed validation of the checkpoint block recorded in run.json."""
    if not isinstance(record, dict):
        return [f"{label} metadata missing or not an object"]
    problems: list[str] = []
    required = set(CHECKPOINT_RECORD_KEYS)
    missing = sorted(required - set(record))
    extra = sorted(set(record) - required)
    if missing:
        problems.append(f"{label} missing keys {missing}")
    if extra:
        problems.append(f"{label} unexpected keys {extra}")
    problems.extend(_checkpoint_identity_problems(
        cfg, arm_name, record, label))
    if record.get("config_matches_expected") is not True:
        problems.append(f"{label}.config_matches_expected is not true")
    return problems


def validate_run_artifacts(cfg: dict, arm_name: str, seed: int,
                           run_dir: str | Path) -> dict:
    """Fail-closed validation of one run's run.json + eval.json."""
    run_dir = Path(run_dir)
    run_id = run_id_for(arm_name, seed)
    problems: list[str] = []
    phase_key = cfg.get("phase_key")
    if phase_key not in PHASE_KEYS:
        return {
            "run_id": run_id, "phase": cfg.get("phase"),
            "phase_key": phase_key, "arm": arm_name, "seed": seed,
            "valid": False, "status": "NO-DATA",
            "problems": [f"{run_id}: unknown config phase_key {phase_key!r}"],
            "eval_loss": None, "ppl": None, "bpb": None, "params": None,
            "params_expected": None, "params_match": None,
            "capacity_matched": False, "train_wall_seconds": None,
            "tok_s": None, "peak_memory_mib": None,
            "peak_gpu_memory_mib": None, "peak_rss_mb": None,
            "corpus_sha256": None, "eval_metric_key": None,
            "eval_entry": None, "run": None,
        }
    arm = cfg.get("arms", {}).get(arm_name)
    if not isinstance(arm, dict):
        return {
            "run_id": run_id, "phase": cfg.get("phase"),
            "phase_key": phase_key, "arm": arm_name, "seed": seed,
            "valid": False, "status": "NO-DATA",
            "problems": [f"{run_id}: unknown arm {arm_name!r}"],
            "eval_loss": None, "ppl": None, "bpb": None, "params": None,
            "params_expected": None, "params_match": None,
            "capacity_matched": False, "train_wall_seconds": None,
            "tok_s": None, "peak_memory_mib": None,
            "peak_gpu_memory_mib": None, "peak_rss_mb": None,
            "corpus_sha256": None, "eval_metric_key": None,
            "eval_entry": None, "run": None,
        }
    expected_params = int(arm.get("expected_params"))
    baseline_params = int(cfg["capacity_match"]["baseline_params"])
    tolerance_pct = float(cfg["capacity_match"]["tolerance_pct"])
    tokens = expected_tokens(cfg)
    steps = int(cfg["recipe"]["steps"])
    ev = cfg["eval"]

    run, err = load_json_strict(run_dir / "run.json",
                                f"{run_id}/run.json")
    if err:
        problems.append(f"{run_id}: {err}")
        run = None
    eval_obj, err = load_json_strict(run_dir / "eval.json",
                                     f"{run_id}/eval.json")
    if err:
        problems.append(f"{run_id}: {err}")
        eval_obj = None
    if run is not None and not isinstance(run, dict):
        problems.append(f"{run_id}: run.json must be a JSON object")
        run = None
    if eval_obj is not None and not isinstance(eval_obj, (dict, list)):
        problems.append(f"{run_id}: eval.json must be object or list")
        eval_obj = None
    if isinstance(eval_obj, list):
        if len(eval_obj) != 1:
            problems.append(
                f"{run_id}: eval.json list must contain exactly 1 entry, "
                f"got {len(eval_obj)}")
        eval_entry = eval_obj[0] if len(eval_obj) == 1 else None
    elif isinstance(eval_obj, dict):
        eval_entry = eval_obj
    else:
        eval_entry = None
    if eval_entry is not None and not isinstance(eval_entry, dict):
        problems.append(f"{run_id}: eval entry must be a JSON object")
        eval_entry = None

    loss = None
    eval_key = None
    ppl = None
    bpb = None
    params = None
    wall = None
    tok_s = None
    peak_mem = None
    peak_gpu = None
    peak_rss = None
    corpus_sha = None
    run_params = None

    if isinstance(eval_entry, dict):
        loss, eval_key, ppl, bpb = _validate_eval_metrics(
            eval_entry, run_id, problems)
        for key in ("windows", "seq", "params", "step", "seen"):
            if key not in eval_entry:
                problems.append(f"{run_id}: eval.json missing {key}")
        if eval_entry.get("windows") != int(ev["windows"]):
            problems.append(
                f"{run_id}: eval windows={eval_entry.get('windows')!r} "
                f"expected {ev['windows']}")
        if eval_entry.get("seq") != int(ev["seq"]):
            problems.append(
                f"{run_id}: eval seq={eval_entry.get('seq')!r} "
                f"expected {ev['seq']}")
        if not is_strict_int(eval_entry.get("step"), steps):
            problems.append(
                f"{run_id}: eval step={eval_entry.get('step')!r} "
                f"expected {steps}")
        if not is_strict_int(eval_entry.get("seen"), tokens):
            problems.append(
                f"{run_id}: eval seen={eval_entry.get('seen')!r} "
                f"expected {tokens}")
        if not is_strict_int(eval_entry.get("params"), expected_params):
            problems.append(
                f"{run_id}: eval params={eval_entry.get('params')!r} "
                f"expected {expected_params}")
        else:
            params = int(eval_entry["params"])
        _validate_eval_config(eval_entry.get("config"), arm_name, cfg,
                              problems)

    if isinstance(run, dict):
        missing = [k for k in REQUIRED_RUN_FIELDS if k not in run]
        if missing:
            problems.append(f"{run_id}: run.json missing fields {missing}")
        if run.get("schema_version") != 1:
            problems.append(
                f"{run_id}: run schema_version="
                f"{run.get('schema_version')!r} expected 1")
        if run.get("harness") != EXPECTED_HARNESS:
            problems.append(
                f"{run_id}: run harness={run.get('harness')!r} expected "
                f"{EXPECTED_HARNESS!r}")
        if run.get("phase") != EXPECTED_PHASE[phase_key]:
            problems.append(
                f"{run_id}: run phase={run.get('phase')!r} expected "
                f"{EXPECTED_PHASE[phase_key]!r}")
        if run.get("phase_key") != phase_key:
            problems.append(
                f"{run_id}: run phase_key={run.get('phase_key')!r} expected "
                f"{phase_key!r}")
        if run.get("candidate") != EXPECTED_CANDIDATE[phase_key]:
            problems.append(
                f"{run_id}: run candidate={run.get('candidate')!r} expected "
                f"{EXPECTED_CANDIDATE[phase_key]!r}")
        if run.get("round") != cfg.get("round"):
            problems.append(
                f"{run_id}: run round={run.get('round')!r} expected "
                f"{cfg.get('round')!r}")
        if run.get("name") != cfg.get("name"):
            problems.append(
                f"{run_id}: run name={run.get('name')!r} expected "
                f"{cfg.get('name')!r}")
        if run.get("run_id") != run_id:
            problems.append(
                f"{run_id}: run_id={run.get('run_id')!r} expected {run_id!r}")
        if run.get("arm") != arm_name:
            problems.append(
                f"{run_id}: run arm={run.get('arm')!r} expected {arm_name!r}")
        if not is_strict_int(run.get("seed"), int(seed)):
            problems.append(
                f"{run_id}: run seed={run.get('seed')!r} expected {seed}")
        order = expected_run_order_from_cfg(cfg)
        expected_index = order.index((arm_name, int(seed))) + 1
        if not is_strict_int(run.get("run_index"), expected_index):
            problems.append(
                f"{run_id}: run_index={run.get('run_index')!r} expected "
                f"{expected_index}")
        if not is_strict_int(run.get("tokens"), tokens):
            problems.append(
                f"{run_id}: run tokens={run.get('tokens')!r} expected {tokens}")
        if not is_strict_int(run.get("steps"), steps):
            problems.append(
                f"{run_id}: run steps={run.get('steps')!r} expected {steps}")
        wall_val = run.get("train_wall_seconds")
        if not finite_number(wall_val) or float(wall_val) <= 0:
            problems.append(
                f"{run_id}: invalid train_wall_seconds {wall_val!r}")
        else:
            wall = float(wall_val)
            tok_s = tokens / wall
        run_tok_s = run.get("tok_s")
        if not finite_number(run_tok_s) or float(run_tok_s) <= 0:
            problems.append(f"{run_id}: invalid tok_s {run_tok_s!r}")
        elif tok_s is not None and abs(float(run_tok_s) - tok_s) > max(
                1.0, 1e-4 * tok_s):
            problems.append(
                f"{run_id}: tok_s={run_tok_s!r} inconsistent with "
                f"tokens/train_wall_seconds={tok_s!r}")
        pm = run.get("peak_memory_mib")
        if not finite_number(pm) or float(pm) <= 0:
            problems.append(
                f"{run_id}: invalid peak_memory_mib {pm!r}")
        else:
            peak_mem = float(pm)
        pg = run.get("peak_gpu_memory_mib")
        if not finite_number(pg) or float(pg) < 0:
            problems.append(
                f"{run_id}: missing or invalid peak_gpu_memory_mib {pg!r}")
        else:
            peak_gpu = float(pg)
        pr = run.get("peak_rss_mb")
        if not finite_number(pr) or float(pr) < 0:
            problems.append(
                f"{run_id}: missing or invalid peak_rss_mb {pr!r}")
        else:
            peak_rss = float(pr)
        _validate_train_cmd(run.get("cmd"), cfg, arm_name, seed, problems)
        _validate_eval_cmd(run.get("eval_cmd"), cfg, arm_name, seed, problems)
        if run.get("model") != arm.get("model"):
            problems.append(
                f"{run_id}: run model={run.get('model')!r} expected "
                f"{arm.get('model')!r}")
        if run.get("cli_args") != arm.get("cli_args"):
            problems.append(
                f"{run_id}: run cli_args={run.get('cli_args')!r} expected "
                f"{arm.get('cli_args')!r}")
        if run.get("family") != arm.get("family"):
            problems.append(
                f"{run_id}: run family={run.get('family')!r} expected "
                f"{arm.get('family')!r}")
        if not is_strict_int(run.get("baseline_params"), baseline_params):
            problems.append(
                f"{run_id}: run baseline_params={run.get('baseline_params')!r} "
                f"expected {baseline_params}")
        run_expected_subset = arm.get("expected_config_subset")
        if run.get("expected_config_subset") != run_expected_subset:
            problems.append(
                f"{run_id}: run expected_config_subset mismatch")
        if run.get("config_matches_expected") is not True:
            problems.append(
                f"{run_id}: run config_matches_expected is not true")
        arch_cfg = run.get("architecture_config")
        if not isinstance(arch_cfg, dict):
            problems.append(f"{run_id}: run architecture_config missing")
        elif isinstance(run_expected_subset, dict):
            problems.extend(
                f"{run_id}: run.architecture_config {p}"
                for p in config_subset_mismatches(
                    arch_cfg, run_expected_subset, "expected"))
            extra_arch_keys = sorted(
                set(arch_cfg) - set(run_expected_subset))
            if extra_arch_keys:
                problems.append(
                    f"{run_id}: run.architecture_config unexpected keys "
                    f"{extra_arch_keys}")
        source = run.get("source")
        if not isinstance(source, dict):
            problems.append(f"{run_id}: run source must be object")
        else:
            want_source = arm.get("source", {})
            if set(source) != set(want_source):
                problems.append(
                    f"{run_id}: run source keys={sorted(source)!r} expected "
                    f"{sorted(want_source)!r}")
            for key in ("branch", "worktree_name", "worktree", "commit",
                        "doc"):
                if source.get(key) != want_source.get(key):
                    problems.append(
                        f"{run_id}: run source.{key}={source.get(key)!r} "
                        f"expected {want_source.get(key)!r}")
        if run.get("source_commit") != arm.get("source", {}).get("commit"):
            problems.append(
                f"{run_id}: run source_commit={run.get('source_commit')!r} "
                f"expected {arm.get('source', {}).get('commit')!r}")
        if not (isinstance(run.get("config_sha256"), str)
                and len(run["config_sha256"]) == 64
                and all(c in "0123456789abcdef"
                        for c in run["config_sha256"].lower())):
            problems.append(
                f"{run_id}: run config_sha256 invalid "
                f"{run.get('config_sha256')!r}")
        if run.get("config_sha256_lf") != EXPECTED_CONFIG_LF_SHA256[phase_key]:
            problems.append(
                f"{run_id}: run config_sha256_lf="
                f"{run.get('config_sha256_lf')!r} expected "
                f"{EXPECTED_CONFIG_LF_SHA256[phase_key]!r}")
        if run.get("config_canonical_sha256") != (
                EXPECTED_CONFIG_CANONICAL_SHA256[phase_key]):
            problems.append(
                f"{run_id}: run config_canonical_sha256="
                f"{run.get('config_canonical_sha256')!r} expected "
                f"{EXPECTED_CONFIG_CANONICAL_SHA256[phase_key]!r}")
        if run.get("source_manifest_sha256") != (
                EXPECTED_SOURCE_MANIFEST_SHA256):
            problems.append(
                f"{run_id}: run source_manifest_sha256="
                f"{run.get('source_manifest_sha256')!r} expected "
                f"{EXPECTED_SOURCE_MANIFEST_SHA256!r}")
        ckpt = run.get("checkpoint")
        if not isinstance(ckpt, dict):
            problems.append(f"{run_id}: run checkpoint metadata missing")
        else:
            problems.extend(
                f"{run_id}: {p}"
                for p in checkpoint_record_problems(cfg, arm_name, ckpt))
        run_params = run.get("params")
        if not is_strict_int(run_params, expected_params):
            problems.append(
                f"{run_id}: run params={run_params!r} expected "
                f"{expected_params}")
        if not is_strict_int(run.get("params_expected"), expected_params):
            problems.append(
                f"{run_id}: run params_expected={run.get('params_expected')!r} "
                f"expected {expected_params}")
        got_run_pct = run.get("param_delta_vs_baseline_pct")
        want_run_pct = arm.get("param_delta_vs_baseline_pct")
        if not finite_number(got_run_pct) or not finite_number(want_run_pct) \
                or abs(float(got_run_pct) - float(want_run_pct)) > 1e-9:
            problems.append(
                f"{run_id}: run param_delta_vs_baseline_pct={got_run_pct!r} "
                f"expected {want_run_pct!r}")
        run_loss = run.get("eval_loss")
        if not finite_number(run_loss):
            problems.append(f"{run_id}: run eval_loss invalid {run_loss!r}")
        elif loss is not None and abs(float(run_loss) - loss) > 1e-9:
            problems.append(
                f"{run_id}: run eval_loss={run_loss!r} != "
                f"eval.json loss={loss!r}")
        corpus = run.get("corpus")
        if not isinstance(corpus, dict):
            problems.append(f"{run_id}: run corpus must be object")
        else:
            if corpus.get("bytes") != int(cfg["corpus"]["shard_bytes"]):
                problems.append(
                    f"{run_id}: corpus bytes={corpus.get('bytes')!r} "
                    f"expected {cfg['corpus']['shard_bytes']}")
            if corpus.get("tokens") != int(cfg["corpus"]["shard_tokens"]):
                problems.append(
                    f"{run_id}: corpus tokens={corpus.get('tokens')!r} "
                    f"expected {cfg['corpus']['shard_tokens']}")
            sha = corpus.get("sha256")
            if not isinstance(sha, str) or not sha:
                problems.append(f"{run_id}: corpus sha256 missing")
            else:
                corpus_sha = sha.lower()
                want_sha = str(cfg["corpus"].get("shard_sha256") or "").lower()
                if want_sha and corpus_sha != want_sha:
                    problems.append(
                        f"{run_id}: corpus sha256={sha!r} "
                        f"expected {want_sha!r}")
            if not isinstance(corpus.get("path"), str) or not corpus["path"]:
                problems.append(f"{run_id}: corpus path missing")

    actual_params = params if params is not None else run_params
    capacity_matched = False
    if isinstance(actual_params, int) and not isinstance(actual_params, bool) \
            and baseline_params > 0:
        pct = (actual_params - baseline_params) / baseline_params * 100.0
        capacity_matched = abs(pct) <= tolerance_pct + 1e-12
        if not capacity_matched:
            problems.append(
                f"{run_id}: params={actual_params} outside capacity tolerance "
                f"{tolerance_pct}% of baseline {baseline_params}")

    valid = not problems
    return {
        "run_id": run_id, "phase": cfg.get("phase"),
        "phase_key": phase_key, "round": cfg.get("round"),
        "arm": arm_name, "seed": int(seed),
        "valid": valid, "status": "VALID" if valid else "NO-DATA",
        "problems": problems, "eval_loss": loss, "ppl": ppl, "bpb": bpb,
        "params": actual_params, "params_expected": expected_params,
        "params_match": (params == expected_params
                         if params is not None else None),
        "capacity_matched": capacity_matched,
        "train_wall_seconds": wall, "tok_s": tok_s,
        "peak_memory_mib": peak_mem, "peak_gpu_memory_mib": peak_gpu,
        "peak_rss_mb": peak_rss,
        "corpus_sha256": corpus_sha, "eval_metric_key": eval_key,
        "eval_entry": eval_entry, "run": run,
    }
