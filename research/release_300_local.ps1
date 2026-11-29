# Build the 3.0.0 docs, stage the 1.5B checkpoint and build PyPI artifacts.
$ErrorActionPreference = "Stop"
$root = Split-Path -Parent $PSScriptRoot
Set-Location $root
$env:PYTHONIOENCODING = "utf-8"
$env:PYTHONPATH = "$root;$root\src"

$gate = "research/results/hf_gate_qwen15_v4s_final.json"
$model = "C:\Users\biris\AppData\Local\Temp\opencode\streamft_smoke\q15-merged-v4s"

python research\build_15b_card.py --gate $gate --version 3.0.0 --weights 2.0.0
python research\build_15b_release_notes.py --gate $gate --version 3.0.0 --weights 2.0.0
python research\build_15b_article.py --gate $gate --version 3.0.0

python research\stage_hf_release.py --model $model --card docs\MODEL_CARD_1.5B.md `
  --version 3.0.0 --weights 2.0.0 --out dist/hf/atom-zero-1.5b-3.0.0

python -m build --sdist --wheel --outdir dist/pypi/3.0.0
Write-Host "release_300_local: done"
