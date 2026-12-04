$ErrorActionPreference = 'Continue'
$root = 'C:\Users\biris\Desktop\opencode\ai gelistir\atom-zero-clean'
$statePath = Join-Path $root 'tmp\chain_6b_state.json'
$logPath = Join-Path $root 'tmp\chain_6b.log'
$stopPath = Join-Path $root 'tmp\chain_6b_stop'

function Log([string]$msg) {
    $line = "$(Get-Date -Format o) $msg"
    Add-Content -Path $logPath -Value $line
    Write-Output $line
}

if (Test-Path $stopPath) { Log 'stop marker present'; exit 0 }
if (Test-Path $statePath) {
    $state = Get-Content $statePath -Raw | ConvertFrom-Json
} else {
    $state = [pscustomobject]@{ prev = 'gkhanava/atom-zero-v6-6b-c'; next = 'd' }
    $state | ConvertTo-Json | Set-Content $statePath
}

$status = (kaggle kernels status $state.prev 2>&1 | Out-String).Trim()
Log "prev=$($state.prev) status=$status"
if ($status -match 'ERROR|CANCEL') {
    Log 'previous session failed; chain stopped'
    Set-Content $stopPath 'failed'
    exit 1
}
if ($status -notmatch 'COMPLETE') { exit 0 }

$logDir = Join-Path $root ("tmp\chain_logs\" + ($state.prev -replace '[/\\]', '_'))
New-Item -ItemType Directory -Force -Path $logDir | Out-Null
kaggle kernels output $state.prev -p $logDir --file-pattern 'train_log.jsonl' 2>&1 | Out-Null
$logs = @(Get-ChildItem -Path $logDir -Recurse -Filter 'train_log.jsonl' -ErrorAction SilentlyContinue)
$ckptLogs = @($logs | Where-Object { $_.FullName -match '\\ckpt\\' })
if ($ckptLogs.Count -gt 0) { $logs = $ckptLogs }
if ($logs.Count -eq 0) {
    Log 'no train_log.jsonl in completed output; not chaining'
    exit 1
}
$logFile = $logs | Sort-Object LastWriteTime -Descending | Select-Object -First 1
$lines = @(Get-Content $logFile.FullName | Where-Object { $_.Trim() })
if ($lines.Count -eq 0 -or $lines[-1] -match 'nan') {
    Log 'last log line is empty or NaN; chain stopped'
    Set-Content $stopPath 'nan'
    exit 1
}
$last = $null
for ($i = $lines.Count - 1; $i -ge 0; $i--) {
    try { $last = $lines[$i] | ConvertFrom-Json; break } catch { }
}
if ($null -eq $last -or $null -eq $last.step) {
    Log 'could not parse a step from train_log.jsonl; not chaining'
    exit 1
}
$step = [int]$last.step
Log "last step=$step tokens=$($last.tokens)"
$verifyPushed = $false
if ($state.PSObject.Properties.Name -contains 'verify_pushed') {
    $verifyPushed = [bool]$state.verify_pushed
}
if (-not $verifyPushed) {
    $vpush = kaggle kernels push -p (Join-Path $root 'kaggle\v6_verify') 2>&1 | Out-String
    Log "verify push: $($vpush.Trim())"
    if ($vpush -match 'successfully pushed') {
        $state | Add-Member -NotePropertyName verify_pushed -NotePropertyValue $true -Force
        $state | ConvertTo-Json | Set-Content $statePath
    } else {
        Log 'verify push failed; will retry next hour'
    }
}
$densePushed = $false
if ($state.PSObject.Properties.Name -contains 'dense_eval_pushed') {
    $densePushed = [bool]$state.dense_eval_pushed
}
if (-not $densePushed) {
    $dpush = kaggle kernels push -p (Join-Path $root 'kaggle\two_model_eval_6b_base') 2>&1 | Out-String
    Log "dense 6b eval push: $($dpush.Trim())"
    if ($dpush -match 'successfully pushed') {
        $state | Add-Member -NotePropertyName dense_eval_pushed -NotePropertyValue $true -Force
        $state | ConvertTo-Json | Set-Content $statePath
    } else {
        Log 'dense 6b eval push failed; will retry next hour'
    }
}
$verifyDPushed = $false
if ($state.PSObject.Properties.Name -contains 'verify_d_pushed') {
    $verifyDPushed = [bool]$state.verify_d_pushed
}
if (-not $verifyDPushed -and $state.prev -like '*-d') {
    $dv = kaggle kernels push -p (Join-Path $root 'kaggle\v6_verify_d') 2>&1 | Out-String
    Log "verify D push: $($dv.Trim())"
    if ($dv -match 'successfully pushed') {
        $state | Add-Member -NotePropertyName verify_d_pushed -NotePropertyValue $true -Force
        $state | ConvertTo-Json | Set-Content $statePath
    } else {
        Log 'verify D push failed; will retry next hour'
    }
}
if ($step -ge 183105) {
    Log '6B schedule complete; chain stopped'
    Set-Content $stopPath 'done'
    exit 0
}

$next = $state.next
$nextId = "gkhanava/atom-zero-v6-6b-$next"
$nextDir = Join-Path $root "kaggle\v6_6b_$next"
$pushDir = Join-Path $env:TEMP "chain_6b_$next"
Remove-Item $pushDir -Recurse -Force -ErrorAction SilentlyContinue
Copy-Item $nextDir $pushDir -Recurse
$metaPath = Join-Path $pushDir 'kernel-metadata.json'
$meta = Get-Content $metaPath -Raw | ConvertFrom-Json
$meta.kernel_sources = @($state.prev)
$meta | ConvertTo-Json -Depth 6 | Set-Content $metaPath
$push = kaggle kernels push -p $pushDir 2>&1 | Out-String
Log "push $nextId from $($state.prev): $($push.Trim())"
if ($push -notmatch 'successfully pushed') {
    Log 'push failed; will retry next hour'
    exit 1
}
$state.prev = $nextId
$state.next = if ($next -eq 'd') { 'e' } else { 'd' }
$state | ConvertTo-Json | Set-Content $statePath
Log "state advanced: prev=$($state.prev) next=$($state.next)"
