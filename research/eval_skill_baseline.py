"""Measure the base 1.5B adapter on the v23 skill holdouts.

This is the teacher-free baseline for two narrow skills:
  arith: two-step arithmetic with a whole-number answer;
  date:  day/week offset with an ISO date answer.

The score is strict final-answer matching, not substring matching. No teacher
model or teacher prompt is used at inference.
"""
from __future__ import annotations

import argparse
import json
import re
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))
SRC = ROOT / "src"
if str(SRC) not in sys.path:
    sys.path.insert(0, str(SRC))

from atomzero.verifier_pipeline import _generate, _load  # noqa: E402

INTEGER_RE = re.compile(r"\s*[\"']?(-?\d+)[\"']?\s*\.?\s*$")
DATE_RE = re.compile(r"\s*[\"']?(\d{4}-\d{2}-\d{2})[\"']?\s*$")


def score(row: dict, answer: str) -> bool:
    kind = row.get("check", {}).get("kind")
    value = row.get("check", {}).get("value")
    text = (answer or "").strip()
    if kind == "integer":
        match = INTEGER_RE.fullmatch(text)
        return bool(match and int(match.group(1)) == int(value))
    if kind == "iso_date":
        match = DATE_RE.fullmatch(text)
        return bool(match and match.group(1) == value)
    return False


def load_rows(path: Path) -> list[dict]:
    return [json.loads(line) for line in path.read_text(encoding="utf-8")
            .splitlines() if line.strip()]


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--data-dir", default=str(ROOT / "data" / "skills_v23"))
    parser.add_argument("--base", default="byjameson/atom-zero-1.5b")
    parser.add_argument(
        "--base-adapter",
        default="byjameson/atom-zero-1.5b-instruction-v11b-s23")
    parser.add_argument("--device", default="cuda")
    parser.add_argument("--max-new", type=int, default=64)
    parser.add_argument("--limit", type=int, default=0)
    parser.add_argument("--out", required=True)
    args = parser.parse_args(argv)

    data = Path(args.data_dir)
    rows = {
        "arith": load_rows(data / "arith_holdout.jsonl"),
        "date": load_rows(data / "date_holdout.jsonl"),
    }
    if args.limit:
        rows = {name: values[:args.limit] for name, values in rows.items()}

    print(f"loading {args.base_adapter} on {args.device} ...", flush=True)
    started = time.time()
    model, tokenizer = _load(
        args.base, {"base": args.base_adapter}, args.device, False)
    print(f"loaded in {time.time() - started:.1f}s", flush=True)

    report = {"base_adapter": args.base_adapter, "skills": {}}
    for name, skill_rows in rows.items():
        results = []
        for index, row in enumerate(skill_rows):
            answer = _generate(model, tokenizer, "base", row["prompt"],
                               args.max_new)
            ok = score(row, answer)
            results.append({
                "id": row["id"], "template": row["template"],
                "prompt": row["prompt"], "answer": answer,
                "expected": row["answer"], "passed": bool(ok),
            })
            print(f"[{name} {index + 1}/{len(skill_rows)}] "
                  f"{'PASS' if ok else 'fail'} {row['id']} "
                  f"got={answer[:40]!r} expected={row['answer']}",
                  flush=True)
        by_template = {}
        for item in results:
            bucket = by_template.setdefault(item["template"],
                                            {"passed": 0, "total": 0})
            bucket["total"] += 1
            bucket["passed"] += int(item["passed"])
        passed = sum(item["passed"] for item in results)
        report["skills"][name] = {
            "passed": passed,
            "total": len(results),
            "rate": round(passed / len(results), 4) if results else 0.0,
            "by_template": by_template,
            "rows": results,
        }

    report["elapsed_seconds"] = round(time.time() - started, 1)
    out = Path(args.out)
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(report, indent=2, ensure_ascii=False) + "\n",
                   encoding="utf-8")
    print(json.dumps({
        name: {key: value[key] for key in ("passed", "total", "rate",
                                           "by_template")}
        for name, value in report["skills"].items()
    }, indent=2), flush=True)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
