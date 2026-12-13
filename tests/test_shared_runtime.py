"""Shared (all-users) AI runtime: resolution order and installer wiring.

In an all-users install the runtime lives in ``{app}\\runtime`` so every Windows user of the PC
uses one copy; per-user installs keep ``%LOCALAPPDATA%\\BSRoFormer Studio\\runtime``.
"""

from __future__ import annotations

import re
import sys
from pathlib import Path
from unittest.mock import patch

from app.core import paths

_REPO = Path(__file__).resolve().parent.parent
_ISS = _REPO / "installer" / "setup.iss"
_PS1 = _REPO / "scripts" / "install_runtime.ps1"
_BAT = _REPO / "scripts" / "setup_runtime.bat"


def _touch(path: Path) -> Path:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(b"")
    return path


def _resolve_for_user(app_dir: Path, user_appdata: Path) -> Path:
    exe_fake = app_dir / "BS-RoFormer-Infer Studio.exe"
    with (
        patch.object(paths, "get_application_dir", return_value=app_dir),
        patch.object(paths, "get_app_data_dir", return_value=user_appdata),
        patch.object(sys, "frozen", True, create=True),
        patch.object(sys, "executable", str(exe_fake)),
    ):
        return paths.get_python_exe()


def test_shared_runtime_is_used_by_every_user(tmp_path: Path) -> None:
    app_dir = tmp_path / "Program Files" / "Studio"
    shared_py = _touch(app_dir / "runtime" / "Scripts" / "python.exe")
    admin = tmp_path / "admin" / "BSRoFormer Studio"
    other = tmp_path / "other" / "BSRoFormer Studio"

    assert _resolve_for_user(app_dir, admin) == shared_py
    assert _resolve_for_user(app_dir, other) == shared_py


def test_shared_runtime_wins_over_stale_per_user_runtime(tmp_path: Path) -> None:
    app_dir = tmp_path / "app"
    appdata = tmp_path / "appdata"
    _touch(appdata / "runtime" / "Scripts" / "python.exe")
    shared_py = _touch(app_dir / "runtime" / "Scripts" / "python.exe")

    assert _resolve_for_user(app_dir, appdata) == shared_py


def test_per_user_runtime_used_when_no_shared_runtime(tmp_path: Path) -> None:
    app_dir = tmp_path / "app"
    appdata = tmp_path / "appdata"
    user_py = _touch(appdata / "runtime" / "Scripts" / "python.exe")

    assert _resolve_for_user(app_dir, appdata) == user_py


def test_runtime_candidate_order(tmp_path: Path) -> None:
    app_dir = tmp_path / "app"
    appdata = tmp_path / "appdata"
    order = [
        app_dir / "runtime" / "python.exe",
        app_dir / "runtime" / "Scripts" / "python.exe",
        appdata / "runtime" / "python.exe",
        appdata / "runtime" / "Scripts" / "python.exe",
    ]
    for cand in reversed(order):
        _ = _touch(cand)
        assert _resolve_for_user(app_dir, appdata) == cand


def _code_function(text: str, name: str) -> str:
    match = re.search(rf"function {name}\(.*?\nend;", text, flags=re.DOTALL)
    assert match is not None, name
    return match.group(0)


def test_installer_targets_app_runtime_in_admin_mode() -> None:
    text = _ISS.read_text(encoding="utf-8")
    runtime_dir = _code_function(text, "RuntimeDir")
    assert "IsAdminInstallMode" in runtime_dir
    assert "{app}\\runtime" in runtime_dir
    assert "{localappdata}\\BSRoFormer Studio\\runtime" in runtime_dir

    run_lines = [ln for ln in text.splitlines() if ln.startswith('Filename: "powershell.exe"')]
    assert len(run_lines) == 2
    for line in run_lines:
        assert "-TargetDir" not in line or "{code:RuntimeDir}" in line
        assert "{code:RuntimeScopeArgs}" in line
        assert "{localappdata}" not in line

    scope_args = _code_function(text, "RuntimeScopeArgs")
    assert "IsAdminInstallMode" in scope_args
    assert "-Shared" in scope_args


