$PSNativeCommandUseErrorActionPreference = $false
Set-Location (Split-Path -Parent $PSScriptRoot)
$env:PYTHONIOENCODING = "utf-8"
$base = "byjameson/atom-zero-1.5b"
$identity = "tmp/chat_identity_v3/adapter"
$results = "research/results"

function Run-ModelEval($name, $adapter) {
    $log = "tmp/eval_chat_v4_$name.log"
    $cmd = @("research/chat_quality_eval.py", "--suite", "holdout11",
             "--base", $base, "--device", "cuda", "--max-new", "128",
             "--out", "$results/$name.json")
    if ($adapter) { $cmd += @("--adapter", $adapter) }
    Write-Output "=== eval $name ==="
    & python @cmd *> $log
    if ($LASTEXITCODE -ne 0) {
        Write-Output "eval $name failed with $LASTEXITCODE"
        Get-Content $log -Tail 80
        exit $LASTEXITCODE
    }
}

function Run-AfterEval($name, $adapter) {
    $log = "tmp/eval_chat_v4_$name.log"
    $cmd = @("research/chat_quality_eval_after_model.py", "--suite",
             "holdout11", "--base", $base, "--device", "cuda",
             "--max-new", "128", "--out", "$results/$name.json")
    if ($adapter) { $cmd += @("--adapter", $adapter) }
    Write-Output "=== eval $name + v7 ==="
    & python @cmd *> $log
    if ($LASTEXITCODE -ne 0) {
        Write-Output "eval $name failed with $LASTEXITCODE"
        Get-Content $log -Tail 80
        exit $LASTEXITCODE
    }
}

Run-ModelEval "chat_quality_base_holdout11" ""
Run-ModelEval "chat_quality_identity_v3_holdout11" $identity

foreach ($seed in @(53, 59, 61)) {
    $adapter = "checkpoints/chat_quality_v4_s$seed/adapter"
    Run-ModelEval "chat_quality_v4_s${seed}_holdout11" $adapter
    Run-AfterEval "chat_quality_v4_s${seed}_after_model_holdout11" $adapter
}

Run-AfterEval "chat_quality_identity_v3_after_model_holdout11" $identity
Write-Output "CHAT_QUALITY_V4_EVAL_DONE"
