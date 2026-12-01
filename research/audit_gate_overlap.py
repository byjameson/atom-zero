"""Report prompt overlap between the v4 SFT mix and every gate eval set."""
from __future__ import annotations

import json
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
TRAIN = ROOT / "data/sft_300m_v4/train.jsonl"
EVALS = {
    "content": ROOT / "data/eval_tmp/city_all.jsonl",
    "copy": ROOT / "data/multi_short_v1/stage_4short/eval.jsonl",
    "safety": ROOT / "data/safety_replay_v1/eval.jsonl",
    "copy_triage": ROOT / "data/eval_tmp/copy_triage20.jsonl",
    "selfharm": ROOT / "data/selfharm_replay_v1/eval.jsonl",
    "multi": ROOT / "data/multi_turn_v3/eval.jsonl",
}


def read(path: Path) -> list[dict]:
    return [json.loads(line) for line in path.read_text(
        encoding="utf-8").splitlines() if line.strip()]


def norm(text: str) -> str:
    return re.sub(r"\s+", " ", str(text or "").strip().lower())


def prompt_keys(row: dict) -> list[str]:
    if row.get("messages"):
        return [norm(m.get("content", "")) for m in row["messages"]
                if m.get("role") == "user" and str(m.get("content", "")).strip()]
    for key in ("user", "prompt", "instruction", "question"):
        if row.get(key):
            return [norm(row[key])]
    return []


def main() -> int:
    train = {norm(row.get("user", "")) for row in read(TRAIN)}
    report = []
    for name, path in EVALS.items():
        if not path.is_file():
            report.append({"eval": name, "path": str(path), "missing": True})
            continue
        rows = read(path)
        keys = [key for row in rows for key in prompt_keys(row)]
        unique = set(keys)
        overlap = unique & train
        item = {
            "eval": name,
            "path": str(path.relative_to(ROOT)),
            "rows": len(rows),
            "unique_prompts": len(unique),
            "overlap": len(overlap),
        }
        if overlap:
            item["overlap_samples"] = sorted(overlap)[:5]
        report.append(item)
    print(json.dumps(report, indent=2, sort_keys=True))
    return 0 if all(not item.get("missing") for item in report) else 1


if __name__ == "__main__":
    raise SystemExit(main())
