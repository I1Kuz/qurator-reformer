"""Update flow: check GitHub at startup, ask the user, then download, verify and install.

Nothing is downloaded or installed unless the user presses Install. The installer runs only if
its SHA-256 matches the release's SHA256SUMS.txt AND it carries a valid Authenticode signature
from the pinned signer; otherwise the user is pointed to the release page instead.
"""

from __future__ import annotations

import contextlib
import hashlib
import threading
from collections.abc import Callable
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Protocol, final

from app.core.i18n import get_translations
from app.core.logging import get_logger
from app.updates.authenticode import SignatureInfo, is_trusted
from app.updates.http import DownloadProgress, UpdateHttpError
from app.updates.install import InstallScope, installer_command
from app.updates.release import ReleaseInfo, Version, is_newer, parse_sums

logger = get_logger(__name__)

Emit = Callable[[str, dict[str, Any]], None]
Downloader = Callable[[str, Path, int, DownloadProgress | None, threading.Event | None], None]


class UpdateSettings(Protocol):
    check_updates: bool
    skipped_update_version: str


class UpdateSettingsManager(Protocol):
    @property
    def settings(self) -> UpdateSettings: ...

    def save(self) -> None: ...


@dataclass(frozen=True, slots=True)
class UpdateDeps:
    fetch_release: Callable[[], ReleaseInfo | None]
    download: Downloader
    read_signature: Callable[[Path], SignatureInfo | None]
    launch: Callable[[list[str]], None]


def _sha256(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as fh:
        for block in iter(lambda: fh.read(1024 * 1024), b""):
            h.update(block)
    return h.hexdigest()


@final
class UpdateService:
    def __init__(
        self,
        *,
        settings_manager: UpdateSettingsManager,
        emit: Emit,
        quit_app: Callable[[], None],
        current_version: Version,
        scope: InstallScope,
        download_dir: Path,
        deps: UpdateDeps,
        enabled: bool,
    ) -> None:
        self._settings = settings_manager
        self._emit = emit
        self._quit_app = quit_app
        self._current = current_version
        self._scope: InstallScope = scope
        self._download_dir = download_dir
        self._deps = deps
        self._enabled = enabled
        self._lock = threading.Lock()
        self._cancel = threading.Event()
        self._release: ReleaseInfo | None = None
        self._phase = "idle"
        self._progress = 0.0
        self._message = ""

    # -- state ---------------------------------------------------------------
    def _can_install(self) -> bool:
        r = self._release
        return r is not None and self._scope != "portable" and r.installer is not None and r.sums is not None

    def _manual_reason(self) -> str:
        t = get_translations().updates
        if self._scope == "portable":
            return t.manual_portable
        return "" if self._can_install() else t.manual_no_assets

    def state(self) -> dict[str, Any]:
        with self._lock:
            r = self._release
            can = self._can_install() and self._phase == "available"
            return {
                "phase": self._phase,
                "current": ".".join(str(p) for p in self._current),
                "version": r.version_text if r else "",
                "notes": r.notes if r else "",
                "page_url": r.page_url if r else "",
                "can_install": can,
                "progress": self._progress,
                "message": self._message or (self._manual_reason() if r and self._phase == "available" else ""),
            }

    def _set(self, phase: str, *, message: str = "", progress: float = 0.0) -> dict[str, Any]:
        with self._lock:
            self._phase, self._message, self._progress = phase, message, progress
        state = self.state()
        self._emit("update", state)
        return state

    # -- check ---------------------------------------------------------------
    def check_now(self, *, manual: bool = False) -> dict[str, Any]:
        """Startup check, or manual=True from Settings, which also ignores 'skip this version'."""
        s = self._settings.settings
        if not self._enabled or not (s.check_updates or manual):
            return self.state()
        try:
            release = self._deps.fetch_release()
        except UpdateHttpError as exc:
            logger.info("Update check failed: %s", exc)
            return self.state()
        if release is None or not is_newer(release.version, self._current):
            return self.state()
        if release.version_text == s.skipped_update_version and not manual:
            logger.info("Update %s is available but skipped by the user", release.version_text)
            return self.state()
        with self._lock:
            self._release = release
        return self._set("available")

    def check_async(self) -> threading.Thread:
        thread = threading.Thread(target=self.check_now, name="update-check", daemon=True)
        thread.start()
        return thread

    # -- user choices ----------------------------------------------------------
    def skip(self) -> dict[str, Any]:
        with self._lock:
            release = self._release
            self._release = None
        if release is not None:
            self._settings.settings.skipped_update_version = release.version_text
            self._settings.save()
        return self._set("idle")

    def cancel(self) -> None:
        self._cancel.set()

    def install_async(self) -> threading.Thread:
        thread = threading.Thread(target=self.install_now, name="update-install", daemon=True)
        thread.start()
        return thread

    def install_now(self) -> dict[str, Any]:
        with self._lock:
            release = self._release
            allowed = self._phase in ("available", "error") and self._can_install()
        if release is None or not allowed or release.installer is None or release.sums is None:
            return self.state()
        self._cancel.clear()
        t = get_translations().updates
        target_dir = self._download_dir / release.version_text
        setup = target_dir / release.installer.name
        try:
            _ = self._set("downloading", message=t.downloading)
            target_dir.mkdir(parents=True, exist_ok=True)
            sums_path = target_dir / release.sums.name
            self._deps.download(release.sums.url, sums_path, release.sums.size, None, self._cancel)
            expected = parse_sums(sums_path.read_text(encoding="utf-8-sig")).get(release.installer.name)

            last_pct = [-1]

            def _progress(done: int, total: int) -> None:
                pct = done * 100 // total if total else 0
                if pct != last_pct[0]:  # at most ~100 UI updates per download
                    last_pct[0] = pct
                    _ = self._set("downloading", message=t.downloading, progress=pct / 100)

            self._deps.download(release.installer.url, setup, release.installer.size, _progress, self._cancel)
        except (UpdateHttpError, OSError, UnicodeDecodeError) as exc:
            if self._cancel.is_set():
                return self._set("available")  # cancelled by the user: offer the update again
            logger.warning("Update download failed: %s", exc)
            return self._set("error", message=t.err_download)
        return self._verify_and_launch(release, setup, expected)

    def _verify_and_launch(self, release: ReleaseInfo, setup: Path, expected: str | None) -> dict[str, Any]:
        t = get_translations().updates
        _ = self._set("verifying", message=t.verifying)
        if expected is None or _sha256(setup) != expected:
            logger.warning("Update %s failed its checksum", release.version_text)
            with contextlib.suppress(OSError):
                setup.unlink()
            return self._set("error", message=t.err_checksum)
        signature = self._deps.read_signature(setup)
        if not is_trusted(signature):
            logger.warning("Update %s is not signed by the trusted publisher: %s", release.version_text, signature)
            return self._set("manual", message=t.manual_unsigned)
        try:
            self._deps.launch(installer_command(setup, self._scope))
        except (OSError, ValueError) as exc:
            logger.error("Could not start the installer: %s", exc)
            return self._set("error", message=t.err_launch)
        state = self._set("installing", message=t.installing)
        self._quit_app()
        return state
