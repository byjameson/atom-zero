$ErrorActionPreference = 'Continue'
$root = 'C:\Users\biris\Desktop\opencode\ai gelistir\atom-zero-clean'
$logPath = Join-Path $root 'tmp\queue_ms_ai_uploads.log'
function Log([string]$msg) {
    Add-Content -Path $logPath -Value "$(Get-Date -Format o) $msg"
}

function Wait-File([string]$path, [long]$minBytes, [int]$minutes) {
    $deadline = (Get-Date).AddMinutes($minutes)
    while ((Get-Date) -lt $deadline) {
        if (Test-Path $path) {
            $size = (Get-Item $path).Length
            if ($size -ge $minBytes) { return $true }
        }
        Start-Sleep -Seconds 30
    }
    return $false
}

Log 'queue start'
$stage300 = Join-Path $root 'tmp\ms_ai_stage_300m'
$model300 = Join-Path $stage300 'model.pt'
if (Wait-File $model300 4700000000 180) {
    Add-Content -Path (Join-Path $stage300 'README.md') -Value "`n## ModelScope.ai mirror`nThis is the ModelScope.ai mirror of the Atom Zero 4.2.0 300M model.`n"
    Log '300M staged; uploading'
    $env:PYTHONPATH = "$root;$root\src"
    $out = & python research\ms_upload_sharded_ai.py --stage $stage300 --repo byjameson/atom-zero-300m --version 4.2.0 2>&1 | Out-String
    Log "300M upload: $($out.Trim())"
    if ($LASTEXITCODE -ne 0) { Log '300M upload failed'; exit 1 }
} else {
    Log '300M stage timeout'
    exit 1
}

$stage15 = Join-Path $root 'tmp\ms_ai_stage_1.5b'
Log 'staging 1.5B from HF'
$env:PYTHONPATH = "$root;$root\src"
$stage = & python research\ms_stage_hf_repo.py --repo byjameson/atom-zero-1.5b --stage $stage15 2>&1 | Out-String
Log "1.5B stage: $($stage.Trim()[-500..-1])"
$model15 = Join-Path $stage15 'model.safetensors'
if (Wait-File $model15 3000000000 120) {
    Add-Content -Path (Join-Path $stage15 'README.md') -Value "`n## ModelScope.ai mirror`nThis is the ModelScope.ai mirror of the Atom Zero 1.5B bridge model.`n"
    Log '1.5B staged; uploading'
    $out = & python research\ms_upload_sharded_ai.py --stage $stage15 --repo byjameson/atom-zero-1.5b --version 4.2.0 2>&1 | Out-String
    Log "1.5B upload: $($out.Trim())"
} else {
    Log '1.5B stage timeout'
}
Log 'queue done'
