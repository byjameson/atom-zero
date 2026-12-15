"""Held-out benchmark for the error-path atomicity candidate finder.

Each manifest case points at the pre-fix commit of a known fixed atomicity
defect (a method that called ``self._save()`` without reloading from disk when
the save raised). The bench runs ``research/atomicity_finder.py`` over each
pre-fix snapshot and reports recall and precision over flagged candidates.

Usage:
    python research/atomicity_bench.py --manifest data/atomicity_bench/manifest.json
    python research/atomicity_bench.py --json --limit 5
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from research import issue_bench as _issue_bench
from research.atomicity_finder import scan_text
from research.issue_bench import load_manifest, summarize


def run_bench(manifest: Path, repo: Path = ROOT, limit: int = 0,
              keep: bool = False, scan_fn=scan_text) -> dict:
    """Run the atomicity finder using issue_bench's worktree machinery."""
    return _issue_bench.run_bench(manifest, repo=repo, limit=limit,
                                  keep=keep, scan_fn=scan_fn)


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--manifest",
                        default=str(ROOT / "data" / "atomicity_bench"
                                    / "manifest.json"))
    parser.add_argument("--repo", default=str(ROOT))
    parser.add_argument("--limit", type=int, default=0)
    parser.add_argument("--keep", action="store_true")
    parser.add_argument("--json", action="store_true")
    args = parser.parse_args(argv)
    report = run_bench(Path(args.manifest), Path(args.repo).resolve(),
                       args.limit, args.keep)
    if args.json:
        print(json.dumps(report, indent=2, ensure_ascii=False))
        return 0
    summary = report["summary"]
    print(f"recall {summary['hits']}/{summary['cases']} = "
          f"{summary['recall']:.2%} | precision "
          f"{summary['hits']}/{summary['flagged']} = "
          f"{summary['precision']:.2%} | effective precision "
          f"{summary['known_flags']}/{summary['flagged']} = "
          f"{summary['effective_precision']:.2%}")
    for row in report["results"]:
        mark = "HIT " if row["hit"] else "miss"
        extra = f" error={row['error']}" if row["error"] else ""
        print(f"{mark} {row['id']}: flagged={row['flagged']} "
              f"{row['functions']}{extra}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
