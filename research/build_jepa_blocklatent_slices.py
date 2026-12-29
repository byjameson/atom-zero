"""Build and verify the frozen Round20 BlockLatent-JEPA fresh eval slice.

Round20 Stage 0 uses one fresh held-out FineWeb-Edu slice, ``dev_fineweb_r20``,
from the pinned ``byjameson/atom-zero-corpus-v6`` corpus:

* token range ``[1,500,000,000, 1,500,032,832)`` (32,832 tokens = 64 windows
  x 513 tokens, x=ids[:-1], y=ids[1:], token-mean CE/bpb);
* byte range ``3,000,000,000-3,000,065,663`` inclusive (65,664 bytes,
  uint16-le), SHA-256
  ``b05dfc9985e1b45e54226db3c0b346ccddbf953c4872f700be940f561c66f2fc``;
* integer-disjoint from the training shard ``[0, 500,000,000)`` (which also
  contains E0), from Round19 D0 ``dev_fineweb``
  ``[1,000,000,000, 1,000,032,832)``, from ``fresh_fineweb_far``
  ``[2,000,000,000, 2,000,032,832)`` and from every reserved slice in the
  frozen Round19 slice manifest (SHA-256
  ``54e9f4b06161969b32c038591fc7e0ae6e43d743258e8624a7c52143ec60b963``).

The Round19 manifest is read-only; this builder writes a new Round20 manifest
``research/jepa_round20_slices_manifest.json`` and never modifies Round19
files.  The frozen Round19 manifest supplies the verified corpus metadata and
reserved-slice pins; the new manifest freezes the new slice SHA/ranges plus a
self-contained copy of the reserved R19 ranges for fail-closed validation.

Usage:
  python research/build_jepa_blocklatent_slices.py \
    --out research/jepa_round20_slices_manifest.json
  python research/build_jepa_blocklatent_slices.py --verify-only
"""
from __future__ import annotations

import argparse
import hashlib
import json
import os
import struct
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
for _p in (str(ROOT), str(ROOT / "src")):
    if _p not in sys.path:
        sys.path.insert(0, _p)

from research import build_jepa_lm_slices as r19  # noqa: E402

SCHEMA = "atomzero.jepa_round20.slices.manifest.v1"
STATUS = "frozen"
DEFAULT_MANIFEST_PATH = ROOT / "research" / "jepa_round20_slices_manifest.json"
DEFAULT_R19_MANIFEST_PATH = (
    ROOT / "research" / "jepa_newdirection_slices_manifest.json")
R19_MANIFEST_SHA256 = (
    "54e9f4b06161969b32c038591fc7e0ae6e43d743258e8624a7c52143ec60b963"
)

# Reuse the pinned corpus/tokenizer/protocol constants from the Round19
# builder (read-only import; no Round19 file is modified).
CORPUS_URL = r19.CORPUS_URL
CORPUS_DATASET = r19.CORPUS_DATASET
FULL_BYTES = r19.FULL_BYTES
FULL_TOKENS = r19.FULL_TOKENS
FULL_SHA256 = r19.FULL_SHA256
VOCAB = r19.VOCAB
END_TOKEN_ID = r19.END_TOKEN_ID
DTYPE = r19.DTYPE
TRAIN_SHARD_BYTES = r19.TRAIN_SHARD_BYTES
TRAIN_SHARD_TOKENS = r19.TRAIN_SHARD_TOKENS
TRAIN_SHARD_SHA256 = r19.TRAIN_SHARD_SHA256
TRAIN_SHARD_LOCAL_PATH = r19.TRAIN_SHARD_LOCAL_PATH
TRAIN_SHARD_URL = r19.TRAIN_SHARD_URL
TRAIN_SHARD_RANGE = r19.TRAIN_SHARD_RANGE
TOKENIZER_DEFAULT_PATH = r19.TOKENIZER_DEFAULT_PATH
TOKENIZER_SHA256 = r19.TOKENIZER_SHA256
WINDOWS = r19.WINDOWS
SEQ = r19.SEQ
TOKENS_PER_SLICE = r19.TOKENS_PER_SLICE
BYTES_PER_SLICE = r19.BYTES_PER_SLICE
SOURCE_BLOCKS = r19.SOURCE_BLOCKS
SOURCE_ORDER = r19.SOURCE_ORDER
SOURCE_TOKEN_COUNTS = r19.SOURCE_TOKEN_COUNTS
fetch_range_bytes = r19.fetch_range_bytes
sha256_bytes = r19.sha256_bytes
sha256_file = r19.sha256_file
strict_json_loads = r19.strict_json_loads
FreezeError = r19.FreezeError
decode_uint16_le_ids = r19.decode_uint16_le_ids
_decode_prefix = r19._decode_prefix
find_tokenizer = r19.find_tokenizer
verify_tokenizer = r19.verify_tokenizer
check_local_shard = r19.check_local_shard
read_range_local = r19.read_range_local

