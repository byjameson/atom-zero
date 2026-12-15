"""Held-out benchmark for the maintenance-candidate finder.

The manifest lists bugs that were fixed by earlier gates: each case points at
the pre-fix commit and the file/class/function that was repaired. The bench
checks whether ``research/issue_finder.py`` flags that location on the pre-fix
snapshot and reports recall and precision over the flagged candidates.

Usage:
    python research/issue_bench.py --manifest data/issue_bench/manifest.json
    python research/issue_bench.py --json --limit 5
"""
from __future__ import annotations

import argparse
import json
import shutil
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from research.issue_finder import scan_text


def load_manifest(path: Path) -> list[dict]:
    data = json.loads(path.read_text(encoding="utf-8-sig"))
    rows = data.get("cases") if isinstance(data, dict) else data
    cases = []
    for row in rows or []:
        if not isinstance(row, dict):
            continue
        commit = str(row.get("base_commit", "")).strip()
        rel = str(row.get("path", "")).strip()
        function = str(row.get("function", "")).strip()
        if not commit or not rel.endswith(".py") or not function:
            continue
        cases.append({
            "id": str(row.get("id") or f"{Path(rel).stem}:{function}"),
            "base_commit": commit,
            "path": rel,
            "class": str(row.get("class", "")).strip(),
            "function": function,
            "pattern": str(row.get("pattern", "")).strip(),
        })
    return cases


def summarize(results: list[dict]) -> dict:
    cases = len(results)
    hits = sum(1 for row in results if row["hit"])
    flagged = sum(row["flagged"] for row in results)
    known = sum(row.get("known", 0) for row in results)
    recall = round(hits / cases, 4) if cases else 0.0
    precision = round(hits / flagged, 4) if flagged else 0.0
    effective = round(known / flagged, 4) if flagged else 0.0
    return {"cases": cases, "hits": hits, "recall": recall,
            "flagged": flagged, "precision": precision,
            "known_flags": known, "effective_precision": effective}


def _run(command: list[str], cwd: Path, timeout: int = 120):
    return subprocess.run(
        command, cwd=str(cwd), capture_output=True, text=True,
        encoding="utf-8", errors="replace", timeout=timeout)


def _remove_worktree(repo: Path, path: Path) -> None:
    if not path.exists():
        return
    _run(["git", "worktree", "remove", "--force", str(path)], repo)
    if path.exists():
        shutil.rmtree(path, ignore_errors=True)


def run_case(case: dict, repo: Path, workdir: Path,
             scan_fn=scan_text, known_targets=None) -> dict:
    path = workdir / case["path"]
    report = {"id": case["id"], "hit": False, "flagged": 0, "known": 0,
              "functions": [], "error": ""}
    try:
        text = path.read_text(encoding="utf-8-sig")
        candidates = scan_fn(str(path), text)
    except (OSError, SyntaxError, UnicodeDecodeError) as exc:
        report["error"] = f"{type(exc).__name__}: {exc}"[:200]
        return report
    known_targets = known_targets or set()
    report["flagged"] = len(candidates)
    report["known"] = sum(
        1 for c in candidates if (c.class_name, c.function) in known_targets)
    report["functions"] = sorted({f"{c.class_name}.{c.function}"
                                   for c in candidates})
    report["hit"] = any(c.class_name == case["class"]
                        and c.function == case["function"]
                        for c in candidates)
    return report


def run_bench(manifest: Path, repo: Path = ROOT, limit: int = 0,
              keep: bool = False, scan_fn=scan_text) -> dict:
    cases = load_manifest(manifest)
    if limit:
        cases = cases[:limit]
    workroot = repo / "tmp" / "issue_bench"
    known_by_file: dict[str, set[tuple[str, str]]] = {}
    for case in cases:
        known_by_file.setdefault(case["path"], set()).add(
            (case["class"], case["function"]))
    results = []
    for case in cases:
        workdir = workroot / case["id"].replace(":", "_").replace(".", "_")
        _remove_worktree(repo, workdir)
        added = _run(["git", "worktree", "add", "--detach", str(workdir),
                      case["base_commit"]], repo)
        if added.returncode != 0:
            results.append({"id": case["id"], "hit": False, "flagged": 0,
                            "functions": [],
                            "error": "worktree: " + (added.stderr or "")[-160:]})
            continue
        try:
            results.append(run_case(
                case, repo, workdir, scan_fn,
                known_by_file.get(case["path"], set())))
        finally:
            if not keep:
                _remove_worktree(repo, workdir)
    return {"manifest": str(manifest), "summary": summarize(results),
            "results": results}


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--manifest",
                        default=str(ROOT / "data" / "issue_bench"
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
