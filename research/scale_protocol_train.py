"""Pod-side trainer wrapper applying the frozen eval-slice exclusion sampler.

Runs the pinned ``research/train_dense_lm.py`` unchanged (no edits to mainline
source) after replacing its module-level ``ChunkSampler`` with the CPU-tested
``ScaleChunkSampler`` from ``research/scale_protocol_sampler.py``.  The frozen
eval manifest (7 slices + E0) is validated fail-closed and every chunk
overlapping a frozen eval slice token range is removed from the training
permutation.  With an empty exclusion set the sampler is bit-identical to the
baseline ChunkSampler, so default baseline behaviour is untouched.

Usage (arguments after ``--`` are passed verbatim to train_dense_lm.py):

  python research/scale_protocol_train.py \
      --eval-manifest research/scale_protocol_eval_manifest.json \
      --sampler-report artifacts/s2_126m/sampler.json -- \
      --corpus data/corpus_v6_tokens.bin --out checkpoints/s2_126m ...
"""
from __future__ import annotations

import argparse
import json
import os
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
for _p in (str(ROOT), str(ROOT / "src"), str(ROOT / "research")):
    if _p not in sys.path:
        sys.path.insert(0, _p)

import scale_protocol_sampler as sampler_mod  # noqa: E402
import scale_protocol_schema as schema  # noqa: E402
import scale_protocol_eval as eval_mod  # noqa: E402


def _atomic_write_json(path: str | Path, obj: dict) -> None:
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_suffix(path.suffix + ".tmp")
    tmp.write_text(json.dumps(obj, indent=2, sort_keys=True) + "\n",
                   encoding="utf-8")
    os.replace(tmp, path)


def validate_real_corpus_report(report: dict) -> list[str]:
    problems: list[str] = []
    want = {
        "total_chunks": schema.TOTAL_CHUNKS,
        "val_chunks": schema.VAL_CHUNKS,
        "base_train_chunks": schema.BASE_TRAIN_CHUNKS,
        "excluded_chunks": schema.EXCLUDED_CHUNKS,
        "train_chunks": schema.TRAIN_CHUNKS_AFTER_EXCLUSION,
        "per_range_chunks": schema.PER_RANGE_CHUNKS,
        "trailing_remainder_tokens": schema.TRAILING_REMAINDER_TOKENS,
    }
    for key, value in want.items():
        if report.get(key) != value:
            problems.append(f"sampler report {key}={report.get(key)!r} != {value!r}")
    return problems


def make_exclusion_factory(root: Path, manifest_path: str,
                           sampler_report_path: str | None,
                           expected_manifest_sha: str = ""):
    manifest, manifest_sha = eval_mod.validate_manifest_for_eval(
        root, manifest_path)
    if expected_manifest_sha and manifest_sha != expected_manifest_sha:
        raise SystemExit(
            f"eval manifest sha256 {manifest_sha} != expected {expected_manifest_sha}")
    state = {"report": None}

    def callback(report: dict) -> None:
        state["report"] = report
        full = {
            **report,
            "eval_manifest_sha256": manifest_sha,
            "exclusion_applied": True,
            "excluded_slice_names": list(schema.ALL_EVAL_SLICES),
            "note": ("frozen eval slice chunks excluded before epoch permutation; "
                     "baseline ChunkSampler unchanged when exclusion empty"),
        }
        if sampler_report_path:
            _atomic_write_json(sampler_report_path, full)
        # Validate real corpus arithmetic fail-closed.
        if report.get("total_chunks") == schema.TOTAL_CHUNKS:
            probs = validate_real_corpus_report(report)
            if probs:
                raise SystemExit("frozen sampler exclusion mismatch: "
                                 + "; ".join(probs))

    factory = sampler_mod.make_sampler_factory(
        manifest, excluded_slices=list(schema.ALL_EVAL_SLICES),
        report_callback=callback)
    return factory, manifest, manifest_sha, state


def main(argv: list[str] | None = None) -> int:
    argv = list(sys.argv[1:] if argv is None else argv)
    if "--" in argv:
        sep = argv.index("--")
        wrapper_args = argv[:sep]
        trainer_args = argv[sep + 1:]
    else:
        wrapper_args = []
        trainer_args = argv
    ap = argparse.ArgumentParser(description=__doc__, add_help=True)
    ap.add_argument("--workspace", default=str(ROOT))
    ap.add_argument("--eval-manifest",
                    default="research/scale_protocol_eval_manifest.json")
    ap.add_argument("--expected-eval-manifest-sha256", default="")
    ap.add_argument("--sampler-report", default="")
    args = ap.parse_args(wrapper_args)
    if not trainer_args:
        ap.error("trainer arguments must follow '--'")
    root = Path(args.workspace).resolve()
    factory, _manifest, _sha, _state = make_exclusion_factory(
        root, args.eval_manifest, args.sampler_report or None,
        args.expected_eval_manifest_sha256)

    # Import the pinned trainer from the workspace and patch only its sampler
    # factory.  Source files remain byte-identical to the source manifest.
    import research.train_dense_lm as tdl  # type: ignore

    tdl.ChunkSampler = factory
    old_argv = sys.argv
    try:
        sys.argv = [str(root / "research" / "train_dense_lm.py")] + trainer_args
        return int(tdl.main() or 0)
    finally:
        sys.argv = old_argv


if __name__ == "__main__":
    raise SystemExit(main())
