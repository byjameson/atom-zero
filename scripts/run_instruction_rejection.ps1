param(
    [switch]$SkipBaselines
)
$PSNativeCommandUseErrorActionPreference = $false
Set-Location (Split-Path -Parent $PSScriptRoot)
$env:PYTHONIOENCODING = "utf-8"
$base = "byjameson/atom-zero-1.5b"
$s61 = "checkpoints/chat_quality_v4_s61/adapter"
$results = "research/results"

function Invoke-Step($name, $scriptBlock) {
    Write-Output "=== $name ==="
    & $scriptBlock
    if ($LASTEXITCODE -ne 0) {
        Write-Output "$name failed with $LASTEXITCODE"
        exit $LASTEXITCODE
    }
}

Invoke-Step "build mix" {
    python research/build_instruction_rejection_mix.py
}

if (-not $SkipBaselines) {
    Invoke-Step "baseline base eval" {
        python research/instruction_rejection_eval.py `
            --base $base --adapter "" --device cuda --max-new 128 --guards `
            --out "$results/instruction_rejection_v1_base.json"
    }
    Invoke-Step "baseline s61 eval" {
        python research/instruction_rejection_eval.py `
            --base $base --adapter $s61 --device cuda --max-new 128 --guards `
            --out "$results/instruction_rejection_v1_s61.json"
    }
}

Invoke-Step "train seeds 13/17/23" {
    & "$PSScriptRoot/train_instruction_rejection.ps1"
}

Invoke-Step "eval seeds 13/17/23" {
    & "$PSScriptRoot/eval_instruction_rejection.ps1"
}

Invoke-Step "gate" {
    python research/instruction_rejection_gate.py
}

Write-Output "INSTRUCTION_REJECTION_PIPELINE_DONE"
