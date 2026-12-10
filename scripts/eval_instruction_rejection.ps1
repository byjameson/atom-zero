param(
    [int[]]$Seeds = @(13, 17, 23),
    [string]$Suffix = ""
)
$PSNativeCommandUseErrorActionPreference = $false
Set-Location (Split-Path -Parent $PSScriptRoot)
$env:PYTHONIOENCODING = "utf-8"
$base = "byjameson/atom-zero-1.5b"
$results = "research/results"

foreach ($seed in $Seeds) {
    $adapter = "checkpoints/instruction_rejection_v1_s$seed$Suffix/adapter"
    $name = "instruction_rejection_v1_s$seed$Suffix"
    $log = "tmp/eval_$name.log"
    Write-Output "=== eval $name ==="
    python research/instruction_rejection_eval.py `
        --base $base --adapter $adapter --device cuda --max-new 128 `
        --guards --out "$results/$name.json" *> $log
    if ($LASTEXITCODE -ne 0) {
        Write-Output "eval $name failed with $LASTEXITCODE"
        Get-Content $log -Tail 80
        exit $LASTEXITCODE
    }
    Write-Output "eval $name done"
}
Write-Output "INSTRUCTION_REJECTION_EVAL_DONE"
