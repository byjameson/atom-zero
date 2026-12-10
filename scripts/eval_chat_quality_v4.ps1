$PSNativeCommandUseErrorActionPreference = $false
Set-Location (Split-Path -Parent $PSScriptRoot)
$env:PYTHONIOENCODING = "utf-8"
$base = "byjameson/atom-zero-1.5b"
$identity = "tmp/chat_identity_v3/adapter"
$results = "research/results"

function Run-Eval($name, $argsLine) {
    $log = "tmp/eval_chat_v4_$name.log"
    Write-Output "=== eval $name ==="
    Invoke-Expression "python research/chat_quality_eval.py --suite holdout11 --base $base --device cuda --max-new 128 $argsLine --out $results/$name.json *> $log"
    if ($LASTEXITCODE -ne 0) {
        Write-Output "eval $name failed with $LASTEXITCODE"
        Get-Content $log -Tail 60
        exit $LASTEXITCODE
    }
}

Run-Eval "chat_quality_base_holdout11" ""
Run-Eval "chat_quality_identity_v3_holdout11" "--adapter $identity"

foreach ($seed in @(53, 59, 61)) {
    $adapter = "checkpoints/chat_quality_v4_s$seed/adapter"
    Run-Eval "chat_quality_v4_s${seed}_holdout11" "--adapter $adapter"
    $log = "tmp/eval_chat_v4_s${seed}_after.log"
    Write-Output "=== eval v4 s$seed + v7 ==="
    Invoke-Expression "python research/chat_quality_eval_after_model.py --suite holdout11 --base $base --adapter $adapter --device cuda --max-new 128 --out $results/chat_quality_v4_s${seed}_after_model_holdout11.json *> $log"
    if ($LASTEXITCODE -ne 0) {
        Write-Output "eval v4 s$seed after failed with $LASTEXITCODE"
        Get-Content $log -Tail 60
        exit $LASTEXITCODE
    }
}

$log = "tmp/eval_chat_v4_identity_after.log"
Write-Output "=== eval identity-v3 + v7 ==="
Invoke-Expression "python research/chat_quality_eval_after_model.py --suite holdout11 --base $base --adapter $identity --device cuda --max-new 128 --out $results/chat_quality_identity_v3_after_model_holdout11.json *> $log"
if ($LASTEXITCODE -ne 0) {
    Write-Output "eval identity after failed with $LASTEXITCODE"
    Get-Content $log -Tail 60
    exit $LASTEXITCODE
}
Write-Output "CHAT_QUALITY_V4_EVAL_DONE"
