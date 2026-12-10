$PSNativeCommandUseErrorActionPreference = $false
Set-Location (Split-Path -Parent $PSScriptRoot)
$env:PYTHONIOENCODING = "utf-8"
$seeds = @(53, 59, 61)
foreach ($seed in $seeds) {
    $out = "checkpoints/chat_quality_v4_s$seed"
    $log = "tmp/train_chat_v4_s$seed.log"
    Write-Output "=== seed $seed -> $out ==="
    python research/train_sft_lora.py `
        --base byjameson/atom-zero-1.5b `
        --data data/chat_quality_v4/train.jsonl `
        --out $out `
        --steps 600 --seq 512 --batch 1 --grad-accum 8 --lr 5e-5 `
        --warmup 20 --dropout 0.05 --rank 32 --alpha 64 --seed $seed `
        --load-4bit --init-adapter tmp/chat_identity_v3/adapter --l2sp 0.1 `
        --kl-ref tmp/chat_identity_v3/adapter --kl-beta 0.5 --kl-temp 2.0 `
        --save-every 100 --log-every 10 *> $log
    if ($LASTEXITCODE -ne 0) {
        Write-Output "seed $seed failed with $LASTEXITCODE"
        Get-Content $log -Tail 80
        exit $LASTEXITCODE
    }
    Write-Output "seed $seed done"
}
Write-Output "CHAT_QUALITY_V4_TRAINING_DONE"