SLICE_NAME = "dev_fineweb_r20"
SLICE_ROLE = "stage0_local_pilot_only"
SLICE_DOMAIN = "fineweb_edu"
SLICE_TOKEN_START = 1_500_000_000
SLICE_TOKEN_END_EXCLUSIVE = 1_500_032_832
SLICE_BYTE_START = 3_000_000_000
SLICE_BYTE_END_INCLUSIVE = 3_000_065_663
SLICE_BYTES = 65_664
SLICE_SHA256 = (
    "b05dfc9985e1b45e54226db3c0b346ccddbf953c4872f700be940f561c66f2fc"
)
SLICE_PREFIX_SHA256 = (
    "4ef99f087fc4b348786f818f1334ea8129ccf0dece5847905ffc659d5f75b1cc"
)
SLICE_DECODED_MIN_ID = 2
SLICE_DECODED_MAX_ID = 8187
SLICE_DECODED_PREFIX = (
    "drolase from Bifidobacterium longum BB536. Applied and environmental "
    "microbiology. 1995;61(7):2577-2582.\n- Gorissen L, De Vuyst L, Raes K, "
    "De Smet S, Leroy F. C"
)

# Frozen Round19 reserved slice pins (copied from the frozen R19 manifest;
# validated against the R19 manifest raw bytes at build/verify time).
R19_RESERVED_SLICES = {
    "dev_fineweb": {
        "role": "stage0_local_pilot_only",
        "domain": "fineweb_edu",
        "token_start": 1_000_000_000,
        "token_end_exclusive": 1_000_032_832,
        "byte_start": 2_000_000_000,
        "byte_end_inclusive": 2_000_065_663,
        "bytes": 65_664,
        "sha256": (
            "5a39fcd5042f94a67c6eae7ec7041793454ae9d1c7353be63dbb8a85cf75ca18"
        ),
    },
    "fresh_fineweb_far": {
        "role": "stage1_fresh_domain_suite",
        "domain": "fineweb_edu",
        "token_start": 2_000_000_000,
        "token_end_exclusive": 2_000_032_832,
        "byte_start": 4_000_000_000,
        "byte_end_inclusive": 4_000_065_663,
        "bytes": 65_664,
        "sha256": (
            "5a656ff5a99dd6eb03ba84ad8c5e195d0fcb1d2f37de505325e251901c9b69e5"
        ),
    },
    "fresh_wikitext": {
        "role": "stage1_fresh_domain_suite",
        "domain": "wikitext",
        "token_start": 3_857_655_081,
        "token_end_exclusive": 3_857_687_913,
        "byte_start": 7_715_310_162,
        "byte_end_inclusive": 7_715_375_825,
        "bytes": 65_664,
        "sha256": (
            "56267ae42574d63f89d2e6e2d72c48f511c3d3b17ff85924e1928ee4d4099941"
        ),
    },
    "fresh_code": {
        "role": "stage1_fresh_domain_suite",
        "domain": "code",
        "token_start": 4_445_402_910,
        "token_end_exclusive": 4_445_435_742,
        "byte_start": 8_890_805_820,
        "byte_end_inclusive": 8_890_871_483,
        "bytes": 65_664,
        "sha256": (
            "8803a2fe52c6f3e392660bc61d442c0de0efd614a677ca60090a3c0719aedfdd"
        ),
    },
    "fresh_math": {
        "role": "stage1_fresh_domain_suite",
        "domain": "math",
        "token_start": 5_185_404_244,
        "token_end_exclusive": 5_185_437_076,
        "byte_start": 10_370_808_488,
        "byte_end_inclusive": 10_370_874_151,
        "bytes": 65_664,
        "sha256": (
            "43d59a3d2fe0bc40830f6579cacb4a0832a04a142bc68c262b67d63f074af18d"
        ),
    },
    "fresh_smoltalk": {
        "role": "stage1_fresh_domain_suite",
        "domain": "smoltalk",
        "token_start": 5_484_863_513,
        "token_end_exclusive": 5_484_896_345,
        "byte_start": 10_969_727_026,
        "byte_end_inclusive": 10_969_792_689,
        "bytes": 65_664,
        "sha256": (
            "49690613a6b98fcbfb7c73210026081d7b25ed2f4f98bffbc0dbbee75c60e398"
        ),
    },
    "fresh_ultrachat": {
        "role": "stage1_fresh_domain_suite",
        "domain": "ultrachat",
        "token_start": 5_854_864_123,
        "token_end_exclusive": 5_854_896_955,
        "byte_start": 11_709_728_246,
        "byte_end_inclusive": 11_709_793_909,
        "bytes": 65_664,
        "sha256": (
            "b397e50dfcbef1ceab5b7947a68c16d2196cbc1de82d820f1f3702ddf5502e1a"
        ),
    },
}
R19_RESERVED_ORDER = (
    "dev_fineweb", "fresh_fineweb_far", "fresh_wikitext", "fresh_code",
    "fresh_math", "fresh_smoltalk", "fresh_ultrachat",
)


