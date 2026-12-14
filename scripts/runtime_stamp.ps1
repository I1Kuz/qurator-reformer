# Runtime stamp: which uv.lock and mode (cuda/cpu) an AI runtime was built from.
# Dot-sourced by install_runtime.ps1. The installer (setup.iss, RuntimeIsCurrent) reads the same
# file, so keep it compact JSON: {"mode":"cuda","lock_sha256":"<lowercase hex>"}.
# Only .NET calls, no module cmdlets (Get-FileHash, ConvertTo-Json): Windows PowerShell 5.1 started
# from a PowerShell 7 session inherits PS7's PSModulePath and cannot load its own Utility module.

$script:RuntimeStampName = "bsr-runtime-stamp.json"

function Get-RuntimePython {
    param([string]$RuntimeDir)
    foreach ($rel in @("Scripts\python.exe", "python.exe")) {
        $candidate = Join-Path $RuntimeDir $rel
        if (Test-Path -LiteralPath $candidate -PathType Leaf) { return $candidate }
    }
    return $null
}

function Read-RuntimeStamp {
    param([string]$RuntimeDir)
    $path = Join-Path $RuntimeDir $script:RuntimeStampName
    if (-not (Test-Path -LiteralPath $path -PathType Leaf)) { return $null }
    try {
        $text = [System.IO.File]::ReadAllText($path)
    } catch {
        return $null
    }
    $m = [regex]::Match($text, '^\{"mode":"(cuda|cpu)","lock_sha256":"([0-9a-f]{64})"\}$')
    if (-not $m.Success) { return $null }
    return [pscustomobject]@{ mode = $m.Groups[1].Value; lock_sha256 = $m.Groups[2].Value }
}

function Get-LockHash {
    param([string]$LockFile)
    $sha = [System.Security.Cryptography.SHA256]::Create()
    $stream = [System.IO.File]::OpenRead($LockFile)
    try {
        $bytes = $sha.ComputeHash($stream)
    } finally {
        $stream.Dispose()
        $sha.Dispose()
    }
    return ([System.BitConverter]::ToString($bytes) -replace "-", "").ToLowerInvariant()
}

function Write-RuntimeStamp {
    param([string]$RuntimeDir, [string]$Mode, [string]$LockFile)
    $json = '{"mode":"' + $Mode + '","lock_sha256":"' + (Get-LockHash $LockFile) + '"}'
    $path = Join-Path $RuntimeDir $script:RuntimeStampName
    [System.IO.File]::WriteAllText($path, $json, (New-Object System.Text.UTF8Encoding($false)))
}

# True when the runtime was built from exactly this uv.lock in this mode: nothing to do.
function Test-RuntimeCurrent {
    param([string]$RuntimeDir, [string]$Mode, [string]$LockFile)
    if (-not (Get-RuntimePython $RuntimeDir)) { return $false }
    $stamp = Read-RuntimeStamp $RuntimeDir
    if ($null -eq $stamp) { return $false }
    return ($stamp.mode -eq $Mode) -and ($stamp.lock_sha256 -eq (Get-LockHash $LockFile))
}

# True when the existing venv can be synced in place (only changed packages are downloaded).
# A runtime without a stamp predates stamps (v1.0.0). It is reused only in cuda mode, where
# `uv sync --locked` makes the venv match uv.lock exactly whatever was installed before; cpu mode
# installs on top with pip, so an unknown runtime is rebuilt from scratch there.
function Test-RuntimeReusable {
    param([string]$RuntimeDir, [string]$Mode)
    if (-not (Get-RuntimePython $RuntimeDir)) { return $false }
    $stamp = Read-RuntimeStamp $RuntimeDir
    $builtMode = if ($null -eq $stamp) { "cuda" } else { $stamp.mode }
    return $builtMode -eq $Mode
}