def test_installer_admin_mode_ignores_admins_own_runtime() -> None:
    text = _ISS.read_text(encoding="utf-8")
    needs = _code_function(text, "NeedsRuntimeInstall")
    assert "{code:RuntimeDir}" in needs or "RuntimeDir(" in needs
    assert "{localappdata}" not in needs


def test_installer_removes_shared_base_python_on_uninstall() -> None:
    text = _ISS.read_text(encoding="utf-8")
    section = text.split("[UninstallDelete]", 1)[1].split("[", 1)[0]
    assert '"{app}\\runtime"' in section
    assert '"{app}\\runtime-python"' in section


def test_start_menu_runtime_shortcut_matches_install_mode() -> None:
    text = _ISS.read_text(encoding="utf-8")
    shortcut = [ln for ln in text.splitlines() if ln.startswith('Name: "{group}\\Install AI Runtime')]
    assert len(shortcut) == 1
    assert "{code:ShortcutRuntimeArgs}" in shortcut[0]
    shortcut_args = _code_function(text, "ShortcutRuntimeArgs")
    assert "IsAdminInstallMode" in shortcut_args
    assert "shared" in shortcut_args

    bat = _BAT.read_text(encoding="utf-8")
    assert "-Shared" in bat


def test_install_script_keeps_shared_runtime_readable_for_all_users() -> None:
    ps1 = _PS1.read_text(encoding="utf-8")
    assert "[switch]$Shared" in ps1
    shared_block = ps1.split("if ($Shared) {", 1)[1].split("\n}", 1)[0]
    # Base interpreter next to the venv, not in the installing admin's profile.
    assert "UV_PYTHON_INSTALL_DIR" in shared_block
    assert "runtime-python" in shared_block
    assert '$env:UV_PYTHON_PREFERENCE = "only-managed"' in shared_block
    # Hardlinks from the admin's uv cache would keep the admin-only ACL.
    assert '$env:UV_LINK_MODE = "copy"' in shared_block
    # Users cannot write __pycache__ under Program Files: ship .pyc files.
    assert '$env:UV_COMPILE_BYTECODE = "1"' in shared_block
    assert "UV_CACHE_DIR" in shared_block


def test_install_script_leaves_no_shims_outside_shared_runtime() -> None:
    ps1 = _PS1.read_text(encoding="utf-8")
    assert "& $UvExe python install" not in ps1
    assert '$PythonInstallArgs = @("python", "install", "3.12")' in ps1
    assert "& $UvExe @PythonInstallArgs" in ps1
    # No ~\.local\bin shim or HKCU PEP 514 entry pointing into {app}\runtime-python.
    shared_block = ps1.split("if ($Shared) {", 1)[1].split("\n}", 1)[0]
    assert '$PythonInstallArgs += @("--no-bin", "--no-registry")' in shared_block


def test_unused_user_runtime_reported_when_shared_runtime_in_use(tmp_path: Path) -> None:
    app_dir = tmp_path / "app"
    appdata = tmp_path / "appdata"
    _touch(appdata / "runtime" / "Scripts" / "python.exe")
    _touch(app_dir / "runtime" / "Scripts" / "python.exe")
    with (
        patch.object(paths, "get_application_dir", return_value=app_dir),
        patch.object(paths, "get_app_data_dir", return_value=appdata),
    ):
        assert paths.find_unused_user_runtime() == appdata / "runtime"


def test_no_unused_user_runtime_without_shared_runtime(tmp_path: Path) -> None:
    app_dir = tmp_path / "app"
    appdata = tmp_path / "appdata"
    _touch(appdata / "runtime" / "Scripts" / "python.exe")
    with (
        patch.object(paths, "get_application_dir", return_value=app_dir),
        patch.object(paths, "get_app_data_dir", return_value=appdata),
    ):
        assert paths.find_unused_user_runtime() is None
        _touch(app_dir / "runtime" / "python.exe")
        (appdata / "runtime" / "Scripts" / "python.exe").unlink()
        assert paths.find_unused_user_runtime() is None
