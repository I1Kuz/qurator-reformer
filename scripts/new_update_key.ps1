# Creates the owner's key that signs releases for the in-app updater. Run it once, yourself:
#
#   powershell -ExecutionPolicy Bypass -File scripts\new_update_key.ps1
#
# 1. Makes an RSA key and saves the private half to BackupFile (outside the repository).
# 2. Stores the private half as the GitHub secret UPDATE_SIGNING_KEY (needs `gh auth login`).
# 3. Writes the public half to src\app\updates\update_key.py; commit that file.
#
# The private key is never printed. Keep the backup file safe and never commit or share it. If it
# already exists, its key is used again, so the script can simply be rerun after a failure.

param(
    [string]$BackupFile = (Join-Path $env:USERPROFILE "qurator-update-signing-key.xml"),
    [string]$KeyFile = (Join-Path $PSScriptRoot "..\src\app\updates\update_key.py"),
    [string]$Repo = "I1Kuz/qurator-reformer",
    [switch]$SkipGitHub,
    [switch]$Replace
)

$ErrorActionPreference = "Stop"
$utf8 = [System.Text.UTF8Encoding]::new($false)
$OutputEncoding = [System.Text.ASCIIEncoding]::new()  # no BOM in front of the key piped to gh
$modulusPattern = '(?m)^UPDATE_KEY_MODULUS = "([0-9a-f]*)"'

$backupPath = $ExecutionContext.SessionState.Path.GetUnresolvedProviderPathFromPSPath($BackupFile)
$repoRoot = [System.IO.Path]::GetFullPath((Join-Path $PSScriptRoot "..")).TrimEnd("\") + "\"
if ($backupPath.StartsWith($repoRoot, [System.StringComparison]::OrdinalIgnoreCase)) {
    throw "BackupFile must be outside the repository: $backupPath"
}

$keyPath = (Resolve-Path -LiteralPath $KeyFile).Path
$keyText = [System.IO.File]::ReadAllText($keyPath)
$current = [regex]::Match($keyText, $modulusPattern)
if (-not $current.Success) { throw "UPDATE_KEY_MODULUS not found in $keyPath" }

$rsa = [System.Security.Cryptography.RSACryptoServiceProvider]::new(3072)
try {
    $rsa.PersistKeyInCsp = $false
    $isNew = -not (Test-Path -LiteralPath $backupPath)
    if (-not $isNew) { $rsa.FromXmlString([System.IO.File]::ReadAllText($backupPath)) }
    if ($rsa.PublicOnly -or $rsa.KeySize -lt 3072) { throw "Not a private RSA key of 3072 bits or more: $backupPath" }

    $modulus = ([System.BitConverter]::ToString($rsa.ExportParameters($false).Modulus) -replace "-", "").ToLowerInvariant()
    $existing = $current.Groups[1].Value
    if ($existing -and $existing -ne $modulus -and -not $Replace) {
        throw "The app already trusts another key. With a new key, installed apps cannot install the next update themselves. Use that key's backup file, or pass -Replace."
    }

    $private = $rsa.ToXmlString($true)
    if ($isNew) {
        [System.IO.File]::WriteAllText($backupPath, $private, $utf8)
        [Console]::WriteLine("Private key saved to $backupPath")
    } else {
        [Console]::WriteLine("Using the private key from $backupPath")
    }

    if (-not $SkipGitHub) {
        $private | & gh secret set UPDATE_SIGNING_KEY --repo $Repo
        if ($LASTEXITCODE -ne 0) { throw "Could not set the GitHub secret (is gh installed and logged in?). Fix it and run the script again." }
        [Console]::WriteLine("GitHub secret UPDATE_SIGNING_KEY is set in $Repo")
    }

    $updated = [regex]::Replace($keyText, $modulusPattern, "UPDATE_KEY_MODULUS = `"$modulus`"")
    [System.IO.File]::WriteAllText($keyPath, $updated, $utf8)
    [Console]::WriteLine("Public key written to $keyPath - commit this file.")
} finally {
    $rsa.Dispose()
}
