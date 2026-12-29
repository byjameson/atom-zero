"""Scale-specific chunk sampler with frozen eval-slice exclusion.

The pinned trainer ``research/train_dense_lm.py`` builds chunks on the grid
``starts = np.arange(0, data_len - seq - 1, seq + 1)`` (513-token chunks for
seq=512), holds out the last 64 chunks as ``val`` and reshuffles the remainder
per epoch with a seeded ``numpy.random.default_rng``.

``ScaleChunkSampler`` is a strict drop-in replacement that removes every chunk
whose 513-token span overlaps any frozen eval slice range (the seven
64x513 slices plus E0) before the epoch permutation.  With an empty exclusion
set it is bit-identical to the baseline ``ChunkSampler``.  The wrapper
``research/scale_protocol_train.py`` patches
``train_dense_lm.ChunkSampler`` at runtime so the pinned trainer source is
never modified and default baseline behaviour is unchanged.

CPU-testable and deterministic: state()/load() preserve epoch, index and RNG
state; ``load`` recomputes the filtered epoch order from the same exclusions.
"""
from __future__ import annotations

import json
from pathlib import Path

import numpy as np

CHUNK_STRIDE = 513  # seq + 1 for seq=512 (declared for documentation)
EXCLUSION_KEYS = ("name", "token_start", "token_end_exclusive")


def count_chunks(data_len: int, seq: int) -> int:
    """Number of chunks produced by np.arange(0, data_len-seq-1, seq+1)."""
    stop = int(data_len) - int(seq) - 1
    if stop <= 0:
        return 0
    step = int(seq) + 1
    return (stop + step - 1) // step


def chunk_intervals(n_chunks: int, seq: int) -> tuple[int, int]:
    """Token interval [start, end_exclusive) covered by all n_chunks chunks."""
    step = int(seq) + 1
    return 0, int(n_chunks) * step


def range_overlap_chunks(token_start: int, token_end_exclusive: int,
                         data_len: int, seq: int) -> list[int]:
    """Sorted chunk indices whose 513-token interval overlaps [ts, te)."""
    ts, te = int(token_start), int(token_end_exclusive)
    if ts < 0 or te <= ts or te > int(data_len):
        raise ValueError(
            f"invalid token range [{ts}, {te}) for data_len={data_len}")
    n_chunks = count_chunks(data_len, seq)
    step = int(seq) + 1
    if n_chunks <= 0:
        return []
    covered_end = n_chunks * step
    if ts >= covered_end:
        return []
    k_min = ts // step
    k_max = (min(te, covered_end) - 1) // step
    k_min = max(0, k_min)
    k_max = min(n_chunks - 1, k_max)
    if k_max < k_min:
        return []
    # exact interval intersection guard (identical to grid arithmetic above)
    out = []
    for k in range(k_min, k_max + 1):
        cs, ce = k * step, (k + 1) * step
        if cs < te and ce > ts:
            out.append(k)
    return out


def _slice_ranges(eval_manifest: dict | None,
                  excluded_slices: list[str] | None = None) -> list[tuple[str, int, int]]:
    if not eval_manifest:
        return []
    slices = eval_manifest.get("slices")
    if not isinstance(slices, dict):
        raise ValueError("eval manifest slices must be an object")
    names = list(excluded_slices) if excluded_slices is not None else list(slices)
    ranges = []
    for name in names:
        if name not in slices:
            raise ValueError(f"excluded slice {name!r} missing from manifest")
        entry = slices[name]
        if not isinstance(entry, dict):
            raise ValueError(f"slice {name!r} malformed")
        for key in ("token_start", "token_end_exclusive"):
            if key not in entry or not isinstance(entry[key], int) \
                    or isinstance(entry[key], bool):
                raise ValueError(f"slice {name!r} missing integer {key}")
        ranges.append((name, int(entry["token_start"]),
                       int(entry["token_end_exclusive"])))
    return ranges


def compute_exclusions(data_len: int, seq: int, eval_manifest: dict | None,
                       *, excluded_slices: list[str] | None = None) -> dict:
    """Compute exact overlap chunk indices and coverage for every slice range."""
    ranges = _slice_ranges(eval_manifest, excluded_slices)
    n_chunks = count_chunks(data_len, seq)
    step = int(seq) + 1
    all_excl: set[int] = set()
    per_range = {}
    range_meta = []
    overlaps_pairwise = False
    for i, (name, ts, te) in enumerate(ranges):
        chunks = range_overlap_chunks(ts, te, data_len, seq)
        per_range[name] = len(chunks)
        all_excl.update(chunks)
        range_meta.append({
            "name": name, "token_start": ts, "token_end_exclusive": te,
            "chunk_start": chunks[0] if chunks else None,
            "chunk_end": chunks[-1] if chunks else None,
            "chunks": len(chunks),
        })
        for _n2, ts2, te2 in ranges[i + 1:]:
            if ts < te2 and ts2 < te:
                overlaps_pairwise = True
    return {
        "data_len": int(data_len),
        "seq": int(seq),
        "chunk_tokens": step,
        "total_chunks": n_chunks,
        "covered_tokens": n_chunks * step,
        "trailing_remainder_tokens": int(data_len) - n_chunks * step,
        "ranges": range_meta,
        "per_range_chunks": per_range,
        "excluded_chunk_indices": sorted(all_excl),
        "excluded_chunks": len(all_excl),
        "ranges_pairwise_overlap": overlaps_pairwise,
    }


def _load_manifest(manifest: dict | str | Path | None) -> dict | None:
    if manifest is None:
        return None
    if isinstance(manifest, dict):
        return manifest
    path = Path(manifest)
    obj = json.loads(path.read_text(encoding="utf-8"))
    if not isinstance(obj, dict):
        raise ValueError("eval manifest must be an object")
    return obj


