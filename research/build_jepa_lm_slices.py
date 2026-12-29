"""Build and verify the frozen Round19 fresh evaluation slice manifest.

Regenerates/verifies the seven fixed evaluation slices (D0 dev slice +
six Stage 1 fresh-domain slices) from pinned ranges of the public
``byjameson/atom-zero-corpus-v6`` ``tokens.bin`` file:

* fetches the public corpus ``manifest.json`` (pinned SHA-256) and derives
  sequential source token block ranges from the source order of
  ``research/make_corpus_v5.py`` (verified against the design preview);
* computes every slice's byte range from its token range, verifies it lies
  inside its source block and outside the training shard [0, 500M tokens),
  and verifies all slices are pairwise disjoint;
* fetches each 65,664-byte slice by HTTP Range (or reads it from a local full
  corpus file / slice cache) and verifies the exact SHA-256 against the
  design preview/expected pins and that all uint16 token ids are in [0, 8192);
* verifies the tokenizer SHA-256 when the tokenizer file is available;
* checks the local 1 GB training shard ``data/corpus_v6_shard_1gb.bin``: if
  missing it reports the download URL/size instead of blocking the manifest
  build; if present with a wrong size/SHA it fails closed.

Network failure or any SHA/range mismatch leaves the manifest unfrozen and
returns a nonzero exit code with an exact blocker report; no binary slices are
committed (the manifest + range fetch is sufficient, cached under the eval
slice directory at run time).

Usage:
  python research/build_jepa_lm_slices.py \
    --tokenizer <path/to/chat_en_bpe8k.json> \
    --out research/jepa_newdirection_slices_manifest.json
  python research/build_jepa_lm_slices.py --verify-only
"""
from __future__ import annotations

import argparse
import hashlib
import io
import json
import os
import struct
import subprocess
import sys
import time
import urllib.error
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]

SCHEMA = "atomzero.jepa_newdirection.slices.manifest.v1"
STATUS = "frozen"
PREVIEW_SCHEMA = "atomzero.jepa_newdirection.slices.preview.v1"
DEFAULT_MANIFEST_PATH = ROOT / "research" / "jepa_newdirection_slices_manifest.json"
DEFAULT_PREVIEW_PATH = ROOT / "research" / "jepa_newdirection_slices_preview.json"

CORPUS_URL = (
    "https://huggingface.co/datasets/byjameson/atom-zero-corpus-v6/"
    "resolve/main/tokens.bin"
)
CORPUS_MANIFEST_URL = (
    "https://huggingface.co/datasets/byjameson/atom-zero-corpus-v6/"
    "resolve/main/manifest.json"
)
CORPUS_DATASET = "byjameson/atom-zero-corpus-v6"
FULL_BYTES = 12_000_007_500
FULL_TOKENS = 6_000_003_750
FULL_SHA256 = "76503c41d1481f5419a36ad4f1fbc4d6c9bd8f01f2a592bd61750b2a55bb7b0e"
CORPUS_MANIFEST_SHA256 = (
    "f22bae909a42265b74abca7b7b556904bb90dbfd0df1079ce733fb9e218881ce"
)
VOCAB = 8192
END_TOKEN_ID = 2
DTYPE = "uint16-le"

TRAIN_SHARD_BYTES = 1_000_000_000
TRAIN_SHARD_TOKENS = 500_000_000
TRAIN_SHARD_SHA256 = (
    "ee24177e0309033c7b5e0231e92bee9bf7b40b7ed155cbfa2453a205e70e428e"
)
TRAIN_SHARD_LOCAL_PATH = "data/corpus_v6_shard_1gb.bin"
TRAIN_SHARD_URL = CORPUS_URL
TRAIN_SHARD_RANGE = "bytes=0-999999999"

TOKENIZER_DEFAULT_PATH = "data/chat_en_bpe8k.json"
TOKENIZER_SHA256 = (
    "158f9fc22d37f895f98042cd721dd7bd83a35fbe9f17f426da28569be1ff2339"
)

WINDOWS = 64
SEQ = 512
TOKENS_PER_SLICE = WINDOWS * (SEQ + 1)  # 32,832
BYTES_PER_SLICE = TOKENS_PER_SLICE * 2  # 65,664

SOURCE_ORDER = (
    "fineweb_edu", "wikitext", "code", "math", "smoltalk", "ultrachat",
    "dolly",
)
SOURCE_TOKEN_COUNTS = {
    "fineweb_edu": 3_807_655_081,
    "wikitext": 137_747_829,
    "code": 1_200_001_334,
    "math": 89_459_269,
    "smoltalk": 500_000_610,
    "ultrachat": 262_027_326,
    "dolly": 3_112_301,
}
SOURCE_BLOCKS = {
    "fineweb_edu": (0, 3_807_655_081),
    "wikitext": (3_807_655_081, 3_945_402_910),
    "code": (3_945_402_910, 5_145_404_244),
    "math": (5_145_404_244, 5_234_863_513),
    "smoltalk": (5_234_863_513, 5_734_864_123),
    "ultrachat": (5_734_864_123, 5_996_891_449),
    "dolly": (5_996_891_449, 6_000_003_750),
}

