"""Builds the UpdateService with the real network, signature and installer functions."""

from __future__ import annotations

import os
import shutil
import sys
import tempfile
from collections.abc import Callable
from pathlib import Path

from app.core.version import APP_VERSION
from app.updates.http import download_to, fetch_json
from app.updates.install import install_scope, launch_installer
from app.updates.release import LATEST_RELEASE_API, ReleaseInfo, parse_release, parse_version
from app.updates.service import Emit, UpdateDeps, UpdateService, UpdateSettingsManager
from app.updates.signing import verify_signature
from app.updates.update_key import UPDATE_KEY_MODULUS

DOWNLOAD_DIR_NAME = "bsr-update"


def fetch_latest_release() -> ReleaseInfo | None:
    return parse_release(fetch_json(LATEST_RELEASE_API))


def verify_release_sums(sums: bytes, signature: bytes) -> bool:
    return verify_signature(sums, signature, UPDATE_KEY_MODULUS)


def create_update_service(
    settings_manager: UpdateSettingsManager,
    emit: Emit,
    quit_app: Callable[[], None],
    *,
    executable: str | None = None,
    frozen: bool | None = None,
) -> UpdateService:
    """Only an installed Windows build updates itself; running from source never checks."""
    is_frozen = bool(getattr(sys, "frozen", False)) if frozen is None else frozen
    app_dir = Path(executable or sys.executable).parent
    download_dir = Path(tempfile.gettempdir()) / DOWNLOAD_DIR_NAME
    # Leftovers of an earlier update (the installer has finished by the time the app runs again).
    shutil.rmtree(download_dir, ignore_errors=True)
    return UpdateService(
        settings_manager=settings_manager,
        emit=emit,
        quit_app=quit_app,
        current_version=parse_version(APP_VERSION) or (0, 0, 0),
        scope=install_scope(app_dir, os.environ.get("LOCALAPPDATA")) if is_frozen else "portable",
        download_dir=download_dir,
        enabled=is_frozen and sys.platform == "win32",
        deps=UpdateDeps(
            fetch_release=fetch_latest_release,
            download=download_to,
            verify_sums=verify_release_sums,
            launch=launch_installer,
        ),
    )