def now_utc() -> str:
    return time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())


def expected_r20_slice_entry() -> dict:
    return {
        "name": SLICE_NAME,
        "role": SLICE_ROLE,
        "domain": SLICE_DOMAIN,
        "token_start": SLICE_TOKEN_START,
        "token_end_exclusive": SLICE_TOKEN_END_EXCLUSIVE,
        "byte_start": SLICE_BYTE_START,
        "byte_end_inclusive": SLICE_BYTE_END_INCLUSIVE,
        "bytes": SLICE_BYTES,
        "sha256": SLICE_SHA256,
    }


def expected_reserved_r19_slices() -> list[dict]:
    out = []
    for name in R19_RESERVED_ORDER:
        entry = dict(R19_RESERVED_SLICES[name])
        entry["name"] = name
        out.append(entry)
    return out


def _load_r19_manifest(path: Path) -> tuple[dict, bytes]:
    path = Path(path)
    if not path.is_file():
        raise FreezeError(f"Round19 slice manifest missing: {path}")
    raw = path.read_bytes()
    sha = sha256_bytes(raw)
    if sha != R19_MANIFEST_SHA256:
        raise FreezeError(
            f"Round19 slice manifest sha256 {sha} != pinned "
            f"{R19_MANIFEST_SHA256}")
    try:
        manifest = strict_json_loads(raw, "r19_slices_manifest")
    except ValueError as exc:
        raise FreezeError(str(exc)) from exc
    problems = r19.validate_manifest(manifest, require_frozen=True)
    if problems:
        raise FreezeError(
            "Round19 slice manifest invalid: " + "; ".join(problems[:8]))
    return manifest, raw


def validate_r19_reference(r19_manifest: dict) -> list[str]:
    problems: list[str] = []
    if not isinstance(r19_manifest, dict):
        return ["r19 manifest is not an object"]
    slices = r19_manifest.get("slices")
    if not isinstance(slices, dict) or set(slices) != set(R19_RESERVED_ORDER):
        return ["r19 manifest slices mismatch"]
    for name in R19_RESERVED_ORDER:
        entry = slices.get(name)
        want = R19_RESERVED_SLICES[name]
        if not isinstance(entry, dict):
            problems.append(f"r19 slice {name} missing")
            continue
        for key, value in want.items():
            if entry.get(key) != value:
                problems.append(
                    f"r19 slice {name}.{key} {entry.get(key)!r} != {value!r}")
    return problems