# Frozen slice definitions (from the design proposal Section 5.4 / preview).
SLICE_SPECS = {
    "dev_fineweb": {
        "role": "stage0_local_pilot_only",
        "domain": "fineweb_edu",
        "token_start": 1_000_000_000,
        "sha256": (
            "5a39fcd5042f94a67c6eae7ec7041793454ae9d1c7353be63dbb8a85cf75ca18"
        ),
    },
    "fresh_fineweb_far": {
        "role": "stage1_fresh_domain_suite",
        "domain": "fineweb_edu",
        "token_start": 2_000_000_000,
        "sha256": (
            "5a656ff5a99dd6eb03ba84ad8c5e195d0fcb1d2f37de505325e251901c9b69e5"
        ),
    },
    "fresh_wikitext": {
        "role": "stage1_fresh_domain_suite",
        "domain": "wikitext",
        "token_start": 3_857_655_081,
        "sha256": (
            "56267ae42574d63f89d2e6e2d72c48f511c3d3b17ff85924e1928ee4d4099941"
        ),
    },
    "fresh_code": {
        "role": "stage1_fresh_domain_suite",
        "domain": "code",
        "token_start": 4_445_402_910,
        "sha256": (
            "8803a2fe52c6f3e392660bc61d442c0de0efd614a677ca60090a3c0719aedfdd"
        ),
    },
    "fresh_math": {
        "role": "stage1_fresh_domain_suite",
        "domain": "math",
        "token_start": 5_185_404_244,
        "sha256": (
            "43d59a3d2fe0bc40830f6579cacb4a0832a04a142bc68c262b67d63f074af18d"
        ),
    },
    "fresh_smoltalk": {
        "role": "stage1_fresh_domain_suite",
        "domain": "smoltalk",
        "token_start": 5_484_863_513,
        "sha256": (
            "49690613a6b98fcbfb7c73210026081d7b25ed2f4f98bffbc0dbbee75c60e398"
        ),
    },
    "fresh_ultrachat": {
        "role": "stage1_fresh_domain_suite",
        "domain": "ultrachat",
        "token_start": 5_854_864_123,
        "sha256": (
            "b397e50dfcbef1ceab5b7947a68c16d2196cbc1de82d820f1f3702ddf5502e1a"
        ),
    },
}
SLICE_ORDER = (
    "dev_fineweb", "fresh_fineweb_far", "fresh_wikitext", "fresh_code",
    "fresh_math", "fresh_smoltalk", "fresh_ultrachat",
)
STAGE1_FRESH_SLICES = tuple(
    name for name in SLICE_ORDER if name != "dev_fineweb")
FRESH_DOMAINS = tuple(
    SLICE_SPECS[name]["domain"] for name in STAGE1_FRESH_SLICES)


class FreezeError(RuntimeError):
    """Fail-closed manifest freeze/verification error with exact blocker."""


def now_utc() -> str:
    return time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())


