# Signs a release's SHA256SUMS.txt for the in-app updater (run by .github/workflows/release.yml).
#
# Reads the private key from the environment variable UPDATE_SIGNING_KEY and writes <SumsFile>.sig
# (base64 RSA PKCS#1 v1.5 / SHA-256). Fails unless the key matches the public key built into the app
# (src\app\updates\update_key.py): installed apps would refuse such a release.

param(
    [Parameter(Mandatory = $true)][string]$SumsFile,
    [string]$KeyFile = (Join-Path $PSScriptRoot "..\src\app\updates\update_key.py")
)

$ErrorActionPreference = "Stop"
$howTo = "Run scripts\new_update_key.ps1 and commit src\app\updates\update_key.py."

if (-not $env:UPDATE_SIGNING_KEY) { throw "The GitHub secret UPDATE_SIGNING_KEY is not set. $howTo" }
$keyText = [System.IO.File]::ReadAllText((Resolve-Path -LiteralPath $KeyFile).Path)
$trusted = [regex]::Match($keyText, '(?m)^UPDATE_KEY_MODULUS = "([0-9a-f]+)"').Groups[1].Value
if (-not $trusted) { throw "The app has no update key yet. $howTo" }

$sumsPath = (Resolve-Path -LiteralPath $SumsFile).Path
$rsa = [System.Security.Cryptography.RSACryptoServiceProvider]::new()
try {
    $rsa.PersistKeyInCsp = $false
    $rsa.FromXmlString($env:UPDATE_SIGNING_KEY.Trim())
    $modulus = ([System.BitConverter]::ToString($rsa.ExportParameters($false).Modulus) -replace "-", "").ToLowerInvariant()
    if ($modulus -ne $trusted) { throw "UPDATE_SIGNING_KEY does not match the key built into the app. $howTo" }
    $signature = $rsa.SignData(
        [System.IO.File]::ReadAllBytes($sumsPath),
        [System.Security.Cryptography.HashAlgorithmName]::SHA256,
        [System.Security.Cryptography.RSASignaturePadding]::Pkcs1
    )
} finally {
    $rsa.Dispose()
}
[System.IO.File]::WriteAllText("$sumsPath.sig", [System.Convert]::ToBase64String($signature) + "`n")
[Console]::WriteLine("Signed $sumsPath")