def validate_r20_slice_ranges(entry: dict) -> list[str]:
    """Pure integer range/SHA checks for the single R20 slice entry."""
    problems: list[str] = []
    if not isinstance(entry, dict):
        return ["r20 slice entry is not an object"]
    nums = [entry.get(k) for k in (
        "token_start", "token_end_exclusive", "byte_start",
        "byte_end_inclusive", "bytes")]
    if not all(isinstance(v, int) and not isinstance(v, bool) for v in nums):
        return ["r20 slice range fields invalid"]
    t0, t1, b0, b1, size = nums
    if t0 != SLICE_TOKEN_START or t1 != SLICE_TOKEN_END_EXCLUSIVE:
        problems.append("r20 slice token range mismatch")
    if t1 - t0 != TOKENS_PER_SLICE:
        problems.append("r20 slice token span mismatch")
    if b0 != SLICE_BYTE_START or b1 != SLICE_BYTE_END_INCLUSIVE or \
            b0 != 2 * t0 or b1 != 2 * t1 - 1:
        problems.append("r20 slice byte range mismatch")
    if size != SLICE_BYTES or size != BYTES_PER_SLICE or \
            b1 - b0 + 1 != size:
        problems.append("r20 slice byte size mismatch")
    if entry.get("sha256") != SLICE_SHA256:
        problems.append("r20 slice sha256 mismatch")
    if entry.get("role") != SLICE_ROLE or entry.get("domain") != SLICE_DOMAIN:
        problems.append("r20 slice role/domain mismatch")
    if t0 < 0 or t1 > FULL_TOKENS or t0 >= t1:
        problems.append("r20 slice out of full corpus bounds")
    if t0 < TRAIN_SHARD_TOKENS:
        problems.append("r20 slice overlaps training shard [0,500M)")
    block = SOURCE_BLOCKS.get(SLICE_DOMAIN)
    if block is None or not (block[0] <= t0 and t1 <= block[1]):
        problems.append("r20 slice outside fineweb_edu source block")
    for name in R19_RESERVED_ORDER:
        r19_entry = R19_RESERVED_SLICES[name]
        s0 = r19_entry["token_start"]
        s1 = r19_entry["token_end_exclusive"]
        if t0 < s1 and s0 < t1:
            problems.append(f"r20 slice overlaps R19 slice {name}")
    # E0 is the last 64 windows of the 1GB shard inside [0, 500M).
    if not (t0 >= TRAIN_SHARD_TOKENS):
        problems.append("r20 slice overlaps E0/training shard")
    # Explicit named checks required by the prereg.
    for name in ("dev_fineweb", "fresh_fineweb_far"):
        e = R19_RESERVED_SLICES[name]
        if not (t1 <= e["token_start"] or e["token_end_exclusive"] <= t0):
            problems.append(f"r20 slice not disjoint from {name}")
    return problems


def validate_corpus_fields(corpus: dict) -> list[str]:
    problems: list[str] = []
    if not isinstance(corpus, dict):
        return ["corpus missing"]
    want = {
        "url": CORPUS_URL, "dataset": CORPUS_DATASET,
        "full_bytes": FULL_BYTES, "full_tokens": FULL_TOKENS,
        "full_sha256": FULL_SHA256, "dtype": DTYPE, "vocab": VOCAB,
        "end_token_id": END_TOKEN_ID,
    }
    for key, value in want.items():
        if corpus.get(key) != value:
            problems.append(f"corpus.{key} {corpus.get(key)!r} != {value!r}")
    shard = corpus.get("train_shard_1gb")
    if not isinstance(shard, dict):
        problems.append("corpus.train_shard_1gb missing")
    else:
        for key, value in {
                "bytes": TRAIN_SHARD_BYTES,
                "tokens": TRAIN_SHARD_TOKENS,
                "sha256": TRAIN_SHARD_SHA256,
                "local_path": TRAIN_SHARD_LOCAL_PATH,
                "download_url": TRAIN_SHARD_URL}.items():
            if shard.get(key) != value:
                problems.append(
                    f"corpus.train_shard_1gb.{key} mismatch")
    return problems


