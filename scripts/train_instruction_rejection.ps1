param(
    [int[]]$Seeds = @(13, 17, 23),
    [int]$Steps = 800,
    [switch]$Smoke
)
$PSNativeCommandUseErrorActionPreference = $false
Set-Location (Split-Path -Parent $PSScriptRoot)
$env:PYTHONIOENCODING = "utf-8"
$data = "data/instruction_rejection_v1/train_mix.jsonl"
$suffix = if ($Smoke) { "_smoke" } else { "" }
if ($Smoke) { $Steps = 2 }

foreach ($seed in $Seeds) {
    $out = "checkpoints/instruction_rejection_v1_s$seed$suffix"
    $log = "tmp/train_instruction_rejection_s$seed$suffix.log"
    Write-Output "=== instruction rejection seed $seed -> $out ==="
    python research/train_sft_lora.py `
        --base byjameson/atom-zero-1.5b `
        --data $data `
        --out $out `
        --steps $Steps --seq 512 --batch 1 --grad-accum 8 --lr 1e-4 `
        --warmup 20 --dropout 0.05 --rank 32 --alpha 64 --seed $seed `
        --load-4bit --save-every 200 --log-every 10 *> $log
    if ($LASTEXITCODE -ne 0) {
        Write-Output "seed $seed failed with $LASTEXITCODE"
        Get-Content $log -Tail 80
        exit $LASTEXITCODE
    }
    Write-Output "seed $seed done"
}
Write-Output "INSTRUCTION_REJECTION_TRAINING_DONE"
