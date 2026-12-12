import hashlib
import json
import os
import subprocess
import sys
from pathlib import Path

WORK = Path("/kaggle/working")
REPO = WORK / "atom-zero"
if str(REPO) not in sys.path:
    sys.path.insert(0, str(REPO))

V11_SHA = "62e04bd916bfead2174d6f7d76ec730c0cfbf2ad452114a24e3b06c63915fc1e"
ARITH_MIX = "data/skills_v23/arith_mix.jsonl"
DATE_MIX = "data/skills_v23/date_mix.jsonl"
CONTROL_MIX = "data/skills_v23/control_mix.jsonl"
EXPECTED = {
    ARITH_MIX: "f5e865a6596a2ca1e7bdf0b3489ec68684ea3319adf8f65c1850806feb68fe86",
    DATE_MIX: "3fb06508366380e264e9aa6cb1e666c4ef26bc4a918dc9372533f9f4fd29241d",
    CONTROL_MIX: "ebbd2199982e87b65e32fb925714cc34c939c24a8a18758e240fdef67bb0c5d4",
}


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
assert (S23 / "adapter_model.safetensors").is_file()
actual = sha256(S23 / "adapter_model.safetensors")
print("s23 adapter sha", actual, flush=True)
assert actual == V11_SHA, f"s23 mismatch: {actual}"

for path, expected in EXPECTED.items():
    assert Path(path).is_file(), f"missing {path}"
    actual = sha256(path)
    rows = sum(1 for line in Path(path).open(encoding="utf-8")
               if line.strip())
    print(path, "rows", rows, "sha", actual, flush=True)
    assert actual == expected, f"{path} sha mismatch: {actual}"


def train(name: str, data: str, seed: int, init: Path | None = None) -> Path:
    out = WORK / name
    cmd = [sys.executable, "research/train_sft_lora.py",
           "--base", "byjameson/atom-zero-1.5b",
           "--data", data, "--out", str(out),
           "--steps", "600", "--seq", "512", "--batch", "1",
           "--grad-accum", "8", "--lr", "4e-5", "--warmup", "20",
           "--dropout", "0.05", "--rank", "32", "--alpha", "64",
           "--seed", str(seed), "--load-4bit",
           "--init-adapter", str(init or S23), "--kl-ref", str(S23),
           "--kl-beta", "0.2", "--kl-temp", "2.0",
           "--log-every", "20", "--save-every", "300"]
    run(cmd)
    adapter = out / "adapter"
    assert (adapter / "adapter_model.safetensors").is_file()
    print(name, "adapter sha",
          sha256(adapter / "adapter_model.safetensors"), flush=True)
    return adapter


arith = train("arith", ARITH_MIX, 23)
ab = train("ab", DATE_MIX, 29, init=arith)
control = train("control", CONTROL_MIX, 23)

summary = {
    "v11_sha": V11_SHA,
    "mixes": EXPECTED,
    "arith_adapter": sha256(arith / "adapter_model.safetensors"),
    "ab_adapter": sha256(ab / "adapter_model.safetensors"),
    "control_adapter": sha256(control / "adapter_model.safetensors"),
}
(WORK / "skill_v23_summary.json").write_text(
    json.dumps(summary, indent=2) + "\n", encoding="utf-8")
print("SKILL_V23_DONE", json.dumps(summary, ensure_ascii=False), flush=True)