def validate_manifest(manifest: dict, *, require_frozen: bool = True) -> list[str]:
    """Fail-closed validation of the frozen Round20 slice manifest object."""
    problems: list[str] = []
    if not isinstance(manifest, dict):
        return ["manifest is not an object"]
    if manifest.get("schema") != SCHEMA:
        problems.append(f"schema {manifest.get('schema')!r} != {SCHEMA!r}")
    if require_frozen and manifest.get("status") != STATUS:
        problems.append(
            f"status {manifest.get('status')!r} != {STATUS!r} (unfrozen)")
    if not isinstance(manifest.get("created_utc"), str) or \
            not manifest.get("created_utc"):
        problems.append("created_utc missing")
    problems.extend(validate_corpus_fields(manifest.get("corpus")))
    # Copy of the pinned R19 manifest metadata (validated against R19 pins).
    r19_ref = manifest.get("r19_reference")
    if not isinstance(r19_ref, dict):
        problems.append("r19_reference missing")
    else:
        if r19_ref.get("path") != (
                "research/jepa_newdirection_slices_manifest.json"):
            problems.append("r19_reference.path mismatch")
        if r19_ref.get("sha256") != R19_MANIFEST_SHA256:
            problems.append("r19_reference.sha256 mismatch")
        reserved = r19_ref.get("reserved_slices")
        if reserved != expected_reserved_r19_slices():
            problems.append("r19_reference.reserved_slices mismatch")
    tokenizer = manifest.get("tokenizer")
    if not isinstance(tokenizer, dict):
        problems.append("tokenizer missing")
    else:
        if tokenizer.get("default_path") != TOKENIZER_DEFAULT_PATH:
            problems.append("tokenizer.default_path mismatch")
        if tokenizer.get("sha256") != TOKENIZER_SHA256:
            problems.append("tokenizer.sha256 mismatch")
        if tokenizer.get("vocab") != VOCAB:
            problems.append("tokenizer.vocab mismatch")
    protocol = manifest.get("protocol")
    if not isinstance(protocol, dict):
        problems.append("protocol missing")
    else:
        for key, value in (("windows", WINDOWS), ("seq", SEQ),
                           ("tokens_per_slice", TOKENS_PER_SLICE),
                           ("bytes_per_slice", BYTES_PER_SLICE)):
            if protocol.get(key) != value:
                problems.append(
                    f"protocol.{key} {protocol.get(key)!r} != {value!r}")
    cman = manifest.get("corpus_manifest")
    if not isinstance(cman, dict):
        problems.append("corpus_manifest missing")
    else:
        if cman.get("sha256") != r19.CORPUS_MANIFEST_SHA256:
            problems.append("corpus_manifest.sha256 mismatch")
        if cman.get("summed_tokens") != FULL_TOKENS:
            problems.append("corpus_manifest.summed_tokens mismatch")
        blocks, total = r19.derive_source_blocks(SOURCE_TOKEN_COUNTS)
        want_blocks = {k: list(v) for k, v in blocks.items()}
        if cman.get("source_blocks_token_ranges") != want_blocks:
            problems.append(
                "corpus_manifest.source_blocks_token_ranges mismatch")
        if total != FULL_TOKENS:
            problems.append("corpus_manifest source sum mismatch")
    slices = manifest.get("slices")
    if not isinstance(slices, dict):
        problems.append("slices missing")
        return problems
    if set(slices) != {SLICE_NAME}:
        problems.append(
            f"slice names mismatch: {sorted(slices)} != {[SLICE_NAME]}")
    entry = slices.get(SLICE_NAME)
    problems.extend(validate_r20_slice_ranges(entry))
    if isinstance(entry, dict):
        want = expected_r20_slice_entry()
        for key in ("name", "role", "domain", "token_start",
                    "token_end_exclusive", "byte_start",
                    "byte_end_inclusive", "bytes", "sha256"):
            if entry.get(key) != want[key]:
                problems.append(
                    f"slices.{SLICE_NAME}.{key} {entry.get(key)!r} != "
                    f"{want[key]!r}")
        if entry.get("verified") is not True:
            problems.append(f"slices.{SLICE_NAME}.verified is not true")
        if entry.get("source_block") != SLICE_DOMAIN:
            problems.append(f"slices.{SLICE_NAME}.source_block mismatch")
        if entry.get("decoded_min_id") != SLICE_DECODED_MIN_ID or \
                entry.get("decoded_max_id") != SLICE_DECODED_MAX_ID:
            problems.append(f"slices.{SLICE_NAME} decoded id bounds mismatch")
        if entry.get("prefix_sha256") != SLICE_PREFIX_SHA256:
            problems.append(f"slices.{SLICE_NAME}.prefix_sha256 mismatch")
    checks = manifest.get("overlap_checks")
    if not isinstance(checks, dict):
        problems.append("overlap_checks missing")
    else:
        for key in ("r20_slice_outside_training_shard",
                    "r20_slice_disjoint_from_r19_dev_fineweb",
                    "r20_slice_disjoint_from_r19_fresh_fineweb_far",
                    "r20_slice_disjoint_from_all_r19_reserved_slices",
                    "r20_slice_within_full_corpus",
                    "r20_slice_within_source_block"):
            if checks.get(key) is not True:
                problems.append(f"overlap_checks.{key} is not true")
        if checks.get("training_shard_tokens") != [0, TRAIN_SHARD_TOKENS]:
            problems.append("overlap_checks.training_shard_tokens mismatch")
    freeze = manifest.get("freeze_checks")
    if not isinstance(freeze, dict):
        problems.append("freeze_checks missing")
    else:
        for key in ("r19_manifest_sha256_match", "all_slices_fetched",
                    "all_slice_sha256_match", "tokenizer_sha256_match",
                    "ranges_verified"):
            if freeze.get(key) is not True:
                problems.append(f"freeze_checks.{key} is not true")
    return problems


