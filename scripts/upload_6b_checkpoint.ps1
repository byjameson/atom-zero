$ErrorActionPreference = 'Continue'
$root = 'C:\Users\biris\Desktop\opencode\ai gelistir\atom-zero-clean'
$logPath = Join-Path $root 'tmp\upload_6b_checkpoint.log'
$kernel = 'gkhanava/atom-zero-v6-6b-c'

function Log([string]$msg) {
    Add-Content -Path $logPath -Value "$(Get-Date -Format o) $msg"
}

Log 'upload watcher start'
$deadline = (Get-Date).AddHours(8)
$status = ''
while ((Get-Date) -lt $deadline) {
    $status = (kaggle kernels status $kernel 2>&1 | Out-String).Trim()
    if ($status -match 'COMPLETE|ERROR|CANCEL') { break }
    Start-Sleep -Seconds 300
}
if ($status -notmatch 'COMPLETE') {
    Log "C did not complete: $status"
    exit 1
}
Log "C complete: $status"

$outDir = Join-Path $root 'tmp\c_ckpt_upload'
New-Item -ItemType Directory -Force -Path $outDir | Out-Null
$model = $null
for ($attempt = 1; $attempt -le 3; $attempt++) {
    kaggle kernels output $kernel -p $outDir --file-pattern 'model.pt|train_log.jsonl' 2>&1 | Out-Null
    $models = @(Get-ChildItem -Path $outDir -Recurse -Filter 'model.pt' -ErrorAction SilentlyContinue)
    if ($models.Count -gt 0) { $model = $models | Sort-Object Length -Descending | Select-Object -First 1; break }
    Log "model.pt not found (attempt $attempt); retrying"
    Start-Sleep -Seconds 60
}
if ($null -eq $model) {
    Log 'model.pt not available; upload aborted'
    exit 1
}
$logs = @(Get-ChildItem -Path $outDir -Recurse -Filter 'train_log.jsonl' -ErrorAction SilentlyContinue)
$trainLog = $null
if ($logs.Count -gt 0) { $trainLog = $logs | Sort-Object LastWriteTime -Descending | Select-Object -First 1 }
Log "checkpoint $($model.FullName) bytes=$($model.Length)"
if ($trainLog) { Log "train log $($trainLog.FullName) bytes=$($trainLog.Length)" }

$args = @('scripts\hf_upload_6b_checkpoint.py', '--checkpoint', $model.FullName)
if ($trainLog) { $args += @('--train-log', $trainLog.FullName) }
$env:PYTHONPATH = "$root;$root\src"
$upload = & python @args 2>&1 | Out-String
Log "upload output: $($upload.Trim())"
if ($LASTEXITCODE -eq 0) {
    Log 'upload succeeded; removing local checkpoint copy'
    Remove-Item $model.FullName -Force -ErrorAction SilentlyContinue
} else {
    Log "upload failed with exit $LASTEXITCODE; local checkpoint kept"
}
Log 'upload watcher done'
