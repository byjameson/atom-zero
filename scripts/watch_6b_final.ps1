$ErrorActionPreference = 'Continue'
$root = 'C:\Users\biris\Desktop\opencode\ai gelistir\atom-zero-clean'
$logPath = Join-Path $root 'tmp\watch_6b_final.log'
$kernel = 'gkhanava/atom-zero-v6-6b-c'
$verifyKernel = 'gkhanava/atom-zero-v6-verify'
$nextKernel = 'gkhanava/atom-zero-v6-6b-d'

function Log([string]$msg) {
    Add-Content -Path $logPath -Value "$(Get-Date -Format o) $msg"
}

Log "watcher start for $kernel"
$deadline = (Get-Date).AddHours(9)
$status = ''
while ((Get-Date) -lt $deadline) {
    $status = (kaggle kernels status $kernel 2>&1 | Out-String).Trim()
    if ($status -ne $script:lastStatus) {
        Log "C: $status"
        $script:lastStatus = $status
    }
    if ($status -match 'COMPLETE|ERROR|CANCEL') { break }
    Start-Sleep -Seconds 300
}
if ($status -notmatch 'COMPLETE') {
    Log "C did not complete before watcher deadline: $status"
    exit 1
}

$outDir = Join-Path $root 'tmp\c_final_log'
New-Item -ItemType Directory -Force -Path $outDir | Out-Null
kaggle kernels output $kernel -p $outDir --file-pattern 'train_log.jsonl' 2>&1 | Out-Null
$logs = @(Get-ChildItem -Path $outDir -Recurse -Filter 'train_log.jsonl' -ErrorAction SilentlyContinue)
$ckptLogs = @($logs | Where-Object { $_.FullName -match '\\ckpt\\' })
if ($ckptLogs.Count -gt 0) { $logs = $ckptLogs }
if ($logs.Count -gt 0) {
    $file = $logs | Sort-Object LastWriteTime -Descending | Select-Object -First 1
    $lines = @(Get-Content $file.FullName | Where-Object { $_.Trim() })
    Log "final log: $($file.FullName) lines=$($lines.Count)"
    Log "final line: $($lines[-1])"
    if ($lines[-1] -match 'nan') { Log 'WARNING: final log contains NaN' }
} else {
    Log 'final train_log.jsonl not found in C output'
}

$vDeadline = (Get-Date).AddMinutes(120)
$vStatus = ''
while ((Get-Date) -lt $vDeadline) {
    $vStatus = (kaggle kernels status $verifyKernel 2>&1 | Out-String).Trim()
    if ($vStatus -ne $script:lastVerify) {
        Log "verify: $vStatus"
        $script:lastVerify = $vStatus
    }
    if ($vStatus -match 'COMPLETE|ERROR|CANCEL') { break }
    Start-Sleep -Seconds 120
}
if ($vStatus -match 'COMPLETE') {
    $vDir = Join-Path $root 'tmp\v6_verify_final'
    New-Item -ItemType Directory -Force -Path $vDir | Out-Null
    kaggle kernels output $verifyKernel -p $vDir --file-pattern 'v6_c_verify.json' 2>&1 | Out-Null
    $vjson = Get-ChildItem -Path $vDir -Recurse -Filter 'v6_c_verify.json' -ErrorAction SilentlyContinue |
        Select-Object -First 1
    if ($vjson) {
        Log "verify json: $($vjson.FullName)"
        Log "verify content: $((Get-Content $vjson.FullName -Raw).Trim())"
    } else {
        Log 'v6_c_verify.json not found in verify output'
    }
}

$dStatus = (kaggle kernels status $nextKernel 2>&1 | Out-String).Trim()
Log "D: $dStatus"
Log 'watcher done'
