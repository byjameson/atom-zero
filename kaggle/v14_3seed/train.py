import hashlib
import json
import os
import shutil
import subprocess
import sys
from pathlib import Path

WORK = Path("/kaggle/working")
REPO = WORK / "atom-zero"
if str(REPO) not in sys.path:
    sys.path.insert(0, str(REPO))
MIX = Path("data/instruction_rejection_v14/train_mix.jsonl")
MIX_ROWS = 5886
MIX_SHA = "b099c38b3e1bee069c579a8d184a3ce25c9bb01575c7101056a93ad6214497ee"
HOLDOUT = "data/instruction_holdout38.jsonl"
SEEDS = (13, 17, 23)
S23_SHA = "62e04bd916bfead2174d6f7d76ec730c0cfbf2ad452114a24e3b06c63915fc1e"


def run(cmd):
    print("+", " ".join(str(part) for part in cmd), flush=True)
    subprocess.run([str(part) for part in cmd], check=True)


def sha256(path):
    digest = hashlib.sha256()
    with Path(path).open("rb") as handle:
        for block in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(block)
    return digest.hexdigest()


if not (REPO / ".git").exists():
    run(["git", "clone", "--depth", "1",
         "https://github.com/byjameson/atom-zero.git", str(REPO)])
os.chdir(REPO)
if str(REPO) not in sys.path:
    sys.path.insert(0, str(REPO))

run([sys.executable, "-m", "pip", "install", "-q", "--upgrade",
     "transformers>=4.46,<4.47", "peft>=0.13,<0.14", "accelerate",
     "bitsandbytes", "huggingface_hub>=0.23,<2.0"])

from huggingface_hub import snapshot_download  # noqa: E402

S23 = Path(snapshot_download(
    "byjameson/atom-zero-1.5b-instruction-v11b-s23",
    local_dir=str(WORK / "v11b_s23")))
assert (S23 / "adapter_model.safetensors").is_file(), "missing s23 adapter"
actual = sha256(S23 / "adapter_model.safetensors")
print("s23 adapter sha", actual, flush=True)
assert actual == S23_SHA, f"s23 adapter sha mismatch: {actual}"

assert MIX.is_file(), f"missing {MIX}"
rows = sum(1 for line in MIX.open(encoding="utf-8") if line.strip())
print("v14 mix rows", rows, flush=True)
assert rows == MIX_ROWS, f"v14 mix rows {rows} != {MIX_ROWS}"
actual_mix = sha256(MIX)
print("v14 mix sha", actual_mix, flush=True)
assert actual_mix == MIX_SHA, f"v14 mix sha mismatch: {actual_mix}"
assert Path(HOLDOUT).is_file(), f"missing {HOLDOUT}"


def train(seed: int) -> Path:
    out = WORK / f"instruction_rejection_v14_s{seed}"
    run([sys.executable, "research/train_sft_lora.py",
         "--base", "byjameson/atom-zero-1.5b",
         "--data", str(MIX), "--out", str(out),
         "--steps", "800", "--seq", "512", "--batch", "1",
         "--grad-accum", "8", "--lr", "4e-5", "--warmup", "20",
         "--dropout", "0.05", "--rank", "32", "--alpha", "64",
         "--seed", str(seed), "--load-4bit",
         "--init-adapter", str(S23), "--kl-ref", str(S23),
         "--kl-beta", "0.2", "--kl-temp", "2.0",
         "--log-every", "20", "--save-every", "200"])
    adapter = out / "adapter"
    assert (adapter / "adapter_model.safetensors").is_file()
    return adapter


def evaluate(seed: int, adapter: Path) -> dict:
    out = WORK / f"eval38_v14_s{seed}.json"
    run([sys.executable, "research/instruction_rejection_eval.py",
         "--base", "byjameson/atom-zero-1.5b",
         "--adapter", str(adapter), "--device", "cuda",
         "--max-new", "128", "--holdout", HOLDOUT,
         "--unknown-v2", "--unknown-patterns-file",
         "data/unknown_patterns_v11_rescore.json", "--guards",
         "--out", str(out)])
    data = json.loads(out.read_text(encoding="utf-8"))
    summary = {
        "run": f"v14_s{seed}",
        "holdout": {key: data["holdout"][key]
                    for key in ("passed", "total", "rate", "by_type")},
        "guards": {key: {"passed": item["passed"], "total": item["total"]}
                   for key, item in data.get("guards", {}).items()},
    }
    print(json.dumps(summary), flush=True)
    return summary


# Seed-13 formal screen.
adapter13 = train(13)
evaluate(13, adapter13)

from research.v14_screen_decision import decide  # noqa: E402

baseline = json.loads(Path(
    "research/results/eval38_v11b_s23.json").read_text(encoding="utf-8"))
candidate = json.loads((WORK / "eval38_v14_s13.json").read_text(
    encoding="utf-8"))
screen = decide(candidate, baseline)
(WORK / "instruction_v14_stage1.json").write_text(
    json.dumps(screen, indent=2, ensure_ascii=False) + "\n",
    encoding="utf-8")
print("V14_STAGE1", json.dumps(screen, ensure_ascii=False), flush=True)
if not screen["passed"]:
    print("V14_STAGE1_NOGO", flush=True)
    print("INSTRUCTION_V14_3SEED_DONE_STAGE1_NOGO", flush=True)
    raise SystemExit(0)

for seed in (17, 23):
    evaluate(seed, train(seed))

print("INSTRUCTION_V14_3SEED_DONE", flush=True)