class ScaleChunkSampler:
    """Drop-in replacement for train_dense_lm.ChunkSampler with exclusions.

    Signature matches ChunkSampler(data_len, seq, seed, val_chunks=64).  Pass
    ``eval_manifest`` and optional ``excluded_slices`` or use the factory
    ``make_sampler_factory``.  If no manifest/exclusions are given, behaviour
    (starts, val, train, permutation, next_start, state/load) is bit-identical
    to ChunkSampler.
    """

    def __init__(self, data_len: int, seq: int, seed: int,
                 val_chunks: int = 64, *,
                 eval_manifest: dict | str | Path | None = None,
                 excluded_slices: list[str] | None = None,
                 exclusion_report: dict | None = None):
        manifest = _load_manifest(eval_manifest)
        self.seq = int(seq)
        self.data_len = int(data_len)
        self.excl = compute_exclusions(
            data_len, seq, manifest, excluded_slices=excluded_slices)
        self.starts = np.arange(0, data_len - seq - 1, seq + 1)
        if len(self.starts) <= val_chunks + 8:
            raise SystemExit("corpus has too few chunks")
        self.val = self.starts[-val_chunks:]
        base_train = self.starts[:-val_chunks]
        excl = self.excl["excluded_chunk_indices"]
        if excl:
            excl_set = set(excl)
            val_indices = set(range(len(self.starts) - val_chunks,
                                    len(self.starts)))
            bad = sorted(excl_set & val_indices)
            if bad:
                raise ValueError(
                    "frozen eval exclusion overlaps held-out sampler val chunks: "
                    f"{bad[:8]}")
            keep = [i for i in range(len(base_train)) if i not in excl_set]
            self.train = base_train[keep]
        else:
            # exact baseline assignment (same array object semantics)
            self.train = base_train
        self.rng = np.random.default_rng(seed)
        self.epoch = 0
        self.index = 0
        self.order = self.rng.permutation(len(self.train))
        self._has_exclusions = bool(excl)
        self.report = {
            "total_chunks": int(len(self.starts)),
            "val_chunks": int(val_chunks),
            "base_train_chunks": int(len(base_train)),
            "excluded_chunks": int(self.excl["excluded_chunks"]),
            "train_chunks": int(len(self.train)),
            "per_range_chunks": dict(self.excl["per_range_chunks"]),
            "trailing_remainder_tokens": int(self.excl["trailing_remainder_tokens"]),
        }
        if exclusion_report is not None:
            exclusion_report.update(self.report)
            exclusion_report["ranges"] = self.excl["ranges"]

    def state(self) -> dict:
        st = {"epoch": self.epoch, "index": self.index,
              "rng": self.rng.bit_generator.state}
        if self._has_exclusions:
            # Save the filtered epoch order so mid-epoch resume is exact; with
            # no exclusions the state dict is identical to baseline
            # ChunkSampler (default-off bit parity).
            st["order"] = [int(x) for x in self.order]
            st["train_chunks"] = int(len(self.train))
        return st

    def load(self, state: dict) -> None:
        self.epoch = int(state.get("epoch", 0))
        self.index = int(state.get("index", 0))
        if state.get("rng"):
            self.rng.bit_generator.state = state["rng"]
        if self._has_exclusions and "order" in state \
                and len(state["order"]) == len(self.train):
            self.order = np.asarray(state["order"], dtype=np.int64)
        else:
            self.order = self.rng.permutation(len(self.train))

    def next_start(self) -> int:
        if self.index >= len(self.order):
            self.epoch += 1
            self.index = 0
            self.order = self.rng.permutation(len(self.train))
        start = int(self.train[self.order[self.index]])
        self.index += 1
        return start

    def train_chunks_overlapping(self, token_start: int,
                                 token_end_exclusive: int) -> list[int]:
        """Return any train chunk starts overlapping the token range (for tests)."""
        hits = []
        for start in self.train:
            s = int(start)
            if s < token_end_exclusive and s + self.seq + 1 > token_start:
                hits.append(s)
        return hits


def make_sampler_factory(eval_manifest: dict | str | Path | None,
                         excluded_slices: list[str] | None = None,
                         report_callback=None):
    """Return a ChunkSampler-compatible factory closing over the manifest."""
    manifest = _load_manifest(eval_manifest)

    def factory(data_len: int, seq: int, seed: int, val_chunks: int = 64):
        report = {}
        sampler = ScaleChunkSampler(
            data_len, seq, seed, val_chunks, eval_manifest=manifest,
            excluded_slices=excluded_slices, exclusion_report=report)
        if report_callback is not None:
            report_callback(report)
        return sampler

    return factory


def chunk_sequence_digest(sampler, n: int) -> str:
    """Deterministic digest of the next n chunk starts (CPU tests/tools)."""
    import hashlib
    h = hashlib.sha256()
    for _ in range(int(n)):
        h.update(f"{sampler.next_start()}\n".encode("ascii"))
    return h.hexdigest()


def expected_extra_epoch_chunks(total_steps: int, sampler_train_chunks: int,
                                samples_per_step: int = 256) -> dict:
    """Exact wrap arithmetic for a scheduled step count."""
    draws = int(total_steps) * int(samples_per_step)
    extra = draws - int(sampler_train_chunks)
    return {
        "total_steps": int(total_steps),
        "samples_per_step": int(samples_per_step),
        "chunk_draws": draws,
        "train_chunks_per_epoch": int(sampler_train_chunks),
        "extra_chunks_beyond_epoch1": extra,
        "epochs_touched": 1 + (1 if extra > 0 else 0),
        "wrap_fraction_of_epoch": (extra / int(sampler_train_chunks)
                                   if sampler_train_chunks else None),
    }