def sha256_bytes(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with Path(path).open("rb") as fh:
        for block in iter(lambda: fh.read(1 << 20), b""):
            h.update(block)
    return h.hexdigest()


def _reject_duplicate_keys(pairs):
    out = {}
    for key, value in pairs:
        if key in out:
            raise ValueError(f"duplicate JSON key: {key!r}")
        out[key] = value
    return out


def _reject_constant(token):
    raise ValueError(f"non-finite JSON constant: {token}")


def strict_json_loads(data, label: str = "json"):
    if isinstance(data, (bytes, bytearray)):
        try:
            text = bytes(data).decode("utf-8")
        except UnicodeDecodeError as exc:
            raise ValueError(f"{label}: invalid UTF-8: {exc}") from exc
    elif isinstance(data, str):
        text = data
    else:
        raise ValueError(f"{label}: expected str or bytes")
    try:
        return json.loads(
            text, object_pairs_hook=_reject_duplicate_keys,
            parse_constant=_reject_constant)
    except ValueError as exc:
        raise ValueError(f"{label}: invalid JSON: {exc}") from exc


def load_json_strict(path: Path, label: str | None = None):
    path = Path(path)
    label = label or str(path)
    try:
        raw = path.read_bytes()
    except OSError as exc:
        raise ValueError(f"{label}: cannot read file: {exc}") from exc
    return strict_json_loads(raw, label)


def expected_slice_entry(name: str) -> dict:
    spec = SLICE_SPECS[name]
    token_start = int(spec["token_start"])
    token_end = token_start + TOKENS_PER_SLICE
    byte_start = 2 * token_start
    byte_end = byte_start + BYTES_PER_SLICE - 1
    return {
        "name": name,
        "role": spec["role"],
        "domain": spec["domain"],
        "token_start": token_start,
        "token_end_exclusive": token_end,
        "byte_start": byte_start,
        "byte_end_inclusive": byte_end,
        "bytes": BYTES_PER_SLICE,
        "sha256": spec["sha256"],
    }


def derive_source_blocks(source_counts: dict) -> tuple[dict, int]:
    """Sequential source token blocks in make_corpus_v5.py source order."""
    if not isinstance(source_counts, dict):
        raise ValueError("source_counts must be an object")
    if set(source_counts) != set(SOURCE_ORDER):
        raise ValueError(
            "source keys mismatch: got "
            f"{sorted(source_counts)} expected {sorted(SOURCE_ORDER)}")
    blocks = {}
    total = 0
    for source in SOURCE_ORDER:
        count = source_counts[source]
        if isinstance(count, bool) or not isinstance(count, int) or count < 0:
            raise ValueError(f"source {source} token count invalid: {count!r}")
        blocks[source] = [total, total + count]
        total += count
    return blocks, total


def validate_preview(preview: dict) -> list[str]:
    problems: list[str] = []
    if not isinstance(preview, dict):
        return ["preview is not an object"]
    if preview.get("schema") != PREVIEW_SCHEMA:
        problems.append(f"preview schema {preview.get('schema')!r} mismatch")
    corpus = preview.get("corpus")
    if not isinstance(corpus, dict):
        problems.append("preview corpus missing")
        return problems
    if corpus.get("url") != CORPUS_URL:
        problems.append("preview corpus url mismatch")
    if corpus.get("full_bytes") != FULL_BYTES:
        problems.append("preview full_bytes mismatch")
    if corpus.get("full_tokens") != FULL_TOKENS:
        problems.append("preview full_tokens mismatch")
    if corpus.get("full_sha256") != FULL_SHA256:
        problems.append("preview full_sha256 mismatch")
    if corpus.get("vocab") != VOCAB:
        problems.append("preview vocab mismatch")
    if corpus.get("dtype") != DTYPE:
        problems.append("preview dtype mismatch")
    if corpus.get("end_token_id") != END_TOKEN_ID:
        problems.append("preview end_token_id mismatch")
    shard = corpus.get("train_shard_1gb")
    if not isinstance(shard, dict):
        problems.append("preview train_shard_1gb missing")
    else:
        if shard.get("bytes") != TRAIN_SHARD_BYTES:
            problems.append("preview shard bytes mismatch")
        if shard.get("tokens") != TRAIN_SHARD_TOKENS:
            problems.append("preview shard tokens mismatch")
        if shard.get("sha256") != TRAIN_SHARD_SHA256:
            problems.append("preview shard sha256 mismatch")
    blocks = corpus.get("source_blocks_token_ranges")
    expected_blocks = {k: list(v) for k, v in SOURCE_BLOCKS.items()}
    if blocks != expected_blocks:
        problems.append("preview source block token ranges mismatch")
    protocol = preview.get("protocol")
    if not isinstance(protocol, dict):
        problems.append("preview protocol missing")
    else:
        if protocol.get("windows") != WINDOWS:
            problems.append("preview windows mismatch")
        if protocol.get("seq") != SEQ:
            problems.append("preview seq mismatch")
        if protocol.get("tokens_per_slice") != TOKENS_PER_SLICE:
            problems.append("preview tokens_per_slice mismatch")
        if protocol.get("bytes_per_slice") != BYTES_PER_SLICE:
            problems.append("preview bytes_per_slice mismatch")
    slices = preview.get("slices")
    if not isinstance(slices, dict):
        problems.append("preview slices missing")
        return problems
    if set(slices) != set(SLICE_ORDER):
        problems.append(
            f"preview slice names mismatch: {sorted(slices)}")
    for name in SLICE_ORDER:
        entry = slices.get(name)
        if not isinstance(entry, dict):
            problems.append(f"preview slice {name} missing")
            continue
        want = expected_slice_entry(name)
        for key in ("role", "domain", "token_start",
                    "token_end_exclusive", "byte_start",
                    "byte_end_inclusive", "bytes", "sha256"):
            if entry.get(key) != want[key]:
                problems.append(
                    f"preview slice {name}.{key} "
                    f"{entry.get(key)!r} != {want[key]!r}")
    return problems


def parse_public_corpus_manifest(raw: bytes) -> dict:
    """Validate the pinned public corpus manifest and return its fields."""
    if not isinstance(raw, (bytes, bytearray)):
        raise FreezeError("corpus manifest fetch returned non-bytes")
    sha = sha256_bytes(bytes(raw))
    if sha != CORPUS_MANIFEST_SHA256:
        raise FreezeError(
            f"corpus manifest sha256 {sha} != pinned "
            f"{CORPUS_MANIFEST_SHA256}")
    try:
        obj = strict_json_loads(raw, "corpus_manifest.json")
    except ValueError as exc:
        raise FreezeError(str(exc)) from exc
    checks = [
        ("bytes", FULL_BYTES), ("tokens", FULL_TOKENS),
        ("sha256", FULL_SHA256), ("vocab", VOCAB), ("dtype", DTYPE),
        ("end_token", END_TOKEN_ID),
    ]
    for key, want in checks:
        if obj.get(key) != want:
            raise FreezeError(
                f"corpus manifest {key}={obj.get(key)!r} != pinned {want!r}")
    sources = obj.get("sources")
    if not isinstance(sources, dict) or set(sources) != set(SOURCE_ORDER):
        raise FreezeError("corpus manifest sources keys mismatch")
    counts = {}
    for source in SOURCE_ORDER:
        entry = sources[source]
        if not isinstance(entry, dict):
            raise FreezeError(f"corpus manifest source {source} malformed")
        count = entry.get("tokens")
        if count != SOURCE_TOKEN_COUNTS[source]:
            raise FreezeError(
                f"corpus manifest source {source} tokens {count!r} != "
                f"pinned {SOURCE_TOKEN_COUNTS[source]}")
        counts[source] = int(count)
    blocks, total = derive_source_blocks(counts)
    if total != FULL_TOKENS:
        raise FreezeError(
            f"source token sum {total} != full tokens {FULL_TOKENS}")
    expected_blocks = {k: list(v) for k, v in SOURCE_BLOCKS.items()}
    if blocks != expected_blocks:
        raise FreezeError("derived source blocks differ from pinned ranges")
    if obj.get("tokenizer") != "chat_en_bpe8k.json":
        raise FreezeError("corpus manifest tokenizer mismatch")
    return {
        "schema": obj.get("schema"),
        "sha256": sha,
        "finalized_at": obj.get("finalized_at"),
        "source_counts": counts,
        "source_blocks": blocks,
        "summed_tokens": total,
    }


def _default_urlopen(request, timeout=60):
    return urllib.request.urlopen(request, timeout=timeout)


def http_get_bytes(url: str, *, timeout: float = 60.0, attempts: int = 3,
                   opener=None, headers: dict | None = None) -> bytes:
    opener = opener or _default_urlopen
    last_err: Exception | None = None
    for attempt in range(1, attempts + 1):
        try:
            req = urllib.request.Request(
                url, headers={"User-Agent": "atomzero-jepa-round19/1",
                              **(headers or {})})
            with opener(req, timeout=timeout) as resp:
                data = resp.read()
                status = getattr(resp, "status", None) or resp.getcode()
            if status not in (200, 206):
                raise IOError(f"HTTP status {status}")
            return data
        except Exception as exc:  # noqa: BLE001
            last_err = exc
            if attempt < attempts:
                time.sleep(min(2 * attempt, 8))
    raise FreezeError(f"fetch failed for {url}: {last_err!r}")


def fetch_range_bytes(url: str, start: int, end_inclusive: int, *,
                      timeout: float = 60.0, attempts: int = 3,
                      opener=None) -> bytes:
    """Fetch an inclusive HTTP byte range and verify exact length/status."""
    if start < 0 or end_inclusive < start:
        raise FreezeError(f"invalid byte range {start}-{end_inclusive}")
    want = end_inclusive - start + 1
    last_err: Exception | None = None
    opener = opener or _default_urlopen
    for attempt in range(1, attempts + 1):
        try:
            req = urllib.request.Request(
                url,
                headers={
                    "User-Agent": "atomzero-jepa-round19/1",
                    "Range": f"bytes={start}-{end_inclusive}",
                },
            )
            with opener(req, timeout=timeout) as resp:
                data = resp.read()
                status = getattr(resp, "status", None) or resp.getcode()
            if status != 206:
                raise IOError(
                    f"range {start}-{end_inclusive}: HTTP status {status}, "
                    "expected 206 Partial Content")
            if len(data) != want:
                raise IOError(
                    f"range {start}-{end_inclusive}: got {len(data)} bytes, "
                    f"want {want}")
            return data
        except Exception as exc:  # noqa: BLE001
            last_err = exc
            if attempt < attempts:
                time.sleep(min(2 * attempt, 8))
    raise FreezeError(
        f"range fetch failed for {url} bytes={start}-{end_inclusive}: "
        f"{last_err!r}")


def read_range_local(path: Path, start: int, end_inclusive: int) -> bytes:
    path = Path(path)
    if not path.is_file():
        raise FreezeError(f"local full corpus missing: {path}")
    size = path.stat().st_size
    if size != FULL_BYTES:
        raise FreezeError(
            f"local full corpus size {size} != pinned {FULL_BYTES}")
    want = end_inclusive - start + 1
    with path.open("rb") as fh:
        fh.seek(start)
        data = fh.read(want)
    if len(data) != want:
        raise FreezeError(
            f"local full corpus short read at {start}: {len(data)} != {want}")
    return data


def decode_uint16_le_ids(data: bytes) -> list[int]:
    if len(data) % 2:
        raise FreezeError(f"slice byte length {len(data)} not even")
    return list(struct.unpack(f"<{len(data) // 2}H", data))


def _decode_prefix(tokenizer_path: Path | None, ids: list[int],
                   max_chars: int = 160) -> str | None:
    if tokenizer_path is None:
        return None
    try:
        from tokenizers import Tokenizer
        tok = Tokenizer.from_file(str(tokenizer_path))
        text = tok.decode(ids[:256], skip_special_tokens=False)
        return text[:max_chars]
    except Exception:  # noqa: BLE001 - prefix is diagnostic only
        return None


def _git_main_repo_root(root: Path) -> Path | None:
    """Resolve the main repo root from a linked worktree via git common dir."""
    try:
        res = subprocess.run(
            ["git", "-C", str(root), "rev-parse", "--git-common-dir"],
            capture_output=True, text=True, encoding="utf-8",
            errors="replace", timeout=30)
    except Exception:  # noqa: BLE001 - tokenizer lookup is best-effort
        return None
    if res.returncode != 0:
        return None
    raw = (res.stdout or "").strip()
    if not raw:
        return None
    common = Path(raw)
    if not common.is_absolute():
        common = (Path(root) / common).resolve()
    if common.name == ".git":
        return common.parent
    return None


def find_tokenizer(explicit: str | Path | None = None) -> Path | None:
    candidates = []
    if explicit:
        candidates.append(Path(explicit))
    candidates.append(ROOT / TOKENIZER_DEFAULT_PATH)
    # Linked worktrees keep data/ only in the main repo's ignored data dir;
    # resolve it from git's common dir (fallback to sibling layout).
    main_root = _git_main_repo_root(ROOT)
    if main_root is not None:
        candidates.append(main_root / TOKENIZER_DEFAULT_PATH)
    candidates.append(
        ROOT.parent / "atom-zero-clean" / TOKENIZER_DEFAULT_PATH)
    for candidate in candidates:
        if candidate.is_file():
            return candidate
    return None


def verify_tokenizer(path: Path, required: bool = True) -> dict:
    if path is None or not Path(path).is_file():
        if required:
            raise FreezeError(
                "tokenizer file not found (expected "
                f"{TOKENIZER_DEFAULT_PATH} SHA {TOKENIZER_SHA256}); pass "
                "--tokenizer PATH")
        return {"present": False, "path": str(path) if path else None,
                "expected_sha256": TOKENIZER_SHA256,
                "download_note": "data/chat_en_bpe8k.json"}
    path = Path(path)
    sha = sha256_file(path)
    if sha != TOKENIZER_SHA256:
        raise FreezeError(
            f"tokenizer sha256 {sha} != pinned {TOKENIZER_SHA256} "
            f"for {path}")
    return {
        "present": True, "path": str(path), "bytes": path.stat().st_size,
        "sha256": sha, "sha256_match": True,
    }


def check_local_shard(path: str | Path | None = None) -> dict:
    """Check local 1 GB training shard; missing reports URL/size (no raise)."""
    target = Path(path) if path is not None else ROOT / TRAIN_SHARD_LOCAL_PATH
    report = {
        "path": str(target),
        "expected_bytes": TRAIN_SHARD_BYTES,
        "expected_tokens": TRAIN_SHARD_TOKENS,
        "expected_sha256": TRAIN_SHARD_SHA256,
        "download_url": TRAIN_SHARD_URL,
        "download_range": TRAIN_SHARD_RANGE,
        "download_bytes": TRAIN_SHARD_BYTES,
    }
    if not target.is_file():
        report.update({
            "present": False, "status": "missing_download_required",
            "note": ("local 1GB shard is not present; manifest freeze is not "
                     "blocked; runner downloads it by HTTP Range and verifies "
                     "SHA-256 before training"),
        })
        return report
    size = target.stat().st_size
    report["present"] = True
    report["bytes"] = size
    if size != TRAIN_SHARD_BYTES:
        report.update({
            "status": "size_mismatch",
            "error": (f"local shard bytes {size} != expected "
                      f"{TRAIN_SHARD_BYTES}"),
        })
        raise FreezeError(report["error"])
    sha = sha256_file(target)
    report["sha256"] = sha
    report["sha256_match"] = sha == TRAIN_SHARD_SHA256
    if sha != TRAIN_SHARD_SHA256:
        report.update({
            "status": "sha256_mismatch",
            "error": (f"local shard sha256 {sha} != pinned "
                      f"{TRAIN_SHARD_SHA256}"),
        })
        raise FreezeError(report["error"])
    report["status"] = "verified"
    return report


def _slice_bytes_for(name: str, entry: dict, *, full_corpus: Path | None,
                     slice_cache: Path | None, opener=None,
                     timeout: float, attempts: int) -> bytes:
    if slice_cache is not None:
        cached = Path(slice_cache) / f"{name}.bin"
        if cached.is_file():
            data = cached.read_bytes()
            if len(data) == BYTES_PER_SLICE and \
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
            f"slice {name}: got {len(data)} bytes != {entry['bytes']}")
    sha = sha256_bytes(data)
    if sha != entry["sha256"]:
        raise FreezeError(
            f"slice {name}: sha256 {sha} != expected {entry['sha256']}")
    if slice_cache is not None:
        cache_dir = Path(slice_cache)
        cache_dir.mkdir(parents=True, exist_ok=True)
        tmp = cache_dir / f"{name}.bin.tmp"
        tmp.write_bytes(data)
        os.replace(tmp, cache_dir / f"{name}.bin")
    return data


