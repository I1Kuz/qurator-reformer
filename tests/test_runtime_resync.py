"""AI runtime re-sync on update: the runtime remembers which uv.lock it was built from.

An update that changes uv.lock must refresh the existing runtime (incrementally) instead of
leaving the new app on old packages. The stamp helpers in ``scripts/runtime_stamp.ps1`` are run
for real through PowerShell; the Inno Setup wiring can only be checked as text.
"""

from __future__ import annotations

import hashlib
import json
import os
import re
import subprocess
import sys
from pathlib import Path

_REPO = Path(__file__).resolve().parent.parent
_ISS = _REPO / "installer" / "setup.iss"
_PS1 = _REPO / "scripts" / "install_runtime.ps1"
_STAMP_PS1 = _REPO / "scripts" / "runtime_stamp.ps1"
_RELEASE = _REPO / ".github" / "workflows" / "release.yml"

# Paths reach PowerShell only through environment variables, never through the command text.
_HARNESS = r"""
$ErrorActionPreference = 'Stop'
. $env:BSR_STAMP_PS1
$runtime = $env:BSR_RUNTIME_DIR
$lock = $env:BSR_LOCK_FILE
switch ($env:BSR_ACTION) {
  'write' { Write-RuntimeStamp -RuntimeDir $runtime -Mode $env:BSR_MODE -LockFile $lock }
  'reuse' { [Console]::Out.Write((Test-RuntimeReusable -RuntimeDir $runtime -Mode $env:BSR_MODE)) }
  'current' { [Console]::Out.Write((Test-RuntimeCurrent -RuntimeDir $runtime -Mode $env:BSR_MODE -LockFile $lock)) }
}
"""


def _powershell() -> str:
    root = os.environ.get("SYSTEMROOT", r"C:\Windows")
    return str(Path(root) / "System32" / "WindowsPowerShell" / "v1.0" / "powershell.exe")


def _stamp(action: str, runtime: Path, lock: Path, mode: str = "cuda") -> str:
    env = dict(os.environ)
    env.update(
        BSR_STAMP_PS1=str(_STAMP_PS1),
        BSR_RUNTIME_DIR=str(runtime),
        BSR_LOCK_FILE=str(lock),
        BSR_MODE=mode,
        BSR_ACTION=action,
    )
    res = subprocess.run(
        [_powershell(), "-NoProfile", "-NonInteractive", "-ExecutionPolicy", "Bypass", "-Command", _HARNESS],
        capture_output=True,
        text=True,
        env=env,
        check=False,
        timeout=60,
    )
    assert res.returncode == 0, res.stderr
    return res.stdout.strip()


def _make_runtime(root: Path) -> Path:
    runtime = root / "runtime"
    (runtime / "Scripts").mkdir(parents=True)
    _ = (runtime / "Scripts" / "python.exe").write_bytes(b"")
    return runtime


def _make_lock(root: Path, text: str) -> Path:
    lock = root / "uv.lock"
    _ = lock.write_text(text, encoding="utf-8")
    return lock


def test_stamp_records_mode_and_lock_hash(tmp_path: Path) -> None:
    if sys.platform != "win32":
        return
    runtime = _make_runtime(tmp_path)
    lock = _make_lock(tmp_path, "version = 1\n")
    _ = _stamp("write", runtime, lock)
    data = json.loads((runtime / "bsr-runtime-stamp.json").read_text(encoding="utf-8-sig"))
    assert data == {"mode": "cuda", "lock_sha256": hashlib.sha256(lock.read_bytes()).hexdigest()}


def test_runtime_is_current_only_for_same_lock_and_mode(tmp_path: Path) -> None:
    if sys.platform != "win32":
        return
    runtime = _make_runtime(tmp_path)
    lock = _make_lock(tmp_path, "version = 1\n")
    assert _stamp("current", runtime, lock) == "False"  # no stamp yet (runtime from v1.0.0)
    _ = _stamp("write", runtime, lock)
    assert _stamp("current", runtime, lock) == "True"
    assert _stamp("current", runtime, lock, mode="cpu") == "False"
    _ = lock.write_text("version = 2\n", encoding="utf-8")
    assert _stamp("current", runtime, lock) == "False"


def test_existing_runtime_is_reused_unless_mode_changes(tmp_path: Path) -> None:
    if sys.platform != "win32":
        return
    runtime = _make_runtime(tmp_path)
    lock = _make_lock(tmp_path, "version = 1\n")
    # A runtime without a stamp (v1.0.0) is reused as cuda, the only mode the shortcut ever offered.
    assert _stamp("reuse", runtime, lock, mode="cuda") == "True"
    _ = _stamp("write", runtime, lock, mode="cpu")
    assert _stamp("reuse", runtime, lock, mode="cpu") == "True"
    assert _stamp("reuse", runtime, lock, mode="cuda") == "False"
    assert _stamp("reuse", tmp_path / "missing", lock) == "False"


def test_corrupt_stamp_means_not_current(tmp_path: Path) -> None:
    if sys.platform != "win32":
        return
    runtime = _make_runtime(tmp_path)
    lock = _make_lock(tmp_path, "version = 1\n")
    _ = (runtime / "bsr-runtime-stamp.json").write_text("{not json", encoding="utf-8")
    assert _stamp("current", runtime, lock) == "False"


def test_install_script_reuses_runtime_and_writes_stamp_last() -> None:
    ps1 = _PS1.read_text(encoding="utf-8")
    assert '. (Join-Path $PSScriptRoot "runtime_stamp.ps1")' in ps1
    assert "Test-RuntimeReusable" in ps1
    # The venv is only recreated (--clear) when it cannot be reused.
    assert re.search(r"if \(-not \$reuse\) \{[^}]*venv --python 3\.12 --clear", ps1, flags=re.DOTALL)
    # The stamp is written only after the runtime import check passed.
    assert ps1.index("Runtime verification failed") < ps1.index("Write-RuntimeStamp")


def _code_function(text: str, name: str) -> str:
    match = re.search(rf"function {name}\(.*?\nend;", text, flags=re.DOTALL)
    assert match is not None, name
    return match.group(0)


def test_installer_resyncs_stale_runtime() -> None:
    text = _ISS.read_text(encoding="utf-8")
    assert 'Source: "..\\scripts\\runtime_stamp.ps1"; DestDir: "{app}\\scripts"' in text
    needs = _code_function(text, "NeedsRuntimeInstall")
    assert "RuntimeIsCurrent(" in needs
    current = _code_function(text, "RuntimeIsCurrent")
    assert "GetSHA256OfFile" in current
    assert "bsr-runtime-stamp.json" in current
    assert "{app}\\uv.lock" in current


def test_portable_build_ships_stamp_helper() -> None:
    # install_runtime.ps1 dot-sources runtime_stamp.ps1, so every bundle that ships one ships both.
    text = _RELEASE.read_text(encoding="utf-8")
    assert 'Copy-Item -LiteralPath "scripts\\runtime_stamp.ps1" -Destination $scriptsDir' in text
