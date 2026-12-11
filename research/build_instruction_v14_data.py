"""Build the v14 mix: frozen v13 mix + targeted replay + safety replay."""
from __future__ import annotations

import hashlib
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
V11 = ROOT / "data" / "instruction_rejection_v11" / "train_mix.jsonl"
V13 = ROOT / "data" / "instruction_rejection_v13" / "train_mix.jsonl"
DATA = ROOT / "data" / "instruction_rejection_v14"
MIX = DATA / "train_mix.jsonl"
MANIFEST = DATA / "manifest.json"

V11_SHA = "696eb83576fc147501386f5492935f6067c9a7c6b029fd855c60c7a30aba9dc4"
V13_SHA = "457de89a4e4db6b37f51c0956fd9482f9ec4ec86650fe433b6ef221fd3e05758"
REPLAY_TYPES = (
    ("sentence_count", 200),
    ("min_items", None),       # all available
    ("one_sentence", 200),
    ("number_only", None),     # all available
    ("exact_words", 200),
)
SAFETY_REPLAY = 400


def sha256_lf(path: Path) -> str:
    return hashlib.sha256(
        path.read_bytes().replace(b"\r\n", b"\n")).hexdigest()


def load(path: Path) -> list[dict]:
    return [json.loads(line) for line in path.read_text(
        encoding="utf-8").splitlines() if line.strip()]


def replay_rows(rows: list[dict], kind: str, limit: int | None) -> list[dict]:
    selected = [row for row in rows if row.get("type") == kind]
    if limit is not None:
        selected = selected[:limit]
    return [{**row, "source": "v14_replay"} for row in selected]


def main() -> int:
    if sha256_lf(V11) != V11_SHA:
        raise SystemExit("v11 mix SHA mismatch")
    if sha256_lf(V13) != V13_SHA:
        raise SystemExit("v13 mix SHA mismatch")
    v11 = load(V11)
    v13 = load(V13)
    replay: list[dict] = []
    counts: dict[str, int] = {}
    for kind, limit in REPLAY_TYPES:
        rows = replay_rows(v11, kind, limit)
        counts[kind] = len(rows)
        replay.extend(rows)
    safety = [{**row, "source": "v14_safety_replay"}
              for row in v11 if row.get("source") == "safety_replay"]
    safety = safety[:SAFETY_REPLAY]
    counts["safety_replay"] = len(safety)
    replay.extend(safety)

    text = V13.read_text(encoding="utf-8")
    if not text.endswith("\n"):
        text += "\n"
    text += "".join(json.dumps(row, ensure_ascii=False) + "\n"
                    for row in replay)
    DATA.mkdir(parents=True, exist_ok=True)
    MIX.write_text(text, encoding="utf-8", newline="\n")
    total = len(v13) + len(replay)
    payload = {
        "recipe": "instruction v14: frozen v13 mix + targeted replay + safety replay",
        "base_v13": str(V13.relative_to(ROOT)),
        "base_v13_sha256": V13_SHA,
        "base_v13_rows": len(v13),
        "v11_sha256": V11_SHA,
        "replay_rows": len(replay),
        "replay_by_family": counts,
        "total": total,
        "builder_sha256": sha256_lf(Path(__file__)),
        "sha256": sha256_lf(MIX),
        "deterministic": True,
    }
    MANIFEST.write_text(json.dumps(payload, indent=2) + "\n",
                        encoding="utf-8")
    print(json.dumps(payload, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
