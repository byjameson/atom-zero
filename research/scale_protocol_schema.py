"""Frozen schema, pins, parameter/step math and gate rules for the
CPU-prepared S0 ``scale-protocol-126m`` package.

Everything in this module is fail-closed: frozen config hashes, source pins,
eval manifest/slice hashes, model parameter counts, token/step arithmetic and
gate boundary semantics are validated against constants.  Any drift raises a
problem and callers must treat non-empty problems as NO-DATA / abort.
"""
from __future__ import annotations

import hashlib
import json
import re
from pathlib import Path

EXPECTED_HARNESS = "scale_protocol"
EXPECTED_ROUND = "scale_protocol_126m_v1"
EXPECTED_BASE_COMMIT = "aebfc3f3d56d7ac0f2d0ee670ea3e29d7873409b"
WORKSPACE = "/workspace/scale126m"

PHASE_KEYS = (
    "s1_lr002", "s1_lr001",
    "s2_63m", "s2_126m", "s2_126m_lr001",
    "s3_63m", "s3_126m", "s3_126m_lr001",
    "s4_126m", "s4_126m_lr001",
)
EXPECTED_CONFIG_FILE = {
    "s1_lr002": "scale_protocol_s1_lr002_config.json",
    "s1_lr001": "scale_protocol_s1_lr001_config.json",
    "s2_63m": "scale_protocol_s2_63m_config.json",
    "s2_126m": "scale_protocol_s2_126m_config.json",
    "s2_126m_lr001": "scale_protocol_s2_126m_lr001_config.json",
    "s3_63m": "scale_protocol_s3_63m_config.json",
    "s3_126m": "scale_protocol_s3_126m_config.json",
    "s3_126m_lr001": "scale_protocol_s3_126m_lr001_config.json",
    "s4_126m": "scale_protocol_s4_126m_config.json",
    "s4_126m_lr001": "scale_protocol_s4_126m_lr001_config.json",
}
UMBRELLA_CONFIG_FILE = "scale_protocol_config.json"
EVAL_MANIFEST_FILE = "scale_protocol_eval_manifest.json"
SLICES_MANIFEST_FILE = "jepa_newdirection_slices_manifest.json"
SEED_SCAN_RECEIPT_FILE = "scale_protocol_seed_scan.json"
SOURCE_MANIFEST_FILE = "source_manifest.json"

EXPECTED_CONFIG_RAW_SHA256 = {
    "s1_lr002": "a4607fa347701a91f477173ad23f6bae69dd9536efe6554e12fcb5f313321f42",
    "s1_lr001": "2d29c9b6bd5cf17da537fddd550b4b87df9a34fa7b30596c5c504d82ff678c2f",
    "s2_63m": "4e61f1be362a122df5be1ec955174762e790fb55a11dcb77d386c7f7fb5d893b",
    "s2_126m": "708d49d387196512c43d5e40f1fff39a0834c3b24aa05c39011be5cbf6454856",
    "s2_126m_lr001": "94ce6a2594bcfab149bf59ea7645a4d34e50f7a383b290230065be1f575a19ed",
    "s3_63m": "51775e4b6e74749930abec60fe549f27fa6965942be428dba23c6dd7b869400c",
    "s3_126m": "e717ee7597f95ae2d92da95d51fb4930d9924a6b7c005b57e5dd6d04bf7c563f",
    "s3_126m_lr001": "33ae1f06bdd5785dd53426f9965ccf04b90e1dc8940fcbae8196a17601aaf084",
    "s4_126m": "bf7705d15cc237b302a283fba6abecfa476dae6a0b3e27c4160957c2e1917817",
    "s4_126m_lr001": "0cb048df9e9ef6c085b50204fde585ff7c0caa610284ff7d8d8dc8b008be8ebc",
}
EXPECTED_CONFIG_LF_SHA256 = dict(EXPECTED_CONFIG_RAW_SHA256)
EXPECTED_CONFIG_CANONICAL_SHA256 = {
    "s1_lr002": "31f5080d1d33ff1d6fef79d5281ac44cc42041c3299d6402eee91dd850b4e193",
    "s1_lr001": "65a6c01e4a04df06bed67252e330ccb900d3678a07f98712ae4dc277e4bad0f8",
    "s2_63m": "085283591195567b5d5557d64e773dee6a4c1be5dca1d83c165cdf3aafdd4df6",
    "s2_126m": "517c3beed22f5c32a020d5fd262844881ddf5cd841dcf3623b6099c62c3310f9",
    "s2_126m_lr001": "b3d713d77598b4d2368a927d0e5ec55a286612164db6a7cc0ca5a2f4a6b421b9",
    "s3_63m": "70c22c6c0d4afe07113cbdd62f7b5dc52c78c095b9e64a35017d8626cc3f096c",
    "s3_126m": "26f8d534986c7e916b048a5288076d2285b37e2f0ff1fc875d9f73a641aac06d",
    "s3_126m_lr001": "03367c50649cc745abcb2dbfdf6db34f161face93e39fb3b544fcd8a288717f5",
    "s4_126m": "8f9c5dcffe131c5c61503e5ac1fa752a3411537ffff88689700b99d2a17ef531",
    "s4_126m_lr001": "daa42981b110e7c25690eb7ce9e7e6e94c5fbb3257a6d2ddf0ee6e2e72876488",
}
EXPECTED_UMBRELLA_RAW_SHA256 = (
    "d6be3fc2201b4eca0e600189cf9798e5ab77ed94296c1a30de9e7592606dc061")
EXPECTED_UMBRELLA_LF_SHA256 = EXPECTED_UMBRELLA_RAW_SHA256
EXPECTED_UMBRELLA_CANONICAL_SHA256 = (
    "263f0d90bde269c1d6fa0a799d1353f98beb761b340dad977b6d85b3d95e266e")

EXPECTED_EVAL_MANIFEST_SHA256 = (
    "70f6cc99860d11aeeb28ac08a46979f8c196a466dad77f8b7dc5025c56d860b6")
EXPECTED_EVAL_MANIFEST_CANONICAL_SHA256 = (
    "19530d2e55f7227bad837a720e27e265d55a69cbbbbe3f46c9830c841396162b")
EXPECTED_SLICES_MANIFEST_SHA256 = (
    "54e9f4b06161969b32c038591fc7e0ae6e43d743258e8624a7c52143ec60b963")
EXPECTED_EVAL_MANIFEST_RAW_SHA256 = EXPECTED_EVAL_MANIFEST_SHA256

EXPECTED_TOKENIZER_SHA256 = (
    "158f9fc22d37f895f98042cd721dd7bd83a35fbe9f17f426da28569be1ff2339")
EXPECTED_TOKENIZER_BYTES = 551291
EXPECTED_TOKENIZER_VOCAB = 8192

CORPUS_URL = (
    "https://huggingface.co/datasets/byjameson/atom-zero-corpus-v6/resolve/main/tokens.bin")
CORPUS_DATASET = "byjameson/atom-zero-corpus-v6"
EXPECTED_CORPUS_BYTES = 12_000_007_500
EXPECTED_CORPUS_TOKENS = 6_000_003_750
EXPECTED_CORPUS_SHA256 = (
    "76503c41d1481f5419a36ad4f1fbc4d6c9bd8f01f2a592bd61750b2a55bb7b0e")
EXPECTED_VOCAB = 8192
EXPECTED_END_TOKEN_ID = 2
EXPECTED_DTYPE = "uint16-le"
EXPECTED_CORPUS_RELPATH = "data/corpus_v6_tokens.bin"

# Frozen slice manifest (copied verbatim from JEPA Round19 fix worktree)
SLICE_ORDER = (
    "dev_fineweb", "fresh_code", "fresh_fineweb_far", "fresh_math",
    "fresh_smoltalk", "fresh_ultrachat", "fresh_wikitext",
)
FRESH_SLICES = (
    "fresh_code", "fresh_fineweb_far", "fresh_math", "fresh_smoltalk",
    "fresh_ultrachat", "fresh_wikitext",
)
E0_SLICE = "e0_shard_last64"
ALL_EVAL_SLICES = SLICE_ORDER + (E0_SLICE,)
EXPECTED_SLICE_SHA256 = {
    "dev_fineweb": "5a39fcd5042f94a67c6eae7ec7041793454ae9d1c7353be63dbb8a85cf75ca18",
    "fresh_code": "8803a2fe52c6f3e392660bc61d442c0de0efd614a677ca60090a3c0719aedfdd",
    "fresh_fineweb_far": "5a656ff5a99dd6eb03ba84ad8c5e195d0fcb1d2f37de505325e251901c9b69e5",
    "fresh_math": "43d59a3d2fe0bc40830f6579cacb4a0832a04a142bc68c262b67d63f074af18d",
    "fresh_smoltalk": "49690613a6b98fcbfb7c73210026081d7b25ed2f4f98bffbc0dbbee75c60e398",
    "fresh_ultrachat": "b397e50dfcbef1ceab5b7947a68c16d2196cbc1de82d820f1f3702ddf5502e1a",
    "fresh_wikitext": "56267ae42574d63f89d2e6e2d72c48f511c3d3b17ff85924e1928ee4d4099941",
    E0_SLICE: "a255986459bcd273d390eff78bfec4a846423127ef751f1bcf66c1f0d590c11b",
}
# token_start, token_end_exclusive, byte_start, byte_end_inclusive
EXPECTED_SLICE_RANGES = {
    "dev_fineweb": (1_000_000_000, 1_000_032_832, 2_000_000_000, 2_000_065_663),
    "fresh_code": (4_445_402_910, 4_445_435_742, 8_890_805_820, 8_890_871_483),
    "fresh_fineweb_far": (2_000_000_000, 2_000_032_832, 4_000_000_000, 4_000_065_663),
    "fresh_math": (5_185_404_244, 5_185_437_076, 10_370_808_488, 10_370_874_151),
    "fresh_smoltalk": (5_484_863_513, 5_484_896_345, 10_969_727_026, 10_969_792_689),
    "fresh_ultrachat": (5_854_864_123, 5_854_896_955, 11_709_728_246, 11_709_793_909),
    "fresh_wikitext": (3_857_655_081, 3_857_687_913, 7_715_310_162, 7_715_375_825),
    E0_SLICE: (499_966_722, 499_999_554, 999_933_444, 999_999_107),
}
EXPECTED_SLICE_DOMAINS = {
    "dev_fineweb": "fineweb_edu", "fresh_code": "code",
    "fresh_fineweb_far": "fineweb_edu", "fresh_math": "math",
    "fresh_smoltalk": "smoltalk", "fresh_ultrachat": "ultrachat",
    "fresh_wikitext": "wikitext", E0_SLICE: "fineweb_edu",
}
SLICE_BYTES = 65_664
SLICE_TOKENS = 32_832
SLICE_WINDOWS = 64
SLICE_SEQ = 512
SLICE_FILES = {name: f"research/scale_protocol_eval_slices/{name}.bin"
               for name in ALL_EVAL_SLICES}

