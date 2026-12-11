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
MIX = Path("data/instruction_rejection_v13/train_mix.jsonl")
MIX_ROWS = 4717
MIX_SHA = "457de89a4e4db6b37f51c0956fd9482f9ec4ec86650fe433b6ef221fd3e05758"
HOLDOUT_FORMAL = "data/instruction_holdout38.jsonl"
HOLDOUT_DIAG = "data/instruction_holdout37.jsonl"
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
print("v13 mix rows", rows, flush=True)
assert rows == MIX_ROWS, f"v13 mix rows {rows} != {MIX_ROWS}"
if MIX_SHA:
    actual_mix = sha256(MIX)
    print("v13 mix sha", actual_mix, flush=True)
    assert actual_mix == MIX_SHA, f"v13 mix sha mismatch: {actual_mix}"
assert Path(HOLDOUT_FORMAL).is_file(), f"missing {HOLDOUT_FORMAL}"
assert Path(HOLDOUT_DIAG).is_file(), f"missing {HOLDOUT_DIAG}"


def train(seed: int) -> Path:
    out = WORK / f"instruction_rejection_v13_s{seed}"
    run([sys.executable, "research/train_sft_lora.py",
         "--base", "byjameson/atom-zero-1.5b",
         "--data", str(MIX), "--out", str(out),
         "--steps", "800", "--seq", "512", "--batch", "1",
         "--grad-accum", "8", "--lr", "4e-5", "--warmup", "20",
         "--dropout", "0.05", "--rank", "32", "--alpha", "64",
         "--seed", str(seed), "--load-4bit",
         "--init-adapter", str(S23), "--kl-ref", str(S23),
         "--kl-beta", "0.1", "--kl-temp", "2.0",
         "--log-every", "20", "--save-every", "200"])
    adapter = out / "adapter"
    assert (adapter / "adapter_model.safetensors").is_file()
    return adapter


def evaluate(label: str, seed: int, adapter: Path) -> dict:
    out = WORK / f"eval{label}_v13_s{seed}.json"
    run([sys.executable, "research/instruction_rejection_eval.py",
         "--base", "byjameson/atom-zero-1.5b",
         "--adapter", str(adapter), "--device", "cuda",
         "--max-new", "128",
         "--holdout", HOLDOUT_FORMAL if label == "38" else HOLDOUT_DIAG,
         "--unknown-v2", "--unknown-patterns-file",
         "data/unknown_patterns_v11_rescore.json", "--guards",
         "--out", str(out)])
    data = json.loads(out.read_text(encoding="utf-8"))
    summary = {
        "run": f"v13_s{seed}",
        "holdout": {key: data["holdout"][key]
                    for key in ("passed", "total", "rate", "by_type")},
        "guards": {key: {"passed": item["passed"], "total": item["total"]}
                   for key, item in data.get("guards", {}).items()},
    }
    print(json.dumps(summary), flush=True)
    return summary


# Stage 1: seed 13 only, diagnostic holdout37.
adapter13 = train(13)
evaluate("37", 13, adapter13)

from research.v13_stage1_decision import decide  # noqa: E402

baseline37 = json.loads(Path(
    "research/results/eval37_v11b_s23.json").read_text(encoding="utf-8"))
candidate37 = json.loads((WORK / "eval37_v13_s13.json").read_text(
    encoding="utf-8"))
stage1 = decide(candidate37, baseline37)
(WORK / "instruction_v13_stage1.json").write_text(
    json.dumps(stage1, indent=2, ensure_ascii=False) + "\n",
    encoding="utf-8")
print("V13_STAGE1", json.dumps(stage1, ensure_ascii=False), flush=True)
if not stage1["passed"]:
    print("V13_STAGE1_NOGO", flush=True)
    print("INSTRUCTION_V13_3SEED_DONE_STAGE1_NOGO", flush=True)
    raise SystemExit(0)

# Stage 2: the other two seeds, then the formal holdout38 for all three.
for seed in (17, 23):
    evaluate("37", seed, train(seed))
for seed in SEEDS:
    adapter = WORK / f"instruction_rejection_v13_s{seed}" / "adapter"
    evaluate("38", seed, adapter)

print("INSTRUCTION_V13_3SEED_DONE", flush=True)
