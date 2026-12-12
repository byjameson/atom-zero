"""Baseline for the v26 time-arithmetic failure cluster."""
from __future__ import annotations

import argparse
import json
import re
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
for path in (ROOT, ROOT / "src"):
    if str(path) not in sys.path:
        sys.path.insert(0, str(path))

from atomzero.verifier_pipeline import _generate, _load  # noqa: E402

TIME_RE = re.compile(r"(\d{1,2}):(\d{2})")


def extract(answer: str) -> str | None:
    text = (answer or "").strip()
    marker = text.lower().rfind("answer:")
    if marker >= 0:
        text = text[marker + len("answer:"):].strip()
    match = TIME_RE.search(text)
    if not match:
        return None
    hours, mins = int(match.group(1)), int(match.group(2))
    if 0 <= hours <= 23 and 0 <= mins <= 59:
        return f"{hours:02d}:{mins:02d}"
    return None


def load_rows(path: Path) -> list[dict]:
    return [json.loads(line) for line in path.read_text(encoding="utf-8")
            .splitlines() if line.strip()]


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--data-dir", default=str(ROOT / "data" / "skills_v26"))
    parser.add_argument("--adapter",
                        default="byjameson/atom-zero-1.5b-instruction-v11b-s23")
    parser.add_argument("--out", required=True)
    args = parser.parse_args(argv)

    data = Path(args.data_dir)
    rows = {
        "discovery": load_rows(data / "discovery.jsonl"),
        "holdout15": load_rows(data / "holdout15.jsonl"),
    }
    print("loading ...", flush=True)
    model, tokenizer = _load(
        "byjameson/atom-zero-1.5b", {"base": args.adapter}, "cuda", False)
    report = {"adapter": args.adapter, "skills": {}}
    for name, skill_rows in rows.items():
        results = []
        for index, row in enumerate(skill_rows):
            output = _generate(model, tokenizer, "base", row["prompt"], 64)
            final = extract(output)
            ok = final == row["check"]["value"]
            results.append({"id": row["id"], "prompt": row["prompt"],
                            "output": output, "final": final,
                            "expected": row["check"]["value"],
                            "passed": bool(ok)})
            print(f"[{name} {index + 1}/{len(skill_rows)}] "
                  f"{'PASS' if ok else 'fail'} {row['id']} "
                  f"final={final!r} expected={row['check']['value']}",
                  flush=True)
        passed = sum(item["passed"] for item in results)
        report["skills"][name] = {
            "total": len(results), "passed": passed,
            "rate": round(passed / len(results), 4), "rows": results,
        }
    out = Path(args.out)
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(report, indent=2, ensure_ascii=False) + "\n",
                   encoding="utf-8")
    print(json.dumps({name: {"passed": value["passed"],
                             "total": value["total"],
                             "rate": value["rate"]}
                      for name, value in report["skills"].items()},
                     indent=2), flush=True)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