EXPECTED_SLICE_MANIFEST_SLICES = {
    name: {
        "domain": EXPECTED_SLICE_DOMAINS[name],
        "token_start": EXPECTED_SLICE_RANGES[name][0],
        "token_end_exclusive": EXPECTED_SLICE_RANGES[name][1],
        "byte_start": EXPECTED_SLICE_RANGES[name][2],
        "byte_end_inclusive": EXPECTED_SLICE_RANGES[name][3],
        "bytes": SLICE_BYTES,
        "sha256": EXPECTED_SLICE_SHA256[name],
        "file": SLICE_FILES[name],
    }
    for name in ALL_EVAL_SLICES
}

# Frozen source closure at base commit aebfc3f3.
EXPECTED_SOURCE_MANIFEST = {
    "commit": EXPECTED_BASE_COMMIT,
    "files": {
        "src/atomzero/__init__.py": {
            "blob_sha1": "2d83268ca3cbba4c1bdf25e6acc8340f708fd6ba",
            "sha256_lf": "592ee5c0fc91b2c2836aa090d8007737f04ad9b52616a5efd9811efce82ccf45",
        },
        "src/atomzero/transformer.py": {
            "blob_sha1": "defb8ac915e4fdfd499a0cb9d46770d7f18dc60f",
            "sha256_lf": "fff77c7fccb057d898127cb57bc2ff5fb092c906d014cefbf972505ed92961af",
        },
        "src/atomzero/gated_deltanet.py": {
            "blob_sha1": "eed6180fc58d38fc6accf867f5e6ea2e53f8a232",
            "sha256_lf": "d3a5177346573057d29bb908aff31f8549b93bda1a0f7307b4aee71913127e8c",
        },
        "src/atomzero/ttt_memory.py": {
            "blob_sha1": "46a795824a6af36cd2a5f8c16c93a3680bdeec46",
            "sha256_lf": "8416215c902bed581f176fe74f2a910de9515bb4c66f618f10fdface5bc41771",
        },
        "src/atomzero/muon.py": {
            "blob_sha1": "19ed003fac528b1aeb1b058c0e2c6fb2d9cfffcf",
            "sha256_lf": "7e7bd1a983221a88de12996ba2afd463fb8eb166826f7d7498ea74ea385749a4",
        },
        "src/atomzero/lora.py": {
            "blob_sha1": "45fe47633eccea16db811af6c9b773815fb02a9f",
            "sha256_lf": "3b6b8cd4fa4e4c34b4357dd7ade7b0a920321b51bdd02a81cd2098279bc39ed3",
        },
        "research/__init__.py": {
            "blob_sha1": "5000358f9858ff2937a91ff6d7ab2655245b8ed0",
            "sha256_lf": "56816291cd7f8ce2911bd9381123b83067ad9facd2bfc818b2bebca73c492bab",
        },
        "research/train_dense_lm.py": {
            "blob_sha1": "c2650545678f0b4d8e931e2e36fc633a36a94fb9",
            "sha256_lf": "c4162a9fc604863b3105a62aeca16833ed3790ae6fd2e7a181f8726f0938df86",
        },
        "research/eval_pretrain.py": {
            "blob_sha1": "5f62f2c4bd126f62db57bec0965ca0cd39345c6f",
            "sha256_lf": "a2113647e57a9d2830e4b15413fcedd018696858c6f475115dcd8ae01613b0a3",
        },
        "research/adapter_runtime.py": {
            "blob_sha1": "211ab1688c9d90ac6a5f47a6ada27bfe69b6a03a",
            "sha256_lf": "0a38826614b5f9e16557d11180d6bc6652c7935bcab3a5b5199c7889aa000f91",
        },
    },
}
EXPECTED_SOURCE_MANIFEST_SHA256 = (
    "a29f01397ef7c73dfcc7ded798338e375a737f5144798ae481ef4da9a79a334d")

# Frozen model specs
MODEL_63M_CONFIG_SUBSET = {
    "vocab": 8192, "dim": 768, "layers": 8, "heads": 12, "ff": 2048,
    "max_seq": 512, "causal_sdpa": True, "modern_block": True,
    "modern_deltanet": False, "rope": True, "rmsnorm": True, "swiglu": True,
    "qk_norm": True, "value_residual": True, "gated_attn": True,
    "logit_softcap": 0.0, "linear_attn_ratio": 0.0, "hybrid_layers": None,
    "linear_attn_impl": "chunk", "linear_attn_chunk_size": 64,
    "linear_attn_conv_kernel": 4, "layer_types": ["full"] * 8,
    "ttt": {"enabled": False}, "speedrun_tricks": False, "smear_gate": False,
    "unet_skips": False, "bigram_hash": False, "bigram_buckets": 2048,
}
MODEL_126M_CONFIG_SUBSET = dict(MODEL_63M_CONFIG_SUBSET)
MODEL_126M_CONFIG_SUBSET.update({
    "dim": 896, "layers": 12, "heads": 14, "ff": 2496,
    "layer_types": ["full"] * 12,
})
EXPECTED_PARAMS_63M = 63_027_047
EXPECTED_PARAMS_126M = 126_603_827
EXPECTED_DELTA_PARAMS = 63_576_780
MODEL_SPECS = {
    "126m": {
        "candidate_type": "scale_126m",
        "expected_params": EXPECTED_PARAMS_126M,
        "expected_config_subset": MODEL_126M_CONFIG_SUBSET,
        "vocab": 8192, "seq": 512, "layers": 12, "dim": 896, "heads": 14,
        "head_dim": 64, "ff": 2496, "ff_multiple_of": 64,
        "rope_even_head_dim": True, "modern_block": True,
        "causal_sdpa": True, "swiglu": True, "rmsnorm": True,
        "qk_norm": True, "value_residual": True, "gated_attn": True,
        "ttt": False, "hybrid": False, "speedrun_tricks": False,
        "params_formula_values": {"V": 8192, "D": 896, "H": 14, "F": 2496, "L": 12},
    },
    "63m": {
        "candidate_type": "control_63m",
        "expected_params": EXPECTED_PARAMS_63M,
        "expected_config_subset": MODEL_63M_CONFIG_SUBSET,
        "vocab": 8192, "seq": 512, "layers": 8, "dim": 768, "heads": 12,
        "head_dim": 64, "ff": 2048, "ff_multiple_of": 64,
        "rope_even_head_dim": True, "modern_block": True,
        "causal_sdpa": True, "swiglu": True, "rmsnorm": True,
        "qk_norm": True, "value_residual": True, "gated_attn": True,
        "ttt": False, "hybrid": False, "speedrun_tricks": False,
        "params_formula_values": {"V": 8192, "D": 768, "H": 12, "F": 2048, "L": 8},
    },
}

# Exact token / step / sampler math
SEQ = 512
BATCH_PRIMARY = 32
GRAD_ACCUM_PRIMARY = 8
BATCH_FALLBACK = 16
GRAD_ACCUM_FALLBACK = 16
TOKENS_PER_STEP = 131_072
S1_STEPS = 763
S1_TOKENS = 100_007_936
ISO_TOKEN_STEPS = 19_317
ISO_TOKEN_TOKENS = 2_531_917_824
FULL_EPOCH_STEPS = 45_777
FULL_EPOCH_TOKEN_POSITIONS = 6_000_082_944
CONTINUATION_STEPS = 26_460
CONTINUATION_TOKENS = 3_468_165_120
CHECKPOINT_EVERY_STEPS = 500
WARMUP_STEPS = 16
ADAMW_LR = 0.0006
ADAMW_BETAS = (0.9, 0.95)
ADAMW_WD = 0.1
ADAMW_EPS = 1e-8
MUON_LR_DEFAULT = 0.02
MUON_LR_PROBE = 0.01
MUON_MOMENTUM = 0.95
MUON_NS_STEPS = 5
MUON_WD = 0.1
MUON_SCALE = "standard"
CHUNK_TOKENS = SEQ + 1
TOTAL_CHUNKS = 11_695_913
VAL_CHUNKS = 64
BASE_TRAIN_CHUNKS = 11_695_849
EXCLUDED_CHUNKS = 519
TRAIN_CHUNKS_AFTER_EXCLUSION = 11_695_330
TRAILING_REMAINDER_TOKENS = 381
PER_RANGE_CHUNKS = {
    "dev_fineweb": 65, "fresh_code": 65, "fresh_fineweb_far": 65,
    "fresh_math": 65, "fresh_smoltalk": 65, "fresh_ultrachat": 65,
    "fresh_wikitext": 65, E0_SLICE: 64,
}
S1_CHUNK_DRAWS = S1_STEPS * 256
ISO_TOKEN_CHUNK_DRAWS = ISO_TOKEN_STEPS * 256
FULL_EPOCH_CHUNK_DRAWS = FULL_EPOCH_STEPS * 256
EPOCH2_CHUNKS_FOR_6B = FULL_EPOCH_CHUNK_DRAWS - TRAIN_CHUNKS_AFTER_EXCLUSION
DEV_TAIL64_CHUNK_START = 11_695_849
DEV_TAIL64_CHUNK_END = 11_695_912
DEV_TAIL64_TOKEN_START = 5_999_970_537
DEV_TAIL64_TOKEN_END_EXCLUSIVE = 6_000_003_369

# Gate thresholds / tolerance
GATE_TOLERANCE = 1e-12
S1_LR001_THRESHOLD_NATS = 0.01
S2_S3_MAX_DELTA_NATS = -0.05
S4_MAX_DELTA_NATS = -0.08

# Budgets (planning, USD)
BUDGET_CAPS = {
    "s1_lr002": 1.50, "s1_lr001": 1.50,
    "s2_63m": 3.50, "s2_126m": 5.50, "s2_126m_lr001": 5.50,
    "s3_63m": 1.75, "s3_126m": 3.25, "s3_126m_lr001": 3.25,
    "s4_126m": 6.50, "s4_126m_lr001": 6.50,
}
BUDGET_TTLS_HOURS = {
    "s1_lr002": 4.0, "s1_lr001": 4.0,
    "s2_63m": 10.0, "s2_126m": 16.0, "s2_126m_lr001": 16.0,
    "s3_63m": 8.0, "s3_126m": 14.0, "s3_126m_lr001": 14.0,
    "s4_126m": 18.0, "s4_126m_lr001": 18.0,
}
POD_NAMES = {
    "s1_lr002": "atomzero-scale126m-s1",
    "s1_lr001": "atomzero-scale126m-s1",
    "s2_63m": "atomzero-scale126m-s2-63m",
    "s2_126m": "atomzero-scale126m-s2-126m",
    "s2_126m_lr001": "atomzero-scale126m-s2-126m",
    "s3_63m": "atomzero-scale126m-s3-63m",
    "s3_126m": "atomzero-scale126m-s3-126m",
    "s3_126m_lr001": "atomzero-scale126m-s3-126m",
    "s4_126m": "atomzero-scale126m-s4-126m",
    "s4_126m_lr001": "atomzero-scale126m-s4-126m",
}
WORST_CASE_CAPS_TOTAL_USD = 22.00

