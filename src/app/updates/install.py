"""Running a verified Inno Setup installer in place of the running app."""

from __future__ import annotations

import subprocess
from pathlib import Path
from typing import Literal

InstallScope = Literal["user", "all", "portable"]

_UNINSTALLER = "unins000.exe"


def install_scope(app_dir: Path, local_appdata: str | None) -> InstallScope:
    """How the running app was installed: per-user, for all users, or unpacked from the portable zip.

    Inno Setup puts unins000.exe next to the app; per-user installs live under
    %LOCALAPPDATA%\\Programs ({autopf} in non-admin mode).
    """
    if not (app_dir / _UNINSTALLER).is_file():
        return "portable"
    if local_appdata:
        try:
            if app_dir.resolve().is_relative_to((Path(local_appdata) / "Programs").resolve()):
                return "user"
        except OSError:
            pass
    return "all"


def installer_command(setup: Path, scope: InstallScope) -> list[str]:
    """Silent update keeping the current install mode; /relaunch=1 starts the app again when done.

    An all-users install shows one UAC prompt: Inno Setup elevates itself.
    """
    if scope == "portable":
        raise ValueError("The portable build cannot be updated in place")
    mode = "/CURRENTUSER" if scope == "user" else "/ALLUSERS"
    return [str(setup), "/SILENT", "/SUPPRESSMSGBOXES", "/NORESTART", "/CLOSEAPPLICATIONS", mode, "/relaunch=1"]


def launch_installer(command: list[str]) -> None:
    """Starts the installer detached from this process, which then exits so its files can be replaced."""
    flags = subprocess.DETACHED_PROCESS | subprocess.CREATE_NEW_PROCESS_GROUP
    _ = subprocess.Popen(
        command,
        cwd=str(Path(command[0]).parent),
        close_fds=True,
        creationflags=flags,
        stdin=subprocess.DEVNULL,
        stdout=subprocess.DEVNULL,
        stderr=subprocess.DEVNULL,
    )
