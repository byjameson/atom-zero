# Evaluate and post-train the recovered 300M pilot.
$ErrorActionPreference = "Stop"
$root = Split-Path -Parent $PSScriptRoot
Set-Location $root
$env:PYTHONPATH = "$root;$root\src"
$env:PYTHONIOENCODING = "utf-8"

$checkpoint = "dist/vastai/manual/atom-zero-300m-pilot"
$tokenizer = "checkpoints/atom-zero-150m-crisis-topup-v1/chat_en_bpe8k.json"

if (-not (Test-Path "$checkpoint/model.pt")) {
    throw "300M checkpoint missing: $checkpoint/model.pt"
}

python research/eval_pretrain.py `
    --checkpoint $checkpoint `
    --tokenizer $tokenizer `
    --windows 64 --device cuda `
    --out research/results/eval300_pretrain.json

python research/sft_300m.py `
    --checkpoint $checkpoint `
    --out checkpoints/atom-zero-300m-crisis-topup `
    --steps 2090 --lr 5e-6 --batch-size 1 --max-seq 256 --seed 23 `
    --freeze first-half --cache-dir data/pretok/crisis300_v1 --gate
