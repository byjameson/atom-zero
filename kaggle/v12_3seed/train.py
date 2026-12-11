import hashlib
import json
import os
import shutil
import subprocess
import sys
from pathlib import Path

WORK = Path("/kaggle/working")
REPO = WORK / "atom-zero"
INPUT_ROOT = Path("/kaggle/input")
HOLDOUT_FORMAL = "data/instruction_holdout36.jsonl"
HOLDOUT_DIAG = "data/instruction_holdout35.jsonl"
MIX = Path("data/instruction_rejection_v11/train_mix.jsonl")
SEEDS = (13, 17, 23)
S23_SHA = "62e04bd916bfead2174d6f7d76ec730c0cfbf2ad452114a24e3b06c63915fc1e"


def find_input(name):
    hits = sorted(p for p in INPUT_ROOT.rglob(name) if p.is_file())
    print(f"found {name}: {[str(h) for h in hits]}", flush=True)
    assert hits, f"missing {name} under {INPUT_ROOT}"
    return hits[0]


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

S61_CONFIG = find_input("s61_adapter_config.json")
S61_MODEL = find_input("s61_adapter_model.safetensors")
S61 = WORK / "s61"
S61.mkdir(parents=True, exist_ok=True)
shutil.copyfile(S61_CONFIG, S61 / "adapter_config.json")
shutil.copyfile(S61_MODEL, S61 / "adapter_model.safetensors")

ALLOWED = {
    "base_model_name_or_path", "bias", "fan_in_fan_out", "inference_mode",
    "init_lora_weights", "lora_alpha", "lora_dropout", "modules_to_save",
    "peft_type", "r", "target_modules", "task_type", "use_dora",
    "use_rslora",
}
data = json.loads((S61 / "adapter_config.json").read_text(encoding="utf-8"))
data = {key: value for key, value in data.items() if key in ALLOWED}
(S61 / "adapter_config.json").write_text(
    json.dumps(data, indent=2) + "\n", encoding="utf-8")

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
print("v12 mix rows", rows, flush=True)
assert rows == 3517, f"v12 mix rows {rows} != 3517"
assert Path(HOLDOUT_FORMAL).is_file(), f"missing {HOLDOUT_FORMAL}"
assert Path(HOLDOUT_DIAG).is_file(), f"missing {HOLDOUT_DIAG}"

for seed in SEEDS:
    out = WORK / f"instruction_rejection_v12b_s{seed}"
    run([sys.executable, "research/train_sft_lora.py",
         "--base", "byjameson/atom-zero-1.5b",
         "--data", str(MIX), "--out", str(out),
         "--steps", "600", "--seq", "512", "--batch", "1",
         "--grad-accum", "8", "--lr", "5e-5", "--warmup", "20",
         "--dropout", "0.05", "--rank", "32", "--alpha", "64",
         "--seed", str(seed), "--load-4bit",
         "--init-adapter", str(S23), "--kl-ref", str(S23),
         "--kl-beta", "0.4", "--kl-temp", "2.0",
         "--log-every", "20", "--save-every", "200"])
    assert (out / "adapter" / "adapter_model.safetensors").is_file()

for label, holdout in (("36", HOLDOUT_FORMAL), ("35", HOLDOUT_DIAG)):
    for name, adapter in (("s61", S61),
                          *((f"v11b_s{seed}",
                             WORK / f"instruction_rejection_v12b_s{seed}" / "adapter")
                            for seed in SEEDS)):
        run([sys.executable, "research/instruction_rejection_eval.py",
             "--base", "byjameson/atom-zero-1.5b",
             "--adapter", str(adapter), "--device", "cuda",
             "--max-new", "128", "--holdout", holdout,
             "--unknown-v2", "--unknown-patterns-file",
             "data/unknown_patterns_v11_rescore.json", "--guards",
             "--out", str(WORK / f"eval{label}_{name}.json")])
        data = json.loads((WORK / f"eval{label}_{name}.json").read_text(
            encoding="utf-8"))
        summary = {
            "run": name,
            "holdout": {key: data["holdout"][key]
                        for key in ("passed", "total", "rate", "by_type")},
            "guards": {key: {"passed": item["passed"], "total": item["total"]}
                       for key, item in data.get("guards", {}).items()},
        }
        (WORK / f"summary{label}_{name}.json").write_text(
            json.dumps(summary, indent=2) + "\n", encoding="utf-8")
        print(json.dumps(summary), flush=True)

print("INSTRUCTION_V12_3SEED_DONE", flush=True)