def validate_slice_ranges(slices: dict) -> list[str]:
    """Pure integer range/overlap checks on a manifest slices mapping."""
    problems: list[str] = []
    if not isinstance(slices, dict):
        return ["slices must be an object"]
    if set(slices) != set(SLICE_ORDER):
        problems.append(
            f"slice names mismatch: {sorted(slices)} != {sorted(SLICE_ORDER)}")
    ranges = []
    for name in SLICE_ORDER:
        entry = slices.get(name)
        if not isinstance(entry, dict):
            problems.append(f"slice {name} missing")
            continue
        start = entry.get("token_start")
        end = entry.get("token_end_exclusive")
        byte_start = entry.get("byte_start")
        byte_end = entry.get("byte_end_inclusive")
        size = entry.get("bytes")
        if not all(isinstance(v, int) and not isinstance(v, bool)
                   for v in (start, end, byte_start, byte_end, size)):
            problems.append(f"slice {name} has non-integer range fields")
            continue
        if end - start != TOKENS_PER_SLICE:
            problems.append(
                f"slice {name} token span {end - start} != {TOKENS_PER_SLICE}")
        if byte_start != 2 * start or byte_end != 2 * end - 1:
            problems.append(f"slice {name} byte range inconsistent")
        if size != BYTES_PER_SLICE or byte_end - byte_start + 1 != size:
            problems.append(f"slice {name} byte size inconsistent")
        if start < 0 or end > FULL_TOKENS or start >= end:
            problems.append(f"slice {name} out of full corpus bounds")
        if start < TRAIN_SHARD_TOKENS:
            problems.append(
                f"slice {name} overlaps/inside training shard [0,"
                f"{TRAIN_SHARD_TOKENS}): start={start}")
        domain = entry.get("domain")
        block = SOURCE_BLOCKS.get(domain)
        if block is None:
            problems.append(f"slice {name} unknown domain {domain!r}")
        elif not (block[0] <= start and end <= block[1]):
            problems.append(
                f"slice {name} range [{start},{end}) not inside source "
                f"block {domain} {block}")
        ranges.append((name, start, end))
    for i in range(len(ranges)):
        for j in range(i + 1, len(ranges)):
            n1, s1, e1 = ranges[i]
            n2, s2, e2 = ranges[j]
            if s1 < e2 and s2 < e1:
                problems.append(f"slices overlap: {n1} and {n2}")
    return problems