def _slice_bytes_for(entry: dict, *, full_corpus: Path | None,
                     slice_cache: Path | None, opener=None,
                     timeout: float, attempts: int) -> bytes:
    if slice_cache is not None:
        cached = Path(slice_cache) / f"{SLICE_NAME}.bin"
        if cached.is_file():
            data = cached.read_bytes()
            if len(data) == entry["bytes"] and \
                    sha256_bytes(data) == entry["sha256"]:
                return data
            raise FreezeError(
                f"cached slice {cached} fails size/SHA verification")
    if full_corpus is not None:
        data = read_range_local(
            full_corpus, entry["byte_start"], entry["byte_end_inclusive"])
    else:
        data = fetch_range_bytes(
            CORPUS_URL, entry["byte_start"], entry["byte_end_inclusive"],
            timeout=timeout, attempts=attempts, opener=opener)
    if len(data) != entry["bytes"]:
        raise FreezeError(
            f"slice {SLICE_NAME}: got {len(data)} bytes != {entry['bytes']}")
    sha = sha256_bytes(data)
    if sha != entry["sha256"]:
        raise FreezeError(
            f"slice {SLICE_NAME}: sha256 {sha} != expected {entry['sha256']}")
    if slice_cache is not None:
        cache_dir = Path(slice_cache)
        cache_dir.mkdir(parents=True, exist_ok=True)
        tmp = cache_dir / f"{SLICE_NAME}.bin.tmp"
        tmp.write_bytes(data)
        os.replace(tmp, cache_dir / f"{SLICE_NAME}.bin")
    return data


