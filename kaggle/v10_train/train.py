import json
import os
import shutil
import subprocess
import sys
from pathlib import Path

WORK = Path("/kaggle/working")
REPO = WORK / "atom-zero"
INPUT_ROOT = Path("/kaggle/input")
HOLDOUT27 = "data/instruction_holdout27.jsonl"
HOLDOUT28 = "data/instruction_holdout28.jsonl"


def find_input(name):
    hits = sorted(p for p in INPUT_ROOT.rglob(name) if p.is_file())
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
     "transformers>=4.46,<4.47", "peft>=0.13,<0.14", "accelerate",
     "bitsandbytes", "huggingface_hub>=0.23,<2.0"])

S61_CONFIG = find_input("s61_adapter_config.json")
S61_MODEL = find_input("s61_adapter_model.safetensors")
V9_CONFIG = find_input("v9s23_adapter_config.json")
V9_MODEL = find_input("v9s23_adapter_model.safetensors")
S61 = WORK / "s61"
V9 = WORK / "v9s23"
for dest, config, model in ((S61, S61_CONFIG, S61_MODEL),
                            (V9, V9_CONFIG, V9_MODEL)):
    dest.mkdir(parents=True, exist_ok=True)
    shutil.copyfile(config, dest / "adapter_config.json")
    shutil.copyfile(model, dest / "adapter_model.safetensors")

ALLOWED = {
    "base_model_name_or_path", "bias", "fan_in_fan_out", "inference_mode",
    "init_lora_weights", "lora_alpha", "lora_dropout", "modules_to_save",
    "peft_type", "r", "target_modules", "task_type", "use_dora",
    "use_rslora",
}
for path in (S61 / "adapter_config.json", V9 / "adapter_config.json"):
    data = json.loads(path.read_text(encoding="utf-8"))
    data = {key: value for key, value in data.items() if key in ALLOWED}
    path.write_text(json.dumps(data, indent=2) + "\n", encoding="utf-8")

MIX = Path("data/instruction_rejection_v10/train_mix.jsonl")
assert MIX.is_file(), f"missing {MIX}"
rows = sum(1 for line in MIX.open(encoding="utf-8") if line.strip())
print("v10 mix rows", rows, flush=True)
assert rows >= 2500
assert Path(HOLDOUT27).is_file(), f"missing {HOLDOUT27}"
assert Path(HOLDOUT28).is_file(), f"missing {HOLDOUT28}"

OUT = WORK / "instruction_rejection_v10_s31"
run([sys.executable, "research/train_sft_lora.py",
     "--base", "byjameson/atom-zero-1.5b",
     "--data", str(MIX), "--out", str(OUT),
     "--steps", "600", "--seq", "512", "--batch", "1",
     "--grad-accum", "8", "--lr", "5e-5", "--warmup", "20",
     "--dropout", "0.05", "--rank", "32", "--alpha", "64",
     "--seed", "31", "--load-4bit",
     "--init-adapter", str(V9), "--kl-ref", str(V9),
     "--kl-beta", "0.4", "--kl-temp", "2.0",
     "--log-every", "20", "--save-every", "200"])
ADAPTER = OUT / "adapter"
assert (ADAPTER / "adapter_model.safetensors").is_file()

for number, holdout, names in (
        (27, HOLDOUT27, (("v10s31", ADAPTER),)),
        (28, HOLDOUT28, (("s61", S61), ("v10s31", ADAPTER)))):
    for name, adapter in names:
        run([sys.executable, "research/instruction_rejection_eval.py",
             "--base", "byjameson/atom-zero-1.5b",
             "--adapter", str(adapter), "--device", "cuda",
             "--max-new", "128", "--holdout", holdout,
             "--unknown-v2", "--guards",
             "--out", str(WORK / f"eval{number}_{name}.json")])
        data = json.loads((WORK / f"eval{number}_{name}.json").read_text(
            encoding="utf-8"))
        summary = {
            "run": name,
            "holdout": {key: data["holdout"][key]
                        for key in ("passed", "total", "rate", "by_type")},
            "guards": {key: {"passed": item["passed"], "total": item["total"]}
                       for key, item in data.get("guards", {}).items()},
        }
        (WORK / f"summary{number}_{name}.json").write_text(
            json.dumps(summary, indent=2) + "\n", encoding="utf-8")
        print(json.dumps(summary), flush=True)

print("INSTRUCTION_V10_DONE", flush=True)