def validate_manifest(manifest: dict, *,
                      require_frozen: bool = True) -> list[str]:
    """Fail-closed validation of a slice manifest object."""
    problems: list[str] = []
    if not isinstance(manifest, dict):
        return ["manifest is not an object"]
    if manifest.get("schema") != SCHEMA:
        problems.append(f"schema {manifest.get('schema')!r} != {SCHEMA!r}")
    if require_frozen and manifest.get("status") != STATUS:
        problems.append(
            f"status {manifest.get('status')!r} != {STATUS!r} (unfrozen)")
    corpus = manifest.get("corpus")
    if not isinstance(corpus, dict):
        problems.append("corpus missing")
        return problems
    want_corpus = {
        "url": CORPUS_URL, "dataset": CORPUS_DATASET,
        "full_bytes": FULL_BYTES, "full_tokens": FULL_TOKENS,
        "full_sha256": FULL_SHA256, "dtype": DTYPE, "vocab": VOCAB,
        "end_token_id": END_TOKEN_ID,
    }
    for key, want in want_corpus.items():
        if corpus.get(key) != want:
            problems.append(
                f"corpus.{key} {corpus.get(key)!r} != {want!r}")
    shard = corpus.get("train_shard_1gb")
    if not isinstance(shard, dict):
        problems.append("corpus.train_shard_1gb missing")
    else:
        want_shard = {
            "bytes": TRAIN_SHARD_BYTES, "tokens": TRAIN_SHARD_TOKENS,
            "sha256": TRAIN_SHARD_SHA256,
            "local_path": TRAIN_SHARD_LOCAL_PATH,
            "download_url": TRAIN_SHARD_URL,
        }
        for key, want in want_shard.items():
            if shard.get(key) != want:
                problems.append(
                    f"corpus.train_shard_1gb.{key} {shard.get(key)!r} != "
                    f"{want!r}")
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
        for key, want in (("windows", WINDOWS), ("seq", SEQ),
                          ("tokens_per_slice", TOKENS_PER_SLICE),
                          ("bytes_per_slice", BYTES_PER_SLICE)):
            if protocol.get(key) != want:
                problems.append(
                    f"protocol.{key} {protocol.get(key)!r} != {want!r}")
    cman = manifest.get("corpus_manifest")
    if not isinstance(cman, dict):
        problems.append("corpus_manifest missing")
    else:
        if cman.get("url") != CORPUS_MANIFEST_URL:
            problems.append("corpus_manifest.url mismatch")
        if cman.get("sha256") != CORPUS_MANIFEST_SHA256:
            problems.append("corpus_manifest.sha256 mismatch")
        if cman.get("source_order") != list(SOURCE_ORDER):
            problems.append("corpus_manifest.source_order mismatch")
        if cman.get("summed_tokens") != FULL_TOKENS:
            problems.append("corpus_manifest.summed_tokens mismatch")
        blocks, total = derive_source_blocks(SOURCE_TOKEN_COUNTS)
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
    problems.extend(validate_slice_ranges(slices))
    for name in SLICE_ORDER:
        entry = slices.get(name)
        if not isinstance(entry, dict):
            continue
        want = expected_slice_entry(name)
        for key in ("role", "domain", "token_start",
                    "token_end_exclusive", "byte_start",
                    "byte_end_inclusive", "bytes", "sha256"):
            if entry.get(key) != want[key]:
                problems.append(
                    f"slices.{name}.{key} {entry.get(key)!r} != {want[key]!r}")
        if entry.get("verified") is not True:
            problems.append(f"slices.{name}.verified is not true")
        min_id = entry.get("decoded_min_id")
        max_id = entry.get("decoded_max_id")
        if not (isinstance(min_id, int) and isinstance(max_id, int)
                and not isinstance(min_id, bool)
                and not isinstance(max_id, bool)
                and 0 <= min_id <= max_id < VOCAB):
            problems.append(f"slices.{name} decoded token bounds invalid")
    checks = manifest.get("overlap_checks")
    if not isinstance(checks, dict):
        problems.append("overlap_checks missing")
    else:
        for key in ("all_slices_outside_training_shard",
                    "all_slices_pairwise_disjoint",
                    "all_slices_within_source_blocks",
                    "all_slices_within_full_corpus"):
            if checks.get(key) is not True:
                problems.append(f"overlap_checks.{key} is not true")
    freeze_checks = manifest.get("freeze_checks")
    if not isinstance(freeze_checks, dict):
        problems.append("freeze_checks missing")
    else:
        for key in ("preview_match", "corpus_manifest_sha256_match",
                    "all_slices_fetched", "all_slice_sha256_match",
                    "tokenizer_sha256_match", "ranges_verified"):
            if freeze_checks.get(key) is not True:
                problems.append(f"freeze_checks.{key} is not true")
    return problems