def build_manifest(*, r19_manifest_path: Path | None = None,
                   tokenizer_path: Path | None = None,
                   full_corpus: Path | None = None,
                   slice_cache: Path | None = None,
                   opener=None, attempts: int = 3, timeout: float = 60.0
                   ) -> tuple[dict, dict]:
    r19_path = Path(r19_manifest_path or DEFAULT_R19_MANIFEST_PATH)
    r19_manifest, r19_raw = _load_r19_manifest(r19_path)
    r19_problems = validate_r19_reference(r19_manifest)
    if r19_problems:
        raise FreezeError(
            "Round19 reference manifest validation failed: "
            + "; ".join(r19_problems[:8]))
    tok_path = find_tokenizer(tokenizer_path)
    tok_report = verify_tokenizer(tok_path, required=True)
    entry = expected_r20_slice_entry()
    data = _slice_bytes_for(
        entry, full_corpus=full_corpus, slice_cache=slice_cache,
        opener=opener, timeout=timeout, attempts=attempts)
    sha = sha256_bytes(data)
    if sha != SLICE_SHA256:
        raise FreezeError(
            f"slice {SLICE_NAME} sha256 {sha} != {SLICE_SHA256}")
    ids = decode_uint16_le_ids(data)
    if len(ids) != TOKENS_PER_SLICE:
        raise FreezeError(
            f"slice {SLICE_NAME} token count {len(ids)} != {TOKENS_PER_SLICE}")
    min_id, max_id = min(ids), max(ids)
    if min_id < 0 or max_id >= VOCAB:
        raise FreezeError(
            f"slice {SLICE_NAME} token ids out of range: min={min_id} "
            f"max={max_id}")
    if min_id != SLICE_DECODED_MIN_ID or max_id != SLICE_DECODED_MAX_ID:
        raise FreezeError(
            f"slice {SLICE_NAME} decoded bounds {min_id}/{max_id} != "
            f"{SLICE_DECODED_MIN_ID}/{SLICE_DECODED_MAX_ID}")
    prefix_sha = sha256_bytes(data[:256])
    if prefix_sha != SLICE_PREFIX_SHA256:
        raise FreezeError(
            f"slice {SLICE_NAME} prefix sha256 {prefix_sha} != "
            f"{SLICE_PREFIX_SHA256}")
    decoded_prefix = _decode_prefix(tok_path, ids, max_chars=160)
    slice_entry = {
        **entry,
        "verified": True,
        "source_block": SLICE_DOMAIN,
        "decoded_min_id": int(min_id),
        "decoded_max_id": int(max_id),
        "decoded_prefix": decoded_prefix,
        "prefix_sha256": prefix_sha,
    }
    problems = validate_r20_slice_ranges(slice_entry)
    if problems:
        raise FreezeError(
            "slice range validation failed: " + "; ".join(problems))
    manifest = {
        "schema": SCHEMA,
        "status": STATUS,
        "created_utc": now_utc(),
        "design_proposal": {
            "path": "docs/JEPA_ROUND20_BLOCKLATENT_DESIGN_PROPOSAL.md",
            "branch": "research/jepa-round20-blocklatent",
            "base_commit": (
                "9d6b2fde6b755a630f082eeaea6748fef6977f05"),
            "section": "fresh_eval_slice",
        },
        "r19_reference": {
            "path": "research/jepa_newdirection_slices_manifest.json",
            "sha256": sha256_bytes(r19_raw),
            "reserved_slices": expected_reserved_r19_slices(),
        },
        "corpus": r19_manifest["corpus"],
        "corpus_manifest": r19_manifest["corpus_manifest"],
        "tokenizer": r19_manifest["tokenizer"],
        "protocol": r19_manifest["protocol"],
        "slices": {SLICE_NAME: slice_entry},
        "overlap_checks": {
            "training_shard_tokens": [0, TRAIN_SHARD_TOKENS],
            "e0_window_source": (
                "last 64 windows of shard 1 inside [0, 500,000,000)"),
            "r20_slice_outside_training_shard": True,
            "r20_slice_disjoint_from_r19_dev_fineweb": True,
            "r20_slice_disjoint_from_r19_fresh_fineweb_far": True,
            "r20_slice_disjoint_from_all_r19_reserved_slices": True,
            "r20_slice_within_full_corpus": True,
            "r20_slice_within_source_block": True,
            "verified_by": "integer token-range checks + SHA-256 pins",
        },
        "freeze_checks": {
            "r19_manifest_sha256_match": True,
            "all_slices_fetched": True,
            "all_slice_sha256_match": True,
            "tokenizer_sha256_match": True,
            "ranges_verified": True,
        },
    }
    problems = validate_manifest(manifest, require_frozen=True)
    if problems:
        raise FreezeError(
            "built manifest failed validation: " + "; ".join(problems))
    report = {
        "ok": True,
        "manifest_sha256": sha256_bytes(
            (json.dumps(manifest, ensure_ascii=True, indent=2,
                        sort_keys=True) + "\n").encode("utf-8")),
        "status": STATUS,
        "r19_manifest_sha256": sha256_bytes(r19_raw),
        "slices": {
            SLICE_NAME: {
                "token_start": slice_entry["token_start"],
                "token_end_exclusive": slice_entry["token_end_exclusive"],
                "byte_start": slice_entry["byte_start"],
                "byte_end_inclusive": slice_entry["byte_end_inclusive"],
                "bytes": slice_entry["bytes"],
                "sha256": slice_entry["sha256"],
            }
        },
        "tokenizer": tok_report,
        "blockers": [],
    }
    return manifest, report


def _atomic_write_json(path: Path, obj: dict) -> None:
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_suffix(path.suffix + ".tmp")
    data = json.dumps(obj, ensure_ascii=True, indent=2,
                      sort_keys=True) + "\n"
    tmp.write_text(data, encoding="utf-8", newline="\n")
    os.replace(tmp, path)


