"""Local fallback for the frozen v24 recipe.

Used when the free Kaggle GPU stayed queued. Writes to
``tmp/kaggle_v24_out/{arith,ab}`` so the evaluation chain picks the adapters up
unchanged.

Frozen command (must stay identical to the pre-registration):
  A:  arith_mix, 600 steps, seed 24, init s23, rank 32, alpha 64,
      lr 4e-5, KL ref s23, beta 0.2, temp 2.0
  AB: date_mix, 600 steps, seed 30, init A, same KL settings
"""
from __future__ import annotations

import hashlib
import json
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
S23 = ROOT / "tmp" / "v11b_s23_local"
OUT = ROOT / "tmp" / "kaggle_v24_out"
V11_SHA = "62e04bd916bfead2174d6f7d76ec730c0cfbf2ad452114a24e3b06c63915fc1e"
EXPECTED = {
    "data/skills_v24/arith_mix.jsonl":
        "4698e09e4fb42e2f8dca8a70957199306a48f25e0ac43fec4b9cd38c2df7641d",
    "data/skills_v24/date_mix.jsonl":
        "988aace9df55ae299a447c205de64fe57b3cc1682f8c8442777545520e876566",
}


def sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with Path(path).open("rb") as handle:
        for block in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(block)
    return digest.hexdigest()


assert sha256(S23 / "adapter_model.safetensors") == V11_SHA
for name, expected in EXPECTED.items():
    actual = sha256(ROOT / name)
    assert actual == expected, f"{name}: {actual}"


def train(name: str, data: str, seed: int, init: Path) -> Path:
    out = OUT / name
    cmd = [
        sys.executable, "research/train_sft_lora.py",
        "--base", "byjameson/atom-zero-1.5b",
        "--data", data, "--out", str(out),
        "--steps", "600", "--seq", "512", "--batch", "1",
        "--grad-accum", "8", "--lr", "4e-5", "--warmup", "20",
        "--dropout", "0.05", "--rank", "32", "--alpha", "64",
        "--seed", str(seed), "--load-4bit",
        "--init-adapter", str(init), "--kl-ref", str(S23),
        "--kl-beta", "0.2", "--kl-temp", "2.0",
        "--log-every", "20", "--save-every", "300",
    ]
    print("+", " ".join(cmd), flush=True)
    subprocess.run(cmd, cwd=ROOT, check=True)
    adapter = out / "adapter"
    assert (adapter / "adapter_model.safetensors").is_file()
    print(name, "sha", sha256(adapter / "adapter_model.safetensors"),
          flush=True)
    return adapter


def main() -> int:
    arith = train("arith", "data/skills_v24/arith_mix.jsonl", 24, S23)
    ab = train("ab", "data/skills_v24/date_mix.jsonl", 30, arith)
    try:
        commit = subprocess.check_output(
            ["git", "rev-parse", "HEAD"], cwd=ROOT, text=True).strip()
    except Exception:
        commit = ""
    summary = {
        "recipe": "v24 local fallback (frozen recipe)",
        "git_commit": commit,
        "trainer_sha256": sha256(ROOT / "research" / "train_sft_lora.py"),
        "v11_sha": V11_SHA,
        "mixes": EXPECTED,
        "arith_adapter": sha256(arith / "adapter_model.safetensors"),
        "ab_adapter": sha256(ab / "adapter_model.safetensors"),
    }
    (OUT / "skill_v24_summary.json").write_text(
        json.dumps(summary, indent=2) + "\n", encoding="utf-8")
    print("SKILL_V24_LOCAL_DONE", json.dumps(summary), flush=True)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