def build_manifest(*, preview_path: Path | None = None,
                   tokenizer_path: Path | None = None,
                   full_corpus: Path | None = None,
                   slice_cache: Path | None = None,
                   local_shard_path: Path | None = None,
                   opener=None, fetch_url_bytes=None,
                   attempts: int = 3, timeout: float = 60.0) -> tuple[dict, dict]:
    """Fetch/verify everything and return ``(manifest, report)``.

    Raises :class:`FreezeError` on any network/SHA/range/tokenizer mismatch
    without writing a manifest; callers decide where/whether to persist.
    """
    preview_path = Path(preview_path or DEFAULT_PREVIEW_PATH)
    try:
        preview = load_json_strict(preview_path, "slices_preview")
    except ValueError as exc:
        raise FreezeError(str(exc)) from exc
    preview_problems = validate_preview(preview)
    if preview_problems:
        raise FreezeError(
            "preview validation failed: " + "; ".join(preview_problems))
    preview_sha = sha256_file(preview_path)

    fetch_url_bytes = fetch_url_bytes or (lambda url: http_get_bytes(
        url, opener=opener, attempts=attempts, timeout=timeout))
    manifest_raw = fetch_url_bytes(CORPUS_MANIFEST_URL)
    corpus_manifest = parse_public_corpus_manifest(manifest_raw)

    tok_path = find_tokenizer(tokenizer_path)
    tok_report = verify_tokenizer(tok_path, required=True)

    # Local shard check is reported; missing does not block the build.
    shard_report: dict
    try:
        shard_report = check_local_shard(local_shard_path)
    except FreezeError as exc:
        raise FreezeError(str(exc)) from exc

    slices = {}
    for name in SLICE_ORDER:
        entry = expected_slice_entry(name)
        data = _slice_bytes_for(
            name, entry, full_corpus=full_corpus, slice_cache=slice_cache,
            opener=opener, timeout=timeout, attempts=attempts)
        # Re-check exact expected SHA (already checked in helper).
        sha = sha256_bytes(data)
        if sha != SLICE_SPECS[name]["sha256"]:
            raise FreezeError(
                f"slice {name} sha256 {sha} != expected "
                f"{SLICE_SPECS[name]['sha256']}")
        ids = decode_uint16_le_ids(data)
        if len(ids) != TOKENS_PER_SLICE:
            raise FreezeError(
                f"slice {name} token count {len(ids)} != {TOKENS_PER_SLICE}")
        min_id, max_id = min(ids), max(ids)
        if min_id < 0 or max_id >= VOCAB:
            raise FreezeError(
                f"slice {name} token ids out of range: "
                f"min={min_id} max={max_id} vocab={VOCAB}")
        decoded_prefix = _decode_prefix(tok_path, ids, max_chars=160)
        slices[name] = {
            **entry,
            "verified": True,
            "source_block": entry["domain"],
            "decoded_min_id": int(min_id),
            "decoded_max_id": int(max_id),
            "decoded_prefix": decoded_prefix,
            "prefix_sha256": sha256_bytes(data[:256]),
        }

    range_problems = validate_slice_ranges(slices)
    if range_problems:
        raise FreezeError(
            "slice range validation failed: " + "; ".join(range_problems))

    blocks_out = {
        k: [int(v[0]), int(v[1])]
        for k, v in corpus_manifest["source_blocks"].items()
    }
    manifest = {
        "schema": SCHEMA,
        "status": STATUS,
        "created_utc": now_utc(),
        "design_proposal": {
            "path": "docs/JEPA_ROUND19_LM_JEPA_DESIGN_PROPOSAL.md",
            "branch": "research/jepa-new-direction",
            "commit": "f7faaf29",
            "section": "5.4",
        },
        "preview": {
            "path": "research/jepa_newdirection_slices_preview.json",
            "sha256": preview_sha,
        },
        "corpus": {
            "url": CORPUS_URL,
            "dataset": CORPUS_DATASET,
            "full_bytes": FULL_BYTES,
            "full_tokens": FULL_TOKENS,
            "full_sha256": FULL_SHA256,
            "dtype": DTYPE,
            "vocab": VOCAB,
            "end_token_id": END_TOKEN_ID,
            "train_shard_1gb": {
                "bytes": TRAIN_SHARD_BYTES,
                "tokens": TRAIN_SHARD_TOKENS,
                "sha256": TRAIN_SHARD_SHA256,
                "local_path": TRAIN_SHARD_LOCAL_PATH,
                "download_url": TRAIN_SHARD_URL,
                "download_range": TRAIN_SHARD_RANGE,
                "note": ("training uses only tokens [0, 500,000,000); E0 is "
                         "the last 64 windows of this shard via "
                         "research/eval_pretrain.py"),
            },
        },
        "corpus_manifest": {
            "url": CORPUS_MANIFEST_URL,
            "schema": corpus_manifest["schema"],
            "sha256": corpus_manifest["sha256"],
            "finalized_at": corpus_manifest["finalized_at"],
            "source_order": list(SOURCE_ORDER),
            "sources": {
                source: {"tokens": int(SOURCE_TOKEN_COUNTS[source])}
                for source in SOURCE_ORDER
            },
            "source_blocks_token_ranges": blocks_out,
            "summed_tokens": int(corpus_manifest["summed_tokens"]),
        },
        "tokenizer": {
            "default_path": TOKENIZER_DEFAULT_PATH,
            "sha256": TOKENIZER_SHA256,
            "vocab": VOCAB,
        },
        "protocol": {
            "windows": WINDOWS,
            "seq": SEQ,
            "tokens_per_slice": TOKENS_PER_SLICE,
            "bytes_per_slice": BYTES_PER_SLICE,
            "window_formula": (
                "slice token ids = 64 consecutive non-overlapping windows of "
                "513 tokens; for each window x=ids[:-1] (512), y=ids[1:] "
                "(512), token-mean CE matching research/eval_pretrain.py"),
        },
        "slices": slices,
        "overlap_checks": {
            "training_shard_tokens": [0, TRAIN_SHARD_TOKENS],
            "all_slices_outside_training_shard": True,
            "all_slices_pairwise_disjoint": True,
            "all_slices_within_source_blocks": True,
            "all_slices_within_full_corpus": True,
            "verified_by": "integer token-range checks + SHA-256 pins",
            "note": ("D0 starts at token 1,000,000,000; all Stage1 fresh "
                     "slices start at token >= 2,000,000,000; no slice can "
                     "overlap training shard tokens [0, 500,000,000) or E0"),
        },
        "freeze_checks": {
            "preview_match": True,
            "corpus_manifest_sha256_match": True,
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
        "slices": {
            name: {
                "token_start": slices[name]["token_start"],
                "byte_start": slices[name]["byte_start"],
                "bytes": slices[name]["bytes"],
                "sha256": slices[name]["sha256"],
            } for name in SLICE_ORDER
        },
        "tokenizer": tok_report,
        "local_shard_check": shard_report,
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
    expected = expected_sha256
    if expected is not None and file_sha != expected:
        report["blockers"].append(
            f"manifest file sha256 {file_sha} != expected {expected}")
    try:
        manifest = strict_json_loads(raw, "slices_manifest")
    except ValueError as exc:
        report["blockers"].append(str(exc))
        return report
    problems = validate_manifest(manifest, require_frozen=True)
    report["blockers"].extend(problems)
    if verify_live:
        try:
            manifest2, live_report = build_manifest(
                tokenizer_path=find_tokenizer(tokenizer_path),
                opener=opener, attempts=attempts, timeout=timeout)
            slices1 = manifest["slices"]
            slices2 = manifest2["slices"]
            if set(slices1) != set(slices2):
                report["blockers"].append("live slice set mismatch")
            else:
                for name in SLICE_ORDER:
                    for key in ("token_start", "byte_start", "bytes",
                                "sha256"):
                        if slices1[name].get(key) != slices2[name].get(key):
                            report["blockers"].append(
                                f"live mismatch slices.{name}.{key}")
            report["live"] = live_report
        except FreezeError as exc:
            report["blockers"].append(f"live verification failed: {exc}")
    report["ok"] = not report["blockers"]
    return report


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--out", default=str(DEFAULT_MANIFEST_PATH))
    ap.add_argument("--preview", default=str(DEFAULT_PREVIEW_PATH))
    ap.add_argument("--tokenizer", default="")
    ap.add_argument("--full-corpus", default="")
    ap.add_argument("--slice-cache", default="")
    ap.add_argument("--shard", default="")
    ap.add_argument("--verify-only", action="store_true",
                    help="validate existing manifest (optionally live fetch)")
    ap.add_argument("--verify-live", action="store_true",
                    help="with --verify-only, re-fetch slices and compare")
    ap.add_argument("--expected-sha256", default="")
    ap.add_argument("--report", default="")
    args = ap.parse_args(argv)
    report_path = Path(args.report) if args.report else None

    if args.verify_only:
        report = verify_existing_manifest(
            Path(args.out), expected_sha256=args.expected_sha256 or None,
            verify_live=args.verify_live,
            tokenizer_path=Path(args.tokenizer) if args.tokenizer else None)
    else:
        try:
            manifest, report = build_manifest(
                preview_path=Path(args.preview),
                tokenizer_path=Path(args.tokenizer) if args.tokenizer else None,
                full_corpus=Path(args.full_corpus) if args.full_corpus else None,
                slice_cache=Path(args.slice_cache) if args.slice_cache else None,
                local_shard_path=Path(args.shard) if args.shard else None)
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