def verify_existing_manifest(path: Path | None = None, *,
                             expected_sha256: str | None = None,
                             r19_manifest_path: Path | None = None,
                             verify_live: bool = False,
                             tokenizer_path: str | Path | None = None,
                             opener=None, attempts: int = 3,
                             timeout: float = 60.0) -> dict:
    path = Path(path or DEFAULT_MANIFEST_PATH)
    report: dict = {"ok": False, "manifest_path": str(path), "blockers": []}
    try:
        raw = path.read_bytes()
    except OSError as exc:
        report["blockers"].append(f"manifest unreadable: {exc}")
        return report
    file_sha = sha256_bytes(raw)
    report["manifest_sha256"] = file_sha
    if expected_sha256 is not None and file_sha != expected_sha256:
        report["blockers"].append(
            f"manifest file sha256 {file_sha} != expected {expected_sha256}")
    try:
        manifest = strict_json_loads(raw, "r20_slices_manifest")
    except ValueError as exc:
        report["blockers"].append(str(exc))
        return report
    report["blockers"].extend(validate_manifest(manifest, require_frozen=True))
    try:
        r19_manifest, _ = _load_r19_manifest(
            Path(r19_manifest_path or DEFAULT_R19_MANIFEST_PATH))
        report["blockers"].extend(validate_r19_reference(r19_manifest))
    except FreezeError as exc:
        report["blockers"].append(str(exc))
    if verify_live:
        try:
            manifest2, live_report = build_manifest(
                r19_manifest_path=r19_manifest_path,
                tokenizer_path=find_tokenizer(tokenizer_path),
                opener=opener, attempts=attempts, timeout=timeout)
            entry1 = manifest["slices"][SLICE_NAME]
            entry2 = manifest2["slices"][SLICE_NAME]
            for key in ("token_start", "token_end_exclusive", "byte_start",
                        "byte_end_inclusive", "bytes", "sha256"):
                if entry1.get(key) != entry2.get(key):
                    report["blockers"].append(
                        f"live mismatch slices.{SLICE_NAME}.{key}")
            report["live"] = live_report
        except FreezeError as exc:
            report["blockers"].append(f"live verification failed: {exc}")
    report["ok"] = not report["blockers"]
    return report


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--out", default=str(DEFAULT_MANIFEST_PATH))
    ap.add_argument("--r19-manifest", default=str(DEFAULT_R19_MANIFEST_PATH))
    ap.add_argument("--tokenizer", default="")
    ap.add_argument("--full-corpus", default="")
    ap.add_argument("--slice-cache", default="")
    ap.add_argument("--verify-only", action="store_true")
    ap.add_argument("--verify-live", action="store_true")
    ap.add_argument("--expected-sha256", default="")
    ap.add_argument("--report", default="")
    args = ap.parse_args(argv)
    report_path = Path(args.report) if args.report else None
    if args.verify_only:
        report = verify_existing_manifest(
            Path(args.out), expected_sha256=args.expected_sha256 or None,
            r19_manifest_path=Path(args.r19_manifest),
            verify_live=args.verify_live,
            tokenizer_path=Path(args.tokenizer) if args.tokenizer else None)
    else:
        try:
            manifest, report = build_manifest(
                r19_manifest_path=Path(args.r19_manifest),
                tokenizer_path=(Path(args.tokenizer)
                                if args.tokenizer else None),
                full_corpus=Path(args.full_corpus) if args.full_corpus else None,
                slice_cache=Path(args.slice_cache) if args.slice_cache else None)
        except FreezeError as exc:
            report = {
                "ok": False,
                "status": "UNFROZEN_BLOCKED",
                "blockers": [str(exc)],
                "note": ("manifest was not written/frozen; no fake slices "
                         "or hashes were created"),
            }
            out = report_path or Path(args.out)
            if report_path:
                _atomic_write_json(out, report)
            print(json.dumps(report, ensure_ascii=True, indent=2,
                             sort_keys=True))
            return 2
        _atomic_write_json(Path(args.out), manifest)
        report["written"] = str(Path(args.out))
    if report_path:
        _atomic_write_json(report_path, report)
    print(json.dumps(report, ensure_ascii=True, indent=2, sort_keys=True))
    return 0 if report.get("ok") else 2


if __name__ == "__main__":
    raise SystemExit(main())
