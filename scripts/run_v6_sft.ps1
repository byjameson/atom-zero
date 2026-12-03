param(
  [string]$Base = "checkpoints/atom-zero-300m-v6",
  [string]$Out = "checkpoints/atom-zero-300m-v6-sft",
  [int]$Steps = 1000,
  [string]$Device = "cuda",
  [int]$Seed = 23,
  [string]$Result = "research/results/sft300_v6base.json",
  [string]$Comparison = "research/results/sft300_v6base_compare.json"
)

$ErrorActionPreference = "Stop"
$root = (Resolve-Path (Join-Path $PSScriptRoot "..")).Path
Set-Location $root
$env:PYTHONPATH = "src;."

foreach ($name in @("model.pt", "chat_en_bpe8k.json")) {
  $path = Join-Path $Base $name
  if (-not (Test-Path $path)) {
    throw "missing $path; run modal_strip_v6.py and download the base first"
  }
}
if (Test-Path $Out) {
  throw "$Out already exists; remove it or pass a fresh -Out"
}

$started = Get-Date
python research/finetune_copy_control.py `
  --base $Base `
  --train data/sft_300m_v4/train.jsonl `
  --eval data/sft_300m_v4/eval_heldout.jsonl `
  --out $Out `
  --steps $Steps --lr 2e-6 --batch-size 1 --max-seq 256 `
  --content-weight 2.0 --seed $Seed --freeze first-half `
  --cache-dir data/pretok/sft_v4 --device $Device `
  --result $Result `
  --comparison $Comparison
$elapsed = (Get-Date) - $started
Write-Output ("SFT finished in {0:N1} min" -f $elapsed.TotalMinutes)
