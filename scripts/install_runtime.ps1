param(
    [ValidateSet("cuda", "cpu")]
    [string]$Mode = "cuda",
    [string]$TargetDir = "",
    [string]$UvExe = "",
    [string]$ProjectDir = "",
    # All-users runtime under the install dir ({app}\runtime), shared by every user of the PC.
    [switch]$Shared
)

$ErrorActionPreference = "Stop"
. (Join-Path $PSScriptRoot "runtime_stamp.ps1")

function Test-IsAdmin {
    $identity = [Security.Principal.WindowsIdentity]::GetCurrent()
    $principal = New-Object Security.Principal.WindowsPrincipal($identity)
    return $principal.IsInRole([Security.Principal.WindowsBuiltInRole]::Administrator)
}

if (-not $ProjectDir) {
    $ProjectDir = Join-Path $PSScriptRoot ".."
}
$ProjectDir = [System.IO.Path]::GetFullPath($ProjectDir)
if (-not $TargetDir -and $Shared) {
    $TargetDir = Join-Path $ProjectDir "runtime"
}
if (-not $TargetDir) {
    $localApp = if ($env:LOCALAPPDATA) { $env:LOCALAPPDATA } else { Join-Path $HOME ".bsroformer_studio" }
    $TargetDir = Join-Path (Join-Path $localApp "BSRoFormer Studio") "runtime"
}
$TargetDir = [System.IO.Path]::GetFullPath($TargetDir)

if ($Shared -and -not (Test-IsAdmin)) {
    Write-Host "The shared AI runtime is installed for all users and needs administrator rights."
    $argList = @(
        "-NoProfile", "-ExecutionPolicy", "Bypass", "-File", "`"$PSCommandPath`"",
        "-Mode", $Mode, "-TargetDir", "`"$TargetDir`"", "-ProjectDir", "`"$ProjectDir`"", "-Shared"
    )
    if ($UvExe) { $argList += @("-UvExe", "`"$UvExe`"") }
    $proc = Start-Process -FilePath "powershell.exe" -ArgumentList $argList -Verb RunAs -Wait -PassThru
    exit $proc.ExitCode
}

$SharedCacheDir = ""
$PythonInstallArgs = @("python", "install", "3.12")
if ($Shared) {
    # No ~\.local\bin shim or HKCU (PEP 514) entry: they would dangle after uninstall.
    $PythonInstallArgs += @("--no-bin", "--no-registry")
    # Every file of an all-users runtime must be readable by any user of the PC.
    # Base interpreter next to the venv, not in this (admin) user's %APPDATA%\uv\python.
    $env:UV_PYTHON_INSTALL_DIR = Join-Path (Split-Path -Parent $TargetDir) "runtime-python"
    $env:UV_PYTHON_PREFERENCE = "only-managed"
    # Hardlinks into this user's uv cache would keep the cache's per-user ACL: copy instead.
    $env:UV_LINK_MODE = "copy"
    # Users cannot write __pycache__ under Program Files, so ship compiled bytecode.
    $env:UV_COMPILE_BYTECODE = "1"
    # Throwaway cache: do not leave gigabytes of wheels in the admin's profile.
    $SharedCacheDir = Join-Path $env:TEMP ("bsr-uv-cache-" + [guid]::NewGuid().ToString("N"))
    $env:UV_CACHE_DIR = $SharedCacheDir
}

if (-not $UvExe -or -not (Test-Path -LiteralPath $UvExe)) {
    $siblingUv = Join-Path $ProjectDir "uv.exe"
    if (Test-Path -LiteralPath $siblingUv) {
        $UvExe = $siblingUv
    } else {
        $cmd = Get-Command uv -ErrorAction SilentlyContinue
        if ($cmd) {
            $UvExe = $cmd.Source
        }
    }
}

if (-not $UvExe -or -not (Test-Path -LiteralPath $UvExe)) {
    Write-Host "Installing uv package manager..."
    $uvInstallDir = Join-Path $env:TEMP "bsr_uv"
    New-Item -ItemType Directory -Force -Path $uvInstallDir | Out-Null
    $env:UV_INSTALL_DIR = $uvInstallDir
    powershell -NoProfile -ExecutionPolicy Bypass -Command "irm https://astral.sh/uv/install.ps1 | iex"
    $UvExe = Join-Path $uvInstallDir "uv.exe"
    if (-not (Test-Path -LiteralPath $UvExe)) {
        throw "Could not locate or install uv.exe."
    }
}

Write-Host "Using uv: $UvExe"
Write-Host "Installing Python 3.12 and AI runtime ($Mode) into: $TargetDir"

try {
    & $UvExe @PythonInstallArgs
    if ($LASTEXITCODE -ne 0) { throw "uv python install 3.12 failed ($LASTEXITCODE)" }

    if (-not (Test-Path -LiteralPath $ProjectDir\pyproject.toml)) {
        throw "pyproject.toml not found in $ProjectDir"
    }

    # An update keeps the existing venv and syncs it to the new uv.lock, so only changed
    # packages are downloaded instead of the whole multi-GB runtime.
    $reuse = Test-RuntimeReusable -RuntimeDir $TargetDir -Mode $Mode
    if (-not $reuse) {
        New-Item -ItemType Directory -Force -Path (Split-Path -Parent $TargetDir) | Out-Null
        & $UvExe venv --python 3.12 --clear $TargetDir
        if ($LASTEXITCODE -ne 0) { throw "uv venv failed ($LASTEXITCODE)" }
    } else {
        Write-Host "Updating the existing AI runtime in place."
    }

    $PyExe = Join-Path (Join-Path $TargetDir "Scripts") "python.exe"
    if (-not (Test-Path -LiteralPath $PyExe)) {
        throw "Runtime python.exe missing after venv creation: $PyExe"
    }

    if ($Mode -eq "cuda") {
        $env:UV_PROJECT_ENVIRONMENT = $TargetDir
        & $UvExe sync --locked --no-dev --no-install-project --project $ProjectDir
        if ($LASTEXITCODE -ne 0) { throw "uv sync (cuda) failed ($LASTEXITCODE)" }
    } else {
        $reqFile = Join-Path $env:TEMP ("bsr-runtime-cpu-" + [guid]::NewGuid().ToString("N") + ".txt")
        try {
            & $UvExe export --locked --no-dev --no-hashes --no-emit-project --project $ProjectDir --output-file $reqFile
            if ($LASTEXITCODE -ne 0) { throw "uv export failed ($LASTEXITCODE)" }
            & $UvExe pip install --python $PyExe --index-url https://download.pytorch.org/whl/cpu --extra-index-url https://pypi.org/simple -r $reqFile
            if ($LASTEXITCODE -ne 0) { throw "uv pip install (cpu) failed ($LASTEXITCODE)" }
        } finally {
            Remove-Item -LiteralPath $reqFile -ErrorAction SilentlyContinue
        }
    }

    & $PyExe -c "import torch, pymss, demucs_infer, soxr, soundfile; print('Runtime OK:', torch.__version__, 'CUDA:', torch.cuda.is_available())"
    if ($LASTEXITCODE -ne 0) { throw "Runtime verification failed ($LASTEXITCODE)" }
    Write-RuntimeStamp -RuntimeDir $TargetDir -Mode $Mode -LockFile (Join-Path $ProjectDir "uv.lock")
} finally {
    if ($SharedCacheDir) {
        Remove-Item -LiteralPath $SharedCacheDir -Recurse -Force -ErrorAction SilentlyContinue
    }
}

Write-Host "AI Runtime ready at: $TargetDir"
