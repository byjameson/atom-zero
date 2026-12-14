"""v49: DAgger rows on student states appended to the v47 mix."""
from __future__ import annotations

import argparse
import hashlib
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
BASE = ROOT / "data" / "terminal_tool_v47" / "train_mix.jsonl"
DAGGER = ROOT / "data" / "terminal_tool_v49" / "dagger_rows.jsonl"
OUT_DIR = ROOT / "data" / "terminal_tool_v49"


def read_rows(path: Path) -> list[dict]:
    return [json.loads(line) for line in
            path.read_text(encoding="utf-8").splitlines() if line.strip()]


def sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def rel(path: Path) -> str:
    return path.resolve().relative_to(ROOT).as_posix()


def verify(row: dict, label: str) -> None:
    serialized = json.dumps(row).lower()
    if "terminal-bench" in serialized or "terminal_bench" in serialized:
        raise SystemExit(f"{label}: forbidden benchmark string")
    assistant = row["messages"][1]["content"]
    if assistant.count("```") != 2:
        raise SystemExit(f"{label}: not exactly one fence")
    command = assistant.split("```")[1]
    command = command.split("\n", 1)[1] if "\n" in command else ""
    if not command.strip():
        raise SystemExit(f"{label}: empty command")


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out-dir", default=str(OUT_DIR))
    args = parser.parse_args(argv)
    out = Path(args.out_dir)

    base = read_rows(BASE)
    dagger = read_rows(DAGGER)
    if len(base) != 368:
        raise SystemExit(f"expected 368 base rows, got {len(base)}")
    if not dagger:
        raise SystemExit("no dagger rows")
    for index, row in enumerate(dagger):
        verify(row, f"dagger {index}")
        if row.get("source") != "dagger_3b_v41":
            raise SystemExit(f"dagger {index}: bad source")

    train = [dict(row) for row in base]
    train.extend(dict(row) for row in dagger)
    path = out / "train_mix.jsonl"
    path.write_text("".join(json.dumps(row, ensure_ascii=False) + "\n"
                            for row in train),
                    encoding="utf-8", newline="\n")
    sha = sha256(path)
    manifest = {
        "version": "v49-dagger-mix",
        "created_at": __import__("time").strftime(
            "%Y-%m-%dT%H:%M:%SZ", __import__("time").gmtime()),
        "base_mix": rel(BASE),
        "base_rows": len(base),
        "dagger_rows": len(dagger),
        "dagger_source": rel(DAGGER),
        "dagger_sha256": sha256(DAGGER),
        "rows": len(train),
        "sha256": sha,
        "recipe": {
            "base": "byjameson/atom-zero-1.5b",
            "init_adapter": "tmp/hf_v44b/v44_1p5b/adapter",
            "kl_ref": "tmp/hf_v44b/v44_1p5b/adapter",
            "steps": 300, "seq": 512, "batch": 1, "grad_accum": 8,
            "lr": 2e-5, "warmup": 20, "rank": 32, "alpha": 64,
            "kl_beta": 0.2, "kl_temp": 2.0, "seed": 78,
            "load_4bit": True, "hardware": "free Colab T4",
        },
    }
    (out / "train_mix_manifest.json").write_text(
        json.dumps(manifest, indent=2) + "\n", encoding="utf-8")
    print(json.dumps({"rows": len(train), "sha256": sha,
                      "dagger_rows": len(dagger)}, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