SEED_SCAN = {
    "scan_date": "2026-12-29",
    "requested_seeds": [20270317, 20270318, 20270319, 20270320],
    "allocated_seed_block": [20270317, 20270331],
    "screen_seed": 20270317,
    "confirmation_optional_seed": 20270318,
    "continuation_optional_seed": 20270319,
    "spare_fallback_seeds": list(range(20270320, 20270332)),
    "jepa_pilot_seeds_checked": [20261251, 20261252, 20261253],
    "other_allocations_checked": [
        "20261226-20261232", "20270101-20270107", "20270108-20270110",
        "20270115-20270118", "20270123-20270126", "20270131-20270203",
        "20270204-20270223", "20270224-20270316",
    ],
    "collisions_found": [],
    "fresh_seeds": [20270317, 20270318, 20270319, 20270320],
    "fallback_rule": (
        "If any requested seed collides with another branch/fixture, stop and "
        "report a blocker or shift to the next contiguous unused block "
        ">= 20270320 with a documented scan before launch. No collision was "
        "found; no shift was used."),
    "method": (
        "2026-12-29 fail-closed external scan for regex 202703(1[7-9]|2[0-9]|3[01]) "
        "across main repo, registered and unregistered worktrees, temp tree "
        "(excluding next_wave_scan_tmp, this worktree and build tmp) and git "
        "history; planning report hits in next_wave_scan_tmp are expected "
        "allocation planning only. Receipt: research/scale_protocol_seed_scan.json"),
    "receipt": "research/scale_protocol_seed_scan.json",
    "zero_external_hits": True,
}
# Updated to the exact receipt SHA once the live scan receipt is frozen.
EXPECTED_SEED_SCAN_RECEIPT_SHA256 = (
    "7d50931aef8c854f648fcc63e0a0c63040f6e52902ccaef6ecc91c8093efe4b6")

# Expected phase-specific seeds / steps / lr
EXPECTED_PHASE_SEED = {
    "s1_lr002": 20270317, "s1_lr001": 20270317,
    "s2_63m": 20270317, "s2_126m": 20270317, "s2_126m_lr001": 20270317,
    "s3_63m": 20270318, "s3_126m": 20270318, "s3_126m_lr001": 20270318,
    "s4_126m": 20270319, "s4_126m_lr001": 20270319,
}
EXPECTED_PHASE_VARIANT = {
    "s1_lr002": "126m", "s1_lr001": "126m",
    "s2_63m": "63m", "s2_126m": "126m", "s2_126m_lr001": "126m",
    "s3_63m": "63m", "s3_126m": "126m", "s3_126m_lr001": "126m",
    "s4_126m": "126m", "s4_126m_lr001": "126m",
}
EXPECTED_PHASE_MUON_LR = {
    "s1_lr002": 0.02, "s1_lr001": 0.01,
    "s2_63m": 0.02, "s2_126m": 0.02, "s2_126m_lr001": 0.01,
    "s3_63m": 0.02, "s3_126m": 0.02, "s3_126m_lr001": 0.01,
    "s4_126m": 0.02, "s4_126m_lr001": 0.01,
}
EXPECTED_PHASE_STEPS = {
    k: (S1_STEPS if k.startswith("s1_") else
        FULL_EPOCH_STEPS if k.startswith("s4_") else ISO_TOKEN_STEPS)
    for k in PHASE_KEYS
}
EXPECTED_PHASE_TOKENS = {
    k: (S1_TOKENS if k.startswith("s1_") else
        FULL_EPOCH_TOKEN_POSITIONS if k.startswith("s4_") else ISO_TOKEN_TOKENS)
    for k in PHASE_KEYS
}
S4_FROM_PHASE = {
    "s4_126m": "s2_126m",
    "s4_126m_lr001": "s2_126m_lr001",
}
CHECKPOINT_META_SCHEMA = "atomzero.scale_protocol.checkpoint_meta.v1"
_HEX64_RE = re.compile(r"^[0-9a-f]{64}$")


