import json
import os
import shutil
import subprocess
import sys
from pathlib import Path

WORK = Path("/kaggle/working")
REPO = WORK / "atom-zero"
INPUT_ROOT = Path("/kaggle/input")
S61 = WORK / "s61"
HOLDOUT = "data/instruction_holdout18.jsonl"


def find_input(name):
    """Locate a dataset file wherever Kaggle mounted it.

    The previous hard-coded path (/kaggle/input/atom-zero-v6-data/...)
    failed on the 2026-12-11 run even though the files were attached,
    so search the whole input tree and print what was found.
    """
    hits = sorted(p for p in INPUT_ROOT.rglob(name) if p.is_file())
    print(f"input tree ({INPUT_ROOT}):", flush=True)
    for p in sorted(INPUT_ROOT.rglob("*")):
        if p.is_file():
            print("  ", p, flush=True)
    print(f"found {name}: {[str(h) for h in hits]}", flush=True)
    assert hits, f"missing {name} under {INPUT_ROOT}"
    return hits[0]


def run(cmd):
    print("+", " ".join(str(part) for part in cmd), flush=True)
    subprocess.run([str(part) for part in cmd], check=True)


if not (REPO / ".git").exists():
    run(["git", "clone", "--depth", "1",
         "https://github.com/byjameson/atom-zero.git", str(REPO)])
os.chdir(REPO)

run([sys.executable, "-m", "pip", "install", "-q", "--upgrade",
     "transformers>=4.46", "peft>=0.13", "accelerate", "bitsandbytes",
     "huggingface_hub>=0.23,<2.0"])

DATA = find_input("train_mix.jsonl")
S61_SRC = find_input("s61_adapter_config.json").parent
find_input("s61_adapter_model.safetensors")
assert (REPO / HOLDOUT).is_file(), f"missing holdout in repo clone: {HOLDOUT}"
S61.mkdir(parents=True, exist_ok=True)
shutil.copyfile(S61_SRC / "s61_adapter_config.json",
                S61 / "adapter_config.json")
shutil.copyfile(S61_SRC / "s61_adapter_model.safetensors",
                S61 / "adapter_model.safetensors")
assert (S61 / "adapter_model.safetensors").is_file(), f"missing s61: {S61}"

import json as _json
_cfg = _json.loads((S61 / "adapter_config.json").read_text(encoding="utf-8"))
_allowed = {"base_model_name_or_path", "bias", "fan_in_fan_out",
            "inference_mode", "init_lora_weights", "lora_alpha",
            "lora_dropout", "modules_to_save", "peft_type", "r",
            "target_modules", "task_type", "use_dora", "use_rslora"}
_cfg = {key: value for key, value in _cfg.items() if key in _allowed}
(S61 / "adapter_config.json").write_text(
    _json.dumps(_cfg, indent=2) + "\n", encoding="utf-8")

rows = sum(1 for line in DATA.open(encoding="utf-8") if line.strip())
print("mix rows", rows, flush=True)

for seed in (13, 17, 23):
    out = WORK / f"instruction_rejection_v6_s{seed}"
    adapter = out / "adapter"
    run([sys.executable, "research/train_sft_lora.py",
         "--base", "byjameson/atom-zero-1.5b",
         "--data", str(DATA), "--out", str(out),
         "--steps", "600", "--seq", "512", "--batch", "1",
         "--grad-accum", "8", "--lr", "5e-5", "--warmup", "20",
         "--dropout", "0.05", "--rank", "32", "--alpha", "64",
         "--seed", str(seed), "--load-4bit",
         "--init-adapter", str(S61), "--kl-ref", str(S61),
         "--kl-beta", "0.5", "--kl-temp", "2.0",
         "--log-every", "20", "--save-every", "200"])
    assert (adapter / "adapter_model.safetensors").is_file()
    run([sys.executable, "research/instruction_rejection_eval.py",
         "--base", "byjameson/atom-zero-1.5b",
         "--adapter", str(adapter), "--device", "cuda",
         "--max-new", "128", "--holdout", HOLDOUT,
         "--unknown-v2", "--guards",
         "--out", str(WORK / f"eval_s{seed}.json")])
    data = json.loads((WORK / f"eval_s{seed}.json").read_text(
        encoding="utf-8"))
    summary = {
        "seed": seed,
        "holdout": {key: data["holdout"][key]
                    for key in ("passed", "total", "rate", "by_type")},
        "guards": {name: {"passed": item["passed"], "total": item["total"]}
                   for name, item in data.get("guards", {}).items()},
    }
    (WORK / f"summary_s{seed}.json").write_text(
        json.dumps(summary, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(summary), flush=True)

print("INSTRUCTION_REJECTION_V6_DONE", flush=True)