def sha256_bytes(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def sha256_file(path: str | Path) -> str:
    h = hashlib.sha256()
    with Path(path).open("rb") as fh:
        for block in iter(lambda: fh.read(1 << 20), b""):
            h.update(block)
    return h.hexdigest()


def lf_normalized_sha256(data: bytes) -> str:
    return hashlib.sha256(data.replace(b"\r\n", b"\n")).hexdigest()


def canonical_json_sha256(obj) -> str:
    raw = json.dumps(obj, sort_keys=True, separators=(",", ":")).encode("utf-8")
    return hashlib.sha256(raw).hexdigest()


def source_manifest_sha256(manifest: dict) -> str:
    return canonical_json_sha256(manifest)


def strict_json_loads(raw: bytes | str, name: str = "json"):
    if isinstance(raw, bytes):
        text = raw.decode("utf-8")
    else:
        text = raw

    def _reject_constant(token):
        raise ValueError(f"{name}: non-finite JSON constant {token!r}")

    try:
        return json.loads(text, parse_constant=_reject_constant)
    except ValueError:
        raise
    except Exception as exc:  # noqa: BLE001
        raise ValueError(f"{name}: invalid JSON: {exc!r}") from exc


def load_json_strict(path: str | Path, name: str = "") -> tuple[object | None, str | None]:
    path = Path(path)
    try:
        raw = path.read_bytes()
    except Exception as exc:  # noqa: BLE001
        return None, f"cannot read {name or path}: {exc!r}"
    try:
        return strict_json_loads(raw, name or str(path)), None
    except ValueError as exc:
        return None, str(exc)


def load_config_file(path: str | Path) -> tuple[dict, bytes]:
    path = Path(path)
    raw = path.read_bytes()
    cfg = strict_json_loads(raw, path.name)
    if not isinstance(cfg, dict):
        raise ValueError(f"{path.name}: top-level must be object")
    return cfg, raw


def param_formula(vocab: int, dim: int, layers: int, heads: int, ff: int) -> int:
    """Exact TransformerLM parameter count for the Modern block recipe.

    P = V*D + L*(4D^2 + 4D + 2*(D/H) + D*H + H + 2D + 3*D*F) + (L-1) + D
    """
    if heads <= 0 or dim % heads != 0:
        raise ValueError("dim must be divisible by heads")
    if ff <= 0:
        raise ValueError("ff must be positive")
    per_layer = (4 * dim * dim + 4 * dim + 2 * (dim // heads)
                 + dim * heads + heads + 2 * dim + 3 * dim * ff)
    return vocab * dim + layers * per_layer + (layers - 1) + dim


def is_finite_number(value) -> bool:
    return (isinstance(value, (int, float)) and not isinstance(value, bool)
            and value == value and value not in (float("inf"), float("-inf")))


def resolve_phase_config_path(phase_key: str) -> str:
    if phase_key not in EXPECTED_CONFIG_FILE:
        raise KeyError(phase_key)
    return f"research/{EXPECTED_CONFIG_FILE[phase_key]}"


def _validate_model_block(cfg: dict, problems: list[str], pk: str) -> None:
    model = cfg.get("model")
    if not isinstance(model, dict):
        problems.append("model must be an object")
        return
    variant = EXPECTED_PHASE_VARIANT[pk]
    spec = MODEL_SPECS[variant]
    for key, want in spec.items():
        if model.get(key) != want:
            problems.append(f"model.{key}={model.get(key)!r} != {want!r}")
    formula = param_formula(8192, model.get("dim", 0), model.get("layers", 0),
                            model.get("heads", 0), model.get("ff", 0))
    if formula != spec["expected_params"]:
        problems.append(
            f"parameter formula {formula} != expected {spec['expected_params']}")
    if model.get("expected_config_subset") != spec["expected_config_subset"]:
        problems.append("model.expected_config_subset mismatch")
    if model.get("head_dim") != model.get("dim", 0) // max(1, model.get("heads", 1)):
        problems.append("head_dim mismatch")
    if model.get("head_dim") % 2 != 0:
        problems.append("RoPE requires even head_dim")
    if model.get("ff", 0) % 64 != 0:
        problems.append("ff must be multiple of 64")
    if model.get("ttt") is not False or model.get("hybrid") is not False \
            or model.get("speedrun_tricks") is not False:
        problems.append("TTT/hybrid/speedrun flags must be false")


def _validate_recipe_block(cfg: dict, problems: list[str], pk: str) -> None:
    r = cfg.get("recipe")
    if not isinstance(r, dict):
        problems.append("recipe must be an object")
        return
    variant = EXPECTED_PHASE_VARIANT[pk]
    seed = EXPECTED_PHASE_SEED[pk]
    muon_lr = EXPECTED_PHASE_MUON_LR[pk]
    steps = EXPECTED_PHASE_STEPS[pk]
    want = {
        "optimizer": "muon", "muon_lr": muon_lr, "muon_momentum": MUON_MOMENTUM,
        "muon_ns_steps": MUON_NS_STEPS, "muon_wd": MUON_WD,
        "muon_scale": MUON_SCALE, "muon_nesterov": True,
        "adamw_lr": ADAMW_LR, "adamw_betas": list(ADAMW_BETAS),
        "adamw_wd": ADAMW_WD, "adamw_eps": ADAMW_EPS,
        "warmup_steps": WARMUP_STEPS, "schedule": "cosine_warmup16_to_0.1x_base_lr",
        "grad_clip": 1.0, "modern_block": True, "causal_sdpa": True,
        "gradient_checkpointing": False, "precision": "fp16_autocast_gradscaler",
        "log_every": 10, "save_every": CHECKPOINT_EVERY_STEPS,
        "steps": steps, "total_steps": steps if not pk.startswith("s4_") else FULL_EPOCH_STEPS,
        "seed": seed, "resume": pk.startswith("s4_"),
        "trainer_script": "research/train_dense_lm.py",
        "wrapper_script": "research/scale_protocol_train.py",
        "ttt": False, "speedrun_tricks": False, "hybrid": False,
    }
    for key, value in want.items():
        if r.get(key) != value:
            problems.append(f"recipe.{key}={r.get(key)!r} != {value!r}")
    expected_cli = [
        "--modern-block", "--causal-sdpa", "--optimizer", "muon",
        "--muon-lr", str(muon_lr), "--muon-momentum", "0.95",
        "--muon-ns-steps", "5", "--muon-wd", "0.1", "--muon-scale", "standard",
    ]
    if r.get("cli_args") != expected_cli:
        problems.append(f"recipe.cli_args={r.get('cli_args')!r} != {expected_cli!r}")
    forbidden = r.get("forbidden_flags")
    if not isinstance(forbidden, list) or not forbidden:
        problems.append("recipe.forbidden_flags missing")
    else:
        for flag in r.get("cli_args", []):
            if flag in forbidden:
                problems.append(f"forbidden flag in cli_args: {flag}")
    if variant == "63m" and muon_lr != 0.02:
        problems.append("63m control must use default muon lr 0.02")
    # batch path math
    bp = cfg.get("batch_paths")
    if not isinstance(bp, dict):
        problems.append("batch_paths must be an object")
        return
    if bp.get("tokens_per_step") != TOKENS_PER_STEP \
            or bp.get("seq") != SEQ or bp.get("batch_times_accum") != 256:
        problems.append("batch_paths tokens/seq mismatch")
    prim = bp.get("primary") or {}
    fb = bp.get("fallback") or {}
    if prim.get("batch") != BATCH_PRIMARY or prim.get("grad_accum") != GRAD_ACCUM_PRIMARY \
            or prim.get("gradient_checkpointing") is not False:
        problems.append("batch_paths.primary mismatch")
    if fb.get("batch") != BATCH_FALLBACK or fb.get("grad_accum") != GRAD_ACCUM_FALLBACK \
            or fb.get("gradient_checkpointing") is not False:
        problems.append("batch_paths.fallback mismatch")
    if prim.get("batch", 0) * prim.get("grad_accum", 0) * SEQ != TOKENS_PER_STEP:
        problems.append("primary tokens/step != 131072")
    if fb.get("batch", 0) * fb.get("grad_accum", 0) * SEQ != TOKENS_PER_STEP:
        problems.append("fallback tokens/step != 131072")
    trig = bp.get("fallback_trigger") or {}
    if trig.get("peak_gpu_memory_mib_threshold") != 21504 \
            or trig.get("consecutive_memory_samples") != 2 \
            or trig.get("evaluate_window_steps") != 20:
        problems.append("batch_paths.fallback_trigger mismatch")


def _validate_data_block(cfg: dict, problems: list[str]) -> None:
    d = cfg.get("data")
    if not isinstance(d, dict):
        problems.append("data must be an object")
        return
    want = {
        "dataset": CORPUS_DATASET, "corpus_url": CORPUS_URL,
        "full_bytes": EXPECTED_CORPUS_BYTES,
        "full_tokens": EXPECTED_CORPUS_TOKENS,
        "full_sha256": EXPECTED_CORPUS_SHA256,
        "dtype": EXPECTED_DTYPE, "vocab": EXPECTED_VOCAB,
        "end_token_id": EXPECTED_END_TOKEN_ID,
        "local_relpath": EXPECTED_CORPUS_RELPATH,
    }
    for key, value in want.items():
        if d.get(key) != value:
            problems.append(f"data.{key}={d.get(key)!r} != {value!r}")
    tok = d.get("tokenizer") or {}
    if tok.get("path") != "data/chat_en_bpe8k.json" \
            or tok.get("sha256") != EXPECTED_TOKENIZER_SHA256 \
            or tok.get("vocab") != EXPECTED_VOCAB:
        problems.append("data.tokenizer mismatch")
    ex = d.get("exclusion") or {}
    if ex.get("apply_sampler_exclusion") is not True:
        problems.append("data.exclusion.apply_sampler_exclusion must be true")
    if ex.get("eval_manifest") != f"research/{EVAL_MANIFEST_FILE}" \
            or ex.get("eval_manifest_sha256") != EXPECTED_EVAL_MANIFEST_SHA256:
        problems.append("data.exclusion eval manifest pin mismatch")
    if ex.get("source_slices_manifest") != f"research/{SLICES_MANIFEST_FILE}" \
            or ex.get("source_slices_manifest_sha256") != EXPECTED_SLICES_MANIFEST_SHA256:
        problems.append("data.exclusion slices manifest pin mismatch")
    if ex.get("excluded_slice_names") != list(ALL_EVAL_SLICES):
        problems.append("data.exclusion.excluded_slice_names mismatch")
    for key, value in {
        "expected_total_chunks": TOTAL_CHUNKS,
        "expected_val_chunks": VAL_CHUNKS,
        "expected_base_train_chunks": BASE_TRAIN_CHUNKS,
        "expected_excluded_chunks": EXCLUDED_CHUNKS,
        "expected_train_chunks_after_exclusion": TRAIN_CHUNKS_AFTER_EXCLUSION,
        "expected_per_range_chunks": PER_RANGE_CHUNKS,
        "trailing_remainder_tokens": TRAILING_REMAINDER_TOKENS,
    }.items():
        if ex.get(key) != value:
            problems.append(f"data.exclusion.{key} mismatch")


def _validate_eval_block(cfg: dict, problems: list[str], pk: str) -> None:
    ev = cfg.get("eval")
    if not isinstance(ev, dict):
        problems.append("eval must be an object")
        return
    if pk.startswith("s1_"):
        if ev.get("mode") != "dev_tail64_only_non_gate" \
                or ev.get("frozen_eval_slices_scored") is not False:
            problems.append("S1 eval must be non-gate dev_tail64 only")
        if ev.get("dev_metric") != "dev_tail64_nll" \
                or ev.get("dev_tail64_chunk_indices") != [DEV_TAIL64_CHUNK_START, DEV_TAIL64_CHUNK_END] \
                or ev.get("dev_tail64_token_start") != DEV_TAIL64_TOKEN_START \
                or ev.get("dev_tail64_token_end_exclusive") != DEV_TAIL64_TOKEN_END_EXCLUSIVE:
            problems.append("S1 dev_tail64 fields mismatch")
        return
    if ev.get("mode") != "frozen_scale_slices" \
            or ev.get("primary_metric") != "fresh_macro_nll" \
            or ev.get("co_primary_metric") != "e0_nll" \
            or ev.get("eval_manifest") != f"research/{EVAL_MANIFEST_FILE}" \
            or ev.get("eval_manifest_sha256") != EXPECTED_EVAL_MANIFEST_SHA256 \
            or ev.get("fresh_macro_slices") != list(FRESH_SLICES) \
            or ev.get("diagnostic_slices") != ["dev_fineweb"] \
            or ev.get("required_scored_slices") != list(ALL_EVAL_SLICES) \
            or ev.get("score_all_slices") is not True \
            or ev.get("report_all_slices") is not True \
            or ev.get("no_tuning") is not True:
        problems.append("eval frozen_scale_slices block mismatch")


def _validate_gate_budget(cfg: dict, problems: list[str], pk: str) -> None:
    gate = cfg.get("gate")
    if not isinstance(gate, dict):
        problems.append("gate must be an object")
        return
    if pk.startswith("s1_"):
        if gate.get("kind") != "s1_lr_dev" \
                or gate.get("threshold_nats") != S1_LR001_THRESHOLD_NATS \
                or gate.get("boundary_tolerance") != GATE_TOLERANCE \
                or gate.get("default_selected_lr") != 0.02 \
                or gate.get("probe_lr") != 0.01 \
                or gate.get("uses_frozen_eval") is not False:
            problems.append("S1 gate/decision rule mismatch")
    elif pk.startswith("s2_"):
        if gate.get("kind") != "s2_paired_screen" \
                or gate.get("seed") != 20270317 \
                or gate.get("max_delta_nats") != S2_S3_MAX_DELTA_NATS \
                or gate.get("boundary_tolerance") != GATE_TOLERANCE \
                or gate.get("metric") != "fresh_macro_nll" \
                or gate.get("e0_co_primary_required") is not True:
            problems.append("S2 gate mismatch")
    elif pk.startswith("s3_"):
        if gate.get("kind") != "s3_paired_confirmation" \
                or gate.get("seed") != 20270318 \
                or gate.get("max_delta_nats") != S2_S3_MAX_DELTA_NATS \
                or gate.get("boundary_tolerance") != GATE_TOLERANCE \
                or gate.get("metric") != "fresh_macro_nll":
            problems.append("S3 gate mismatch")
    elif pk.startswith("s4_"):
        if gate.get("kind") != "s4_continuation" \
                or gate.get("seed") != 20270319 \
                or gate.get("max_delta_nats") != S4_MAX_DELTA_NATS \
                or gate.get("boundary_tolerance") != GATE_TOLERANCE \
                or gate.get("metric") != "fresh_macro_nll":
            problems.append("S4 gate mismatch")
    budget = cfg.get("budget")
    if not isinstance(budget, dict):
        problems.append("budget must be an object")
        return
    if budget.get("cap_usd") != BUDGET_CAPS[pk]:
        problems.append(f"budget.cap_usd={budget.get('cap_usd')!r} != {BUDGET_CAPS[pk]}")
    if budget.get("ttl_hours") != BUDGET_TTLS_HOURS[pk]:
        problems.append(f"budget.ttl_hours={budget.get('ttl_hours')!r} != {BUDGET_TTLS_HOURS[pk]}")
    if budget.get("pod_name") != POD_NAMES[pk]:
        problems.append(f"budget.pod_name={budget.get('pod_name')!r} != {POD_NAMES[pk]}")
    abort = cfg.get("abort_rules") or {}
    if abort.get("min_tok_s") != 40000 or abort.get("non_finite") is None \
            or abort.get("loss_divergence") is None or abort.get("no_tuning_on_frozen_eval") is not True:
        problems.append("abort_rules mismatch")
    if pk.startswith("s4_"):
        res = cfg.get("resume") or {}
        if res.get("enabled") is not True \
                or res.get("expected_start_step") != ISO_TOKEN_STEPS \
                or res.get("expected_start_tokens") != ISO_TOKEN_TOKENS \
                or res.get("expected_resume_checkpoint_step") != ISO_TOKEN_STEPS \
                or res.get("extended_total_steps") != FULL_EPOCH_STEPS \
                or res.get("extended_total_tokens") != FULL_EPOCH_TOKEN_POSITIONS \
                or res.get("continuation_steps") != CONTINUATION_STEPS \
                or res.get("continuation_tokens") != CONTINUATION_TOKENS:
            problems.append("S4 resume arithmetic/fields mismatch")
        if pk == "s4_126m" and res.get("from_phase") != "s2_126m":
            problems.append("S4 lr002 must resume s2_126m")
        if pk == "s4_126m_lr001" and res.get("from_phase") != "s2_126m_lr001":
            problems.append("S4 lr001 must resume s2_126m_lr001")


def validate_config(cfg: object, phase_key: str, raw: bytes | None = None) -> list[str]:
    """Fail-closed validation of one frozen phase config."""
    problems: list[str] = []
    if not isinstance(cfg, dict):
        return ["config must be an object"]
    if phase_key not in PHASE_KEYS:
        return [f"unknown phase_key {phase_key!r}"]
    if raw is not None:
        if sha256_bytes(raw) != EXPECTED_CONFIG_RAW_SHA256[phase_key]:
            problems.append(f"config raw sha256 mismatch for {phase_key}")
        if lf_normalized_sha256(raw) != EXPECTED_CONFIG_LF_SHA256[phase_key]:
            problems.append(f"config LF sha256 mismatch for {phase_key}")
    if canonical_json_sha256(cfg) != EXPECTED_CONFIG_CANONICAL_SHA256[phase_key]:
        problems.append(f"config canonical sha256 mismatch for {phase_key}")
    if cfg.get("schema_version") != 1 or cfg.get("harness") != EXPECTED_HARNESS \
            or cfg.get("round") != EXPECTED_ROUND or cfg.get("config_kind") != "phase":
        problems.append("schema/harness/round/config_kind mismatch")
    if cfg.get("phase") != phase_key.split("_", 1)[0]:
        problems.append("phase field mismatch")
    if cfg.get("phase_key") != phase_key:
        problems.append("phase_key mismatch")
    if cfg.get("name") != f"scale_protocol_{phase_key}_20261229":
        problems.append("name mismatch")
    if cfg.get("base_commit") != EXPECTED_BASE_COMMIT:
        problems.append("base_commit mismatch")
    if cfg.get("seed") != EXPECTED_PHASE_SEED[phase_key] \
            or cfg.get("seeds") != [EXPECTED_PHASE_SEED[phase_key]]:
        problems.append("seed mismatch")
    if cfg.get("seed_scan") != SEED_SCAN:
        problems.append("seed_scan block mismatch")
    if cfg.get("variant") != EXPECTED_PHASE_VARIANT[phase_key]:
        problems.append("variant mismatch")
    if source_manifest_sha256(cfg.get("source_manifest", {})) != EXPECTED_SOURCE_MANIFEST_SHA256:
        problems.append("source_manifest hash mismatch")
    if cfg.get("source_manifest") != EXPECTED_SOURCE_MANIFEST:
        problems.append("source_manifest content mismatch")
    _validate_model_block(cfg, problems, phase_key)
    _validate_recipe_block(cfg, problems, phase_key)
    _validate_data_block(cfg, problems)
    _validate_eval_block(cfg, problems, phase_key)
    _validate_gate_budget(cfg, problems, phase_key)
    runner = cfg.get("runner") or {}
    if runner.get("workspace") != WORKSPACE \
            or runner.get("status_file") != f"status_{phase_key}.json" \
            or runner.get("checkpoint_every_steps") != CHECKPOINT_EVERY_STEPS \
            or runner.get("preflight_check_cli_help") is not True:
        problems.append("runner block mismatch")
    if not isinstance(cfg.get("claims"), str) or "no capability" not in cfg.get("claims", ""):
        problems.append("claims/no-claim field missing")
    return problems


def validate_umbrella(umb: object, raw: bytes | None = None) -> list[str]:
    problems: list[str] = []
    if not isinstance(umb, dict):
        return ["umbrella must be an object"]
    if raw is not None:
        if sha256_bytes(raw) != EXPECTED_UMBRELLA_RAW_SHA256:
            problems.append("umbrella raw sha256 mismatch")
        if lf_normalized_sha256(raw) != EXPECTED_UMBRELLA_LF_SHA256:
            problems.append("umbrella LF sha256 mismatch")
    if canonical_json_sha256(umb) != EXPECTED_UMBRELLA_CANONICAL_SHA256:
        problems.append("umbrella canonical sha256 mismatch")
    if umb.get("harness") != EXPECTED_HARNESS or umb.get("round") != EXPECTED_ROUND \
            or umb.get("config_kind") != "umbrella":
        problems.append("umbrella header mismatch")
    if umb.get("base_commit") != EXPECTED_BASE_COMMIT:
        problems.append("umbrella base_commit mismatch")
    if umb.get("seed_scan") != SEED_SCAN:
        problems.append("umbrella seed_scan mismatch")
    if umb.get("source_manifest_sha256") != EXPECTED_SOURCE_MANIFEST_SHA256:
        problems.append("umbrella source_manifest_sha256 mismatch")
    ev = umb.get("eval_manifest") or {}
    if ev.get("sha256") != EXPECTED_EVAL_MANIFEST_SHA256 \
            or ev.get("source_slices_manifest_sha256") != EXPECTED_SLICES_MANIFEST_SHA256 \
            or ev.get("primary_metric") != "fresh_macro_nll" \
            or ev.get("co_primary_metric") != "e0_nll":
        problems.append("umbrella eval_manifest mismatch")
    cfg_meta = umb.get("configs") or {}
    if set(cfg_meta) != set(PHASE_KEYS):
        problems.append("umbrella configs keys mismatch")
    else:
        for pk in PHASE_KEYS:
            m = cfg_meta[pk]
            if m.get("config_sha256_lf") != EXPECTED_CONFIG_LF_SHA256[pk] \
                    or m.get("config_sha256") != EXPECTED_CONFIG_RAW_SHA256[pk] \
                    or m.get("config_canonical_sha256") != EXPECTED_CONFIG_CANONICAL_SHA256[pk]:
                problems.append(f"umbrella config hash mismatch for {pk}")
    if umb.get("budget_plan", {}).get("worst_case_caps_total_usd") != WORST_CASE_CAPS_TOTAL_USD:
        problems.append("umbrella worst_case_caps_total_usd mismatch")
    for pk in PHASE_KEYS:
        if EXPECTED_PHASE_SEED[pk] in (20261251, 20261252, 20261253):
            problems.append(f"seed collision with JEPA pilot for {pk}")
    return problems


def validate_all_frozen_configs(root: str | Path) -> tuple[list[str], dict]:
    root = Path(root)
    problems: list[str] = []
    configs: dict[str, dict] = {}
    for pk in PHASE_KEYS:
        path = root / "research" / EXPECTED_CONFIG_FILE[pk]
        if not path.is_file():
            problems.append(f"missing frozen config: {path}")
            continue
        try:
            cfg, raw = load_config_file(path)
        except Exception as exc:  # noqa: BLE001
            problems.append(f"cannot load {path.name}: {exc!r}")
            continue
        probs = validate_config(cfg, pk, raw=raw)
        problems.extend(f"{pk}: {p}" for p in probs)
        configs[pk] = cfg
    umb_path = root / "research" / UMBRELLA_CONFIG_FILE
    try:
        umb, raw = load_config_file(umb_path)
        problems.extend(f"umbrella: {p}" for p in validate_umbrella(umb, raw=raw))
    except Exception as exc:  # noqa: BLE001
        problems.append(f"cannot load umbrella: {exc!r}")
    return problems, configs


def validate_source_files(root: str | Path) -> list[str]:
    root = Path(root)
    problems: list[str] = []
    manifest = EXPECTED_SOURCE_MANIFEST["files"]
    for rel, pin in manifest.items():
        path = root / rel
        if not path.is_file():
            problems.append(f"missing source file: {rel}")
            continue
        raw = path.read_bytes()
        lf_sha = lf_normalized_sha256(raw)
        if lf_sha != pin["sha256_lf"]:
            problems.append(f"source LF sha256 mismatch: {rel}")
    return problems


def expected_slice_entry(name: str) -> dict:
    return EXPECTED_SLICE_MANIFEST_SLICES[name]


def validate_eval_manifest(manifest: object, *, strict_pins: bool = True) -> list[str]:
    """Validate the frozen scale eval manifest semantics/ranges/pins."""
    problems: list[str] = []
    if not isinstance(manifest, dict):
        return ["eval manifest must be an object"]
    if manifest.get("schema") != "atomzero.scale_protocol.eval_manifest.v1":
        problems.append("eval manifest schema mismatch")
    if manifest.get("harness") != EXPECTED_HARNESS or manifest.get("status") != "frozen":
        problems.append("eval manifest harness/status mismatch")
    src = manifest.get("source_manifest") or {}
    if strict_pins and src.get("sha256") != EXPECTED_SLICES_MANIFEST_SHA256:
        problems.append("eval manifest source_manifest sha mismatch")
    tok = manifest.get("tokenizer") or {}
    if tok.get("sha256") != EXPECTED_TOKENIZER_SHA256 or tok.get("vocab") != EXPECTED_VOCAB:
        problems.append("eval manifest tokenizer pin mismatch")
    corpus = manifest.get("corpus") or {}
    for key, val in {
        "url": CORPUS_URL, "full_bytes": EXPECTED_CORPUS_BYTES,
        "full_tokens": EXPECTED_CORPUS_TOKENS, "full_sha256": EXPECTED_CORPUS_SHA256,
        "dtype": EXPECTED_DTYPE, "vocab": EXPECTED_VOCAB,
        "end_token_id": EXPECTED_END_TOKEN_ID,
    }.items():
        if corpus.get(key) != val:
            problems.append(f"eval manifest corpus.{key} mismatch")
    proto = manifest.get("protocol") or {}
    if proto.get("windows") != SLICE_WINDOWS or proto.get("seq") != SLICE_SEQ \
            or proto.get("tokens_per_slice") != SLICE_TOKENS \
            or proto.get("bytes_per_slice") != SLICE_BYTES:
        problems.append("eval manifest protocol arithmetic mismatch")
    if manifest.get("slice_order") != list(ALL_EVAL_SLICES):
        problems.append("eval manifest slice_order mismatch")
    if manifest.get("primary_fresh_slices") != list(FRESH_SLICES):
        problems.append("eval manifest primary_fresh_slices mismatch")
    pm = manifest.get("primary_metric") or {}
    if pm.get("name") != "fresh_macro_nll" or pm.get("direction") != "lower_is_better" \
            or pm.get("slices") != list(FRESH_SLICES):
        problems.append("primary_metric mismatch")
    if (pm.get("s2_s3_gate") or {}).get("max_delta_nats") != S2_S3_MAX_DELTA_NATS \
            or (pm.get("s2_s3_gate") or {}).get("boundary_tolerance") != GATE_TOLERANCE:
        problems.append("primary_metric S2/S3 gate mismatch")
    if (pm.get("s4_gate") or {}).get("max_delta_nats") != S4_MAX_DELTA_NATS \
            or (pm.get("s4_gate") or {}).get("boundary_tolerance") != GATE_TOLERANCE:
        problems.append("primary_metric S4 gate mismatch")
    cp = manifest.get("co_primary_metric") or {}
    if cp.get("name") != "e0_nll" or cp.get("slice") != E0_SLICE \
            or cp.get("required_report") is not True:
        problems.append("co_primary_metric mismatch")
    slices = manifest.get("slices")
    if not isinstance(slices, dict) or set(slices) != set(ALL_EVAL_SLICES):
        problems.append("eval manifest slices set mismatch")
        return problems
    ranges = []
    for name in ALL_EVAL_SLICES:
        e = slices.get(name)
        if not isinstance(e, dict):
            problems.append(f"slice {name} malformed")
            continue
        exp = EXPECTED_SLICE_MANIFEST_SLICES[name]
        ts, te = e.get("token_start"), e.get("token_end_exclusive")
        bs, be = e.get("byte_start"), e.get("byte_end_inclusive")
        if not all(isinstance(v, int) and not isinstance(v, bool)
                   for v in (ts, te, bs, be)):
            problems.append(f"slice {name} range fields not integers")
            continue
        if (ts, te, bs, be) != (exp["token_start"], exp["token_end_exclusive"],
                                exp["byte_start"], exp["byte_end_inclusive"]):
            problems.append(f"slice {name} range mismatch")
        if te - ts != SLICE_TOKENS:
            problems.append(f"slice {name} token span != {SLICE_TOKENS}")
        if bs != 2 * ts or be != 2 * te - 1 or be - bs + 1 != SLICE_BYTES:
            problems.append(f"slice {name} byte range/offset mismatch")
        if e.get("bytes") != SLICE_BYTES:
            problems.append(f"slice {name} bytes != {SLICE_BYTES}")
        if e.get("sha256") != EXPECTED_SLICE_SHA256[name]:
            problems.append(f"slice {name} sha256 mismatch")
        if e.get("domain") != EXPECTED_SLICE_DOMAINS[name]:
            problems.append(f"slice {name} domain mismatch")
        if e.get("file") != SLICE_FILES[name]:
            problems.append(f"slice {name} file path mismatch")
        if ts < 0 or te > EXPECTED_CORPUS_TOKENS:
            problems.append(f"slice {name} outside corpus token range")
        ranges.append((name, ts, te))
    for i in range(len(ranges)):
        for j in range(i + 1, len(ranges)):
            n1, s1, e1 = ranges[i]
            n2, s2, e2 = ranges[j]
            if s1 < e2 and s2 < e1:
                problems.append(f"slices overlap: {n1} and {n2}")
    if strict_pins:
        expected_roles = {
            "dev_fineweb": "stage0_local_pilot_only",
            E0_SLICE: "co_primary_e0",
        }
        for name in FRESH_SLICES:
            expected_roles[name] = "stage1_fresh_domain_suite"
        for name, role in expected_roles.items():
            if (slices.get(name) or {}).get("role") != role:
                problems.append(f"slice {name} role mismatch")
        e0 = slices.get(E0_SLICE) or {}
        if e0.get("token_start") != 499_966_722 \
                or e0.get("token_end_exclusive") != 499_999_554:
            problems.append("E0 token range mismatch")
        for name in SLICE_ORDER:
            if (slices.get(name) or {}).get("token_start", 0) < 500_000_000:
                problems.append(f"slice {name} overlaps 1GB shard training range")
    return problems


def validate_eval_slice_files(root: str | Path, manifest: dict) -> tuple[list[str], dict]:
    root = Path(root)
    problems: list[str] = []
    info: dict = {}
    for name in ALL_EVAL_SLICES:
        e = (manifest.get("slices") or {}).get(name) or {}
        rel = e.get("file") or SLICE_FILES[name]
        path = root / rel
        if not path.is_file():
            problems.append(f"missing slice file: {rel}")
            continue
        raw = path.read_bytes()
        if len(raw) != SLICE_BYTES:
            problems.append(f"slice {name} file bytes {len(raw)} != {SLICE_BYTES}")
        sha = sha256_bytes(raw)
        if sha != EXPECTED_SLICE_SHA256[name] or sha != e.get("sha256"):
            problems.append(f"slice {name} file sha256 mismatch")
        # token-id range check (uint16 LE)
        bad = False
        max_id = -1
        min_id = 65536
        for off in range(0, len(raw), 2):
            v = raw[off] | (raw[off + 1] << 8)
            if v >= EXPECTED_VOCAB:
                bad = True
                break
            if v > max_id:
                max_id = v
            if v < min_id:
                min_id = v
        if bad or max_id >= EXPECTED_VOCAB or min_id < 0:
            problems.append(f"slice {name} token id out of [0,8192)")
        info[name] = {"bytes": len(raw), "sha256": sha,
                      "min_id": min_id, "max_id": max_id}
    return problems, info


def validate_eval_manifest_files(root: str | Path) -> tuple[list[str], dict]:
    root = Path(root)
    problems: list[str] = []
    path = root / "research" / EVAL_MANIFEST_FILE
    if not path.is_file():
        return [f"missing eval manifest: {path}"], {}
    raw = path.read_bytes()
    if sha256_bytes(raw) != EXPECTED_EVAL_MANIFEST_SHA256:
        problems.append("eval manifest raw sha256 mismatch")
    src_path = root / "research" / SLICES_MANIFEST_FILE
    if not src_path.is_file():
        problems.append(f"missing slices manifest: {src_path}")
    elif sha256_file(src_path) != EXPECTED_SLICES_MANIFEST_SHA256:
        problems.append("source slices manifest sha256 mismatch")
    try:
        manifest = strict_json_loads(raw, "eval_manifest")
    except ValueError as exc:
        return problems + [str(exc)], {}
    if canonical_json_sha256(manifest) != EXPECTED_EVAL_MANIFEST_CANONICAL_SHA256:
        problems.append("eval manifest canonical sha256 mismatch")
    problems.extend(validate_eval_manifest(manifest))
    slice_probs, slice_info = validate_eval_slice_files(root, manifest)
    problems.extend(slice_probs)
    return problems, {"manifest": manifest, "slice_info": slice_info}


def validate_seed_scan_receipt(receipt: object, raw: bytes | None = None,
                               expected_sha: str | None = None) -> list[str]:
    problems: list[str] = []
    want_sha = expected_sha or EXPECTED_SEED_SCAN_RECEIPT_SHA256
    if raw is None:
        raw = json.dumps(receipt, sort_keys=True).encode("utf-8")
    if want_sha and want_sha != "PENDING_RECEIPT_SHA256" and sha256_bytes(raw) != want_sha:
        problems.append("seed scan receipt sha256 mismatch")
    if not isinstance(receipt, dict):
        return problems + ["seed scan receipt must be an object"]
    if receipt.get("requested_seeds") != [20270317, 20270318, 20270319, 20270320]:
        problems.append("seed scan receipt requested_seeds mismatch")
    if receipt.get("zero_external_hits") is not True:
        problems.append("seed scan receipt zero_external_hits is not true")
    if receipt.get("collisions_found") not in ([], None):
        problems.append("seed scan receipt has collisions")
    if receipt.get("external_hits"):
        problems.append("seed scan receipt has external hits")
    if receipt.get("total_external_hits", 0) != 0:
        problems.append("seed scan receipt total_external_hits != 0")
    if receipt.get("total_history_hits", 0) != 0:
        problems.append("seed scan receipt total_history_hits != 0")
    if receipt.get("jepa_pilot_seeds_checked") != [20261251, 20261252, 20261253]:
        problems.append("seed scan receipt JEPA pilot seeds mismatch")
    if receipt.get("jepa_overlap") != []:
        problems.append("seed scan receipt JEPA seed overlap is non-empty")
    return problems


def build_trainer_cli(cfg: dict, *, corpus_path: str, out_dir: str,
                      batch: int, grad_accum: int) -> list[str]:
    """Build the exact trainer CLI list from a frozen config."""
    r = cfg["recipe"]
    m = cfg["model"]
    cli = [
        "--corpus", corpus_path,
        "--out", out_dir,
        "--dim", str(m["dim"]),
        "--layers", str(m["layers"]),
        "--heads", str(m["heads"]),
        "--ff", str(m["ff"]),
        "--seq", str(m["seq"]),
        "--batch", str(batch),
        "--grad-accum", str(grad_accum),
        "--steps", str(r["steps"]),
        "--total-steps", str(r["total_steps"]),
        "--lr", str(r["adamw_lr"]),
        "--warmup", str(r["warmup_steps"]),
        "--seed", str(r["seed"]),
        "--log-every", str(r["log_every"]),
        "--save-every", str(r["save_every"]),
    ]
    if not r["gradient_checkpointing"]:
        cli.append("--no-checkpoint")
    cli.extend(r["cli_args"])
    if r.get("resume"):
        cli.append("--resume")
    for flag in r.get("forbidden_flags", []):
        if flag in cli:
            raise ValueError(f"forbidden flag in trainer CLI: {flag}")
    return cli


def expected_trainer_flags() -> list[str]:
    return [
        "--corpus", "--out", "--dim", "--layers", "--heads", "--ff", "--seq",
        "--batch", "--grad-accum", "--steps", "--total-steps", "--lr",
        "--warmup", "--seed", "--log-every", "--save-every", "--no-checkpoint",
        "--modern-block", "--causal-sdpa", "--optimizer", "--muon-lr",
        "--muon-momentum", "--muon-ns-steps", "--muon-wd", "--muon-scale",
        "--resume",
    ]


def gate_delta_pass(delta: float, max_delta_nats: float,
                    tolerance: float = GATE_TOLERANCE) -> bool:
    """Threshold <= comparison with +1e-12 pass-direction tolerance."""
    if not is_finite_number(delta):
        return False
    return float(delta) <= float(max_delta_nats) + float(tolerance)


def _valid_finite_loss(value) -> bool:
    return is_finite_number(value) and float(value) >= 0.0


def classify_paired_gate(*, control_valid: bool, control_finite: bool,
                         control_loss, candidate_valid: bool,
                         candidate_finite: bool, candidate_loss,
                         max_delta_nats: float = S2_S3_MAX_DELTA_NATS,
                         tolerance: float = GATE_TOLERANCE) -> dict:
    """Paired 126M-vs-63M gate: PASS / NO-GO / NO-DATA."""
    base = {
        "gate": "paired_scale_screen",
        "metric": "fresh_macro_nll",
        "max_delta_nats": max_delta_nats,
        "boundary_tolerance": tolerance,
        "control_valid": bool(control_valid),
        "candidate_valid": bool(candidate_valid),
        "control_finite": bool(control_finite),
        "candidate_finite": bool(candidate_finite),
        "control_loss": control_loss if is_finite_number(control_loss) else None,
        "candidate_loss": candidate_loss if is_finite_number(candidate_loss) else None,
    }
    if not (control_valid and candidate_valid and control_finite
            and candidate_finite and _valid_finite_loss(control_loss)
            and _valid_finite_loss(candidate_loss)):
        return {**base, "status": "NO-DATA", "delta": None,
                "reason": "missing/invalid/non-finite run or eval loss -> NO-DATA, never PASS"}
    delta = float(candidate_loss) - float(control_loss)
    passed = gate_delta_pass(delta, max_delta_nats, tolerance)
    return {**base, "status": "PASS" if passed else "NO-GO", "delta": delta,
            "threshold_met": passed,
            "reason": (f"delta={delta:.12g} <= {max_delta_nats} + {tolerance} "
                       if passed else
                       f"delta={delta:.12g} > {max_delta_nats} + {tolerance}")}


def classify_continuation_gate(*, mid_valid: bool, mid_finite: bool, mid_loss,
                               final_valid: bool, final_finite: bool,
                               final_loss, slices_valid: bool,
                               resume_valid: bool,
                               max_delta_nats: float = S4_MAX_DELTA_NATS,
                               tolerance: float = GATE_TOLERANCE) -> dict:
    """S4 6B continuation gate: final <= mid - 0.08 (+1e-12)."""
    base = {
        "gate": "s4_continuation",
        "metric": "fresh_macro_nll",
        "max_delta_nats": max_delta_nats,
        "boundary_tolerance": tolerance,
        "mid_loss": mid_loss if is_finite_number(mid_loss) else None,
        "final_loss": final_loss if is_finite_number(final_loss) else None,
        "slices_valid": bool(slices_valid),
        "resume_valid": bool(resume_valid),
    }
    if not (mid_valid and final_valid and mid_finite and final_finite
            and _valid_finite_loss(mid_loss) and _valid_finite_loss(final_loss)
            and slices_valid and resume_valid):
        return {**base, "status": "NO-DATA", "delta": None,
                "reason": "invalid/non-finite/resume/slices failure -> NO-DATA, never PASS"}
    delta = float(final_loss) - float(mid_loss)
    passed = gate_delta_pass(delta, max_delta_nats, tolerance)
    return {**base, "status": "PASS" if passed else "NO-GO", "delta": delta,
            "threshold_met": passed,
            "reason": (f"delta={delta:.12g} <= {max_delta_nats} + {tolerance} "
                       if passed else
                       f"delta={delta:.12g} > {max_delta_nats} + {tolerance}")}


def s1_select_lr(*, lr002_valid: bool, lr002_finite: bool, lr002_loss,
                 lr001_valid: bool = False, lr001_finite: bool = False,
                 lr001_loss=None,
                 threshold_nats: float = S1_LR001_THRESHOLD_NATS,
                 tolerance: float = GATE_TOLERANCE) -> dict:
    """Deterministic S1 dev rule: select lr0.01 iff valid and delta <= -0.01."""
    base = {
        "rule": "select_lr001_iff_both_valid_finite_and_dev_delta_le_minus_threshold",
        "metric": "dev_tail64_nll",
        "threshold_nats": threshold_nats,
        "boundary_tolerance": tolerance,
        "lr002_valid": bool(lr002_valid),
        "lr002_finite": bool(lr002_finite),
        "lr002_dev_nll": lr002_loss if is_finite_number(lr002_loss) else None,
        "lr001_valid": bool(lr001_valid),
        "lr001_finite": bool(lr001_finite),
        "lr001_dev_nll": lr001_loss if is_finite_number(lr001_loss) else None,
        "uses_frozen_eval": False,
    }
    if not (lr002_valid and lr002_finite and _valid_finite_loss(lr002_loss)):
        return {**base, "status": "NO-DATA", "selected_muon_lr": None,
                "delta_lr001_minus_lr002": None,
                "reason": "default lr0.02 arm invalid/non-finite -> NO-DATA; S2 blocked"}
    if not (lr001_valid and lr001_finite and _valid_finite_loss(lr001_loss)):
        return {**base, "status": "SELECT_LR002", "selected_muon_lr": 0.02,
                "delta_lr001_minus_lr002": None,
                "reason": "lr0.01 probe missing/invalid/non-finite -> default lr0.02"}
    delta = float(lr001_loss) - float(lr002_loss)
    if delta <= -float(threshold_nats) + float(tolerance):
        return {**base, "status": "SELECT_LR001", "selected_muon_lr": 0.01,
                "delta_lr001_minus_lr002": delta,
                "reason": f"dev delta={delta:.12g} <= -{threshold_nats} + {tolerance}"}
    return {**base, "status": "SELECT_LR002", "selected_muon_lr": 0.02,
            "delta_lr001_minus_lr002": delta,
            "reason": f"dev delta={delta:.12g} > -{threshold_nats} + {tolerance}; default lr0.02"}


def expected_optimizer_metadata(cfg: dict) -> dict:
    r = cfg["recipe"]
    return {
        "optimizer_name": "muon",
        "optimizer_config": {
            "muon_lr": float(r["muon_lr"]),
            "muon_momentum": float(r["muon_momentum"]),
            "muon_ns_steps": int(r["muon_ns_steps"]),
            "muon_nesterov": bool(r["muon_nesterov"]),
            "muon_wd": float(r["muon_wd"]),
            "muon_scale": str(r["muon_scale"]),
            "betas": list(r["adamw_betas"]),
            "eps": float(r["adamw_eps"]),
            "weight_decay": float(r["adamw_wd"]),
        },
        "base_lr": float(r["adamw_lr"]),
        "warmup": int(r["warmup_steps"]),
    }


def is_sha256_hex(value: object) -> bool:
    return isinstance(value, str) and bool(_HEX64_RE.fullmatch(value))


def _optimizer_value_ok(key: str, got, value) -> bool:
    if key == "betas":
        try:
            return [float(x) for x in got] == value
        except Exception:  # noqa: BLE001
            return False
    if key == "muon_ns_steps":
        return (not isinstance(got, bool)) and got == value
    if key == "muon_nesterov":
        return got is True
    if key == "muon_scale":
        return got == value
    return is_finite_number(got) and abs(float(got) - float(value)) <= 1e-12


def _optimizer_metadata_problems(meta: dict, cfg: dict,
                                 label: str = "checkpoint") -> list[str]:
    problems: list[str] = []
    want = expected_optimizer_metadata(cfg)
    if meta.get("optimizer_name") != "muon":
        problems.append(f"{label} optimizer_name={meta.get('optimizer_name')!r} != 'muon'")
    oc = meta.get("optimizer_config")
    if not isinstance(oc, dict):
        problems.append(f"{label} optimizer_config missing")
    else:
        for key, value in want["optimizer_config"].items():
            got = oc.get(key)
            if not _optimizer_value_ok(key, got, value):
                problems.append(f"{label} optimizer_config.{key}={got!r} != {value!r}")
    if not is_finite_number(meta.get("base_lr")) \
            or abs(float(meta["base_lr"]) - want["base_lr"]) > 1e-12:
        problems.append(f"{label} base_lr={meta.get('base_lr')!r} != {want['base_lr']!r}")
    if meta.get("warmup") != want["warmup"]:
        problems.append(f"{label} warmup={meta.get('warmup')!r} != {want['warmup']!r}")
    return problems


def validate_checkpoint_metadata(info: dict, cfg: dict) -> list[str]:
    """Validate checkpoint metadata dict produced by runner from model.pt."""
    problems: list[str] = []
    if not isinstance(info, dict):
        return ["checkpoint metadata unavailable"]
    problems.extend(_optimizer_metadata_problems(info, cfg))
    if info.get("config") != MODEL_SPECS[EXPECTED_PHASE_VARIANT[cfg["phase_key"]]]["expected_config_subset"]:
        problems.append("checkpoint config != expected model config subset")
    # If live optimizer group summaries are present (checkpoint_info always
    # extracts them from real trainer checkpoints), validate them fail-closed.
    want_oc = expected_optimizer_metadata(cfg)["optimizer_config"]
    live_muon = info.get("live_muon_params")
    if live_muon is not None:
        if not isinstance(live_muon, dict):
            problems.append("checkpoint live_muon_params malformed")
        else:
            for key, want_key in (("muon_momentum", "muon_momentum"),
                                  ("muon_ns_steps", "muon_ns_steps"),
                                  ("muon_nesterov", "muon_nesterov"),
                                  ("muon_scale", "muon_scale"),
                                  ("weight_decay", "muon_wd")):
                got = live_muon.get(key)
                if not _optimizer_value_ok(want_key, got, want_oc[want_key]):
                    problems.append(
                        f"checkpoint live_muon_params.{key}={got!r} != {want_oc[want_key]!r}")
    live_adam = info.get("live_adamw_params")
    if live_adam is not None:
        if not isinstance(live_adam, dict):
            problems.append("checkpoint live_adamw_params malformed")
        else:
            for key in ("betas", "eps", "weight_decay"):
                got = live_adam.get(key)
                if not _optimizer_value_ok(key, got, want_oc[key]):
                    problems.append(
                        f"checkpoint live_adamw_params.{key}={got!r} != {want_oc[key]!r}")
    return problems


def validate_s2_checkpoint_meta(meta: object, cfg_from: dict,
                                checkpoint_bytes: int | None = None,
                                checkpoint_sha256: str | None = None) -> list[str]:
    """Fail-closed validation of the S2 126M checkpoint_meta.json handoff record."""
    problems: list[str] = []
    if not isinstance(meta, dict):
        return ["checkpoint_meta must be a JSON object"]
    if cfg_from.get("phase_key") not in ("s2_126m", "s2_126m_lr001"):
        problems.append(
            f"checkpoint_meta source phase {cfg_from.get('phase_key')!r} is not S2 126M")
    if meta.get("schema") != CHECKPOINT_META_SCHEMA:
        problems.append(f"checkpoint_meta schema={meta.get('schema')!r} != {CHECKPOINT_META_SCHEMA!r}")
    if meta.get("phase_key") != cfg_from.get("phase_key"):
        problems.append(
            f"checkpoint_meta phase_key={meta.get('phase_key')!r} != {cfg_from.get('phase_key')!r}")
    if meta.get("step") != ISO_TOKEN_STEPS:
        problems.append(f"checkpoint_meta step={meta.get('step')!r} != {ISO_TOKEN_STEPS}")
    if meta.get("seen") != ISO_TOKEN_TOKENS:
        problems.append(f"checkpoint_meta seen={meta.get('seen')!r} != {ISO_TOKEN_TOKENS}")
    if meta.get("params") != EXPECTED_PARAMS_126M:
        problems.append(f"checkpoint_meta params={meta.get('params')!r} != {EXPECTED_PARAMS_126M}")
    if meta.get("config") != MODEL_126M_CONFIG_SUBSET:
        problems.append("checkpoint_meta config != expected 126M config subset")
    problems.extend(_optimizer_metadata_problems(meta, cfg_from, "checkpoint_meta"))
    if checkpoint_bytes is not None:
        if meta.get("bytes") != checkpoint_bytes:
            problems.append(
                f"checkpoint_meta bytes={meta.get('bytes')!r} != file bytes {checkpoint_bytes}")
    else:
        if not isinstance(meta.get("bytes"), int) or isinstance(meta.get("bytes"), bool) \
                or meta.get("bytes") <= 0:
            problems.append("checkpoint_meta bytes missing/invalid")
    if not is_sha256_hex(meta.get("sha256")):
        problems.append("checkpoint_meta sha256 missing/invalid")
    elif checkpoint_sha256 is not None and meta.get("sha256") != checkpoint_sha256:
        problems.append("checkpoint_meta sha256 != checkpoint file sha256")
    if meta.get("batch_path_used") is not None and meta.get("batch_path_used") not in (
            "batch32xaccum8_nocheckpoint", "batch16xaccum16_nocheckpoint"):
        problems.append("checkpoint_meta batch_path_used invalid")
    return problems


def validate_s4_resume_checkpoint(info: dict, cfg: dict,
                                  meta: object) -> list[str]:
    """Strict S4 resume origin validation: checkpoint contents + S2 meta + sha binding."""
    problems: list[str] = []
    if not isinstance(info, dict):
        return ["resume checkpoint metadata unavailable"]
    pk = cfg["phase_key"]
    res = cfg.get("resume") or {}
    if pk not in S4_FROM_PHASE:
        return [f"{pk!r} is not an S4 resume phase"]
    from_phase = S4_FROM_PHASE[pk]
    if res.get("enabled") is not True:
        problems.append("S4 config resume.enabled is not true")
    if res.get("from_phase") != from_phase:
        problems.append(f"S4 resume.from_phase={res.get('from_phase')!r} != {from_phase!r}")
    if cfg.get("baseline_phase_key") != from_phase:
        problems.append(
            f"S4 baseline_phase_key={cfg.get('baseline_phase_key')!r} != {from_phase!r}")
    problems.extend(validate_checkpoint_metadata(info, cfg))
    if info.get("step") != ISO_TOKEN_STEPS:
        problems.append(f"resume checkpoint step {info.get('step')!r} != {ISO_TOKEN_STEPS}")
    if info.get("seen") != ISO_TOKEN_TOKENS:
        problems.append(f"resume checkpoint seen {info.get('seen')!r} != {ISO_TOKEN_TOKENS}")
    if info.get("total_steps") != ISO_TOKEN_STEPS:
        problems.append(
            f"resume checkpoint total_steps {info.get('total_steps')!r} != {ISO_TOKEN_STEPS}")
    for key in ("has_optimizer_state", "has_sampler_state",
                "has_scaler_state", "has_torch_rng"):
        if info.get(key) is not True:
            problems.append(f"resume checkpoint missing {key}")
    if not isinstance(info.get("live_muon_params"), dict):
        problems.append("resume checkpoint live muon optimizer state missing")
    if not isinstance(info.get("live_adamw_params"), dict):
        problems.append("resume checkpoint live adamw optimizer state missing")
    if not is_sha256_hex(info.get("sha256")):
        problems.append("resume checkpoint file sha256 missing/invalid")
    if not isinstance(meta, dict):
        problems.append(
            "S2 checkpoint_meta.json missing/invalid (checkpoint identity/sha binding required)")
        return problems
    # The matched S4 config shares the frozen 126M geometry and lr recipe with
    # its S2 source phase; validate the S2 meta against that source phase key.
    cfg_from = {**cfg, "phase_key": from_phase}
    meta_probs = validate_s2_checkpoint_meta(
        meta, cfg_from, checkpoint_bytes=info.get("bytes"),
        checkpoint_sha256=info.get("sha256"))
    problems.extend("resume: " + p for p in meta_probs)
    return list(dict.fromkeys(problems))


def validate_s4_continuation_checkpoint(info: dict, cfg: dict) -> list[str]:
    """Validate an intermediate S4 checkpoint (after the S2 19317 origin)."""
    problems: list[str] = []
    if not isinstance(info, dict):
        return ["S4 continuation checkpoint metadata unavailable"]
    if cfg["phase_key"] not in S4_FROM_PHASE:
        return [f"{cfg['phase_key']!r} is not an S4 phase"]
    problems.extend(validate_checkpoint_metadata(info, cfg))
    step = info.get("step")
    if isinstance(step, bool) or not isinstance(step, int) \
            or not (ISO_TOKEN_STEPS < step <= FULL_EPOCH_STEPS) \
            or step % CHECKPOINT_EVERY_STEPS != 0:
        problems.append(
            f"S4 intermediate checkpoint step {step!r} not a valid continuation step "
            f"(> {ISO_TOKEN_STEPS}, <= {FULL_EPOCH_STEPS}, multiple of {CHECKPOINT_EVERY_STEPS})")
    elif info.get("seen") != step * TOKENS_PER_STEP:
        problems.append(
            f"S4 intermediate checkpoint seen {info.get('seen')!r} != {step * TOKENS_PER_STEP}")
    if info.get("total_steps") != FULL_EPOCH_STEPS:
        problems.append(
            f"S4 intermediate checkpoint total_steps {info.get('total_steps')!r} != {FULL_EPOCH_STEPS}")
    for key in ("has_optimizer_state", "has_sampler_state",
                "has_scaler_state", "has_torch_rng"):
        if info.get(key) is not True:
            problems.append(f"S4 intermediate checkpoint missing {key}")
    if not isinstance(info.get("live_muon_params"), dict):
        problems.append("S4 intermediate checkpoint live muon optimizer state missing")
    if not isinstance(info.get("live_adamw_params"), dict):
        problems.append("S4 intermediate checkpoint live adamw optimizer state missing")
    return problems


def validate_run_result(result: object, cfg: dict) -> list[str]:
    """Validate one run.json produced by scale_protocol_runner.py."""
    problems: list[str] = []
    if not isinstance(result, dict):
        return ["run result must be an object"]
    pk = cfg["phase_key"]
    want = {
        "schema": "atomzero.scale_protocol.run.v1",
        "harness": EXPECTED_HARNESS,
        "phase_key": pk,
        "name": cfg["name"],
        "seed": cfg["seed"],
        "status": "VALID",
        "model_variant": EXPECTED_PHASE_VARIANT[pk],
        "expected_params": MODEL_SPECS[EXPECTED_PHASE_VARIANT[pk]]["expected_params"],
        "steps_completed": EXPECTED_PHASE_STEPS[pk],
        "tokens_seen": EXPECTED_PHASE_TOKENS[pk],
        "corpus_sha256": EXPECTED_CORPUS_SHA256,
        "eval_manifest_sha256": EXPECTED_EVAL_MANIFEST_SHA256,
        "muon_lr": EXPECTED_PHASE_MUON_LR[pk],
        "checkpoint_every_steps": CHECKPOINT_EVERY_STEPS,
    }
    for key, value in want.items():
        if result.get(key) != value:
            problems.append(f"run.{key}={result.get(key)!r} != {value!r}")
    if result.get("params") != MODEL_SPECS[EXPECTED_PHASE_VARIANT[pk]]["expected_params"]:
        problems.append("run params mismatch")
    if result.get("model_config") != MODEL_SPECS[EXPECTED_PHASE_VARIANT[pk]]["expected_config_subset"]:
        problems.append("run model_config mismatch")
    opt_probs = validate_checkpoint_metadata(result.get("checkpoint", {}), cfg)
    problems.extend(f"run: {p}" for p in opt_probs)
    if result.get("finite") is not True:
        problems.append("run finite flag is not true")
    if pk in S4_FROM_PHASE:
        rv = result.get("resume_validation")
        if not isinstance(rv, dict):
            problems.append("run.resume_validation missing")
        else:
            if rv.get("enabled") is not True:
                problems.append("run.resume_validation.enabled is not true")
            if rv.get("from_phase") != S4_FROM_PHASE[pk]:
                problems.append(
                    f"run.resume_validation.from_phase={rv.get('from_phase')!r} != "
                    f"{S4_FROM_PHASE[pk]!r}")
            if rv.get("start_step") != ISO_TOKEN_STEPS:
                problems.append(
                    f"run.resume_validation.start_step={rv.get('start_step')!r} != {ISO_TOKEN_STEPS}")
            if rv.get("start_seen") != ISO_TOKEN_TOKENS:
                problems.append(
                    f"run.resume_validation.start_seen={rv.get('start_seen')!r} != {ISO_TOKEN_TOKENS}")
            if not is_sha256_hex(rv.get("start_sha256")):
                problems.append("run.resume_validation.start_sha256 missing/invalid")
            if rv.get("final_step") != FULL_EPOCH_STEPS:
                problems.append(
                    f"run.resume_validation.final_step={rv.get('final_step')!r} != {FULL_EPOCH_STEPS}")
            if rv.get("final_seen") != FULL_EPOCH_TOKEN_POSITIONS:
                problems.append(
                    f"run.resume_validation.final_seen={rv.get('final_seen')!r} != "
                    f"{FULL_EPOCH_TOKEN_POSITIONS}")
            if not is_sha256_hex(rv.get("final_sha256")):
                problems.append("run.resume_validation.final_sha256 missing/invalid")
            ck = result.get("checkpoint") if isinstance(result.get("checkpoint"), dict) else {}
            cm = result.get("checkpoint_meta") if isinstance(result.get("checkpoint_meta"), dict) else {}
            final_shas = {v for v in (ck.get("sha256"), cm.get("sha256")) if isinstance(v, str)}
            if final_shas and rv.get("final_sha256") not in final_shas:
                problems.append("run.resume_validation.final_sha256 != final checkpoint sha256")
    return problems


def validate_eval_result(eval_obj: object, cfg: dict) -> list[str]:
    """Validate one eval.json produced by scale_protocol_eval.py."""
    problems: list[str] = []
    if not isinstance(eval_obj, dict):
        return ["eval result must be an object"]
    pk = cfg["phase_key"]
    if eval_obj.get("schema") != "atomzero.scale_protocol.eval.v1" \
            or eval_obj.get("harness") != EXPECTED_HARNESS \
            or eval_obj.get("phase_key") != pk:
        problems.append("eval schema/harness/phase_key mismatch")
    if eval_obj.get("eval_manifest_sha256") != EXPECTED_EVAL_MANIFEST_SHA256:
        problems.append("eval manifest sha256 mismatch")
    if eval_obj.get("corpus_sha256") != EXPECTED_CORPUS_SHA256:
        problems.append("eval corpus sha256 mismatch")
    if pk.startswith("s1_"):
        if eval_obj.get("mode") != "dev_tail64_only_non_gate" \
                or eval_obj.get("frozen_eval_slices_scored") is not False:
            problems.append("S1 eval mode must be non-gate dev_tail64_only")
        dev = eval_obj.get("dev_tail64") or {}
        if dev.get("metric") != "dev_tail64_nll" or not is_finite_number(dev.get("loss")):
            problems.append("S1 dev_tail64 loss missing/non-finite")
        if dev.get("windows") != 64 or dev.get("seq") != 512 \
                or dev.get("tokens") != 32768:
            problems.append("S1 dev_tail64 protocol mismatch")
        return problems
    if eval_obj.get("mode") != "frozen_scale_slices":
        problems.append("eval mode must be frozen_scale_slices")
    results = eval_obj.get("slice_results")
    if not isinstance(results, dict) or set(results) != set(ALL_EVAL_SLICES):
        problems.append("eval slice_results missing required slices")
        return problems
    losses = []
    for name in ALL_EVAL_SLICES:
        row = results.get(name)
        if not isinstance(row, dict):
            problems.append(f"slice {name} result malformed")
            continue
        if row.get("sha256") != EXPECTED_SLICE_SHA256[name] \
                or row.get("verified_sha256") != EXPECTED_SLICE_SHA256[name] \
                or row.get("verified") is not True:
            problems.append(f"slice {name} hash/verified mismatch")
        if row.get("bytes") != SLICE_BYTES or row.get("windows") != SLICE_WINDOWS \
                or row.get("seq") != SLICE_SEQ:
            problems.append(f"slice {name} size/protocol mismatch")
        if not is_finite_number(row.get("loss")) or float(row["loss"]) < 0.0:
            problems.append(f"slice {name} loss missing/non-finite")
        if not is_finite_number(row.get("bpb")):
            problems.append(f"slice {name} bpb non-finite")
        if name in FRESH_SLICES:
            losses.append(row.get("loss"))
    primary = eval_obj.get("primary_metric") or {}
    if primary.get("name") != "fresh_macro_nll" \
            or not is_finite_number(primary.get("loss")) \
            or len(losses) != len(FRESH_SLICES):
        problems.append("primary_metric fresh_macro_nll invalid")
    elif all(is_finite_number(x) for x in losses):
        want = sum(float(x) for x in losses) / len(FRESH_SLICES)
        if abs(float(primary["loss"]) - want) > 1e-9:
            problems.append("primary_metric fresh_macro_nll != mean of fresh slices")
    co = eval_obj.get("co_primary_metric") or {}
    if co.get("name") != "e0_nll" or not is_finite_number(co.get("loss")):
        problems.append("co_primary_metric e0_nll invalid")
    elif (results.get(E0_SLICE) or {}).get("loss") != co.get("loss"):
        problems.append("co_primary e0_nll does not match e0 slice result")
    if eval_obj.get("diagnostic_slices") != ["dev_fineweb"]:
        problems.append("diagnostic_slices mismatch")
    if eval_obj.get("no_tuning_on_frozen_eval") is not True:
        problems.append("no_tuning_on_frozen_eval flag missing")
    return problems
