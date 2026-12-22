"""UpdateService: check at startup, ask the user, then download, verify and run the installer."""

from __future__ import annotations

import hashlib
import threading
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

from app.updates.http import DownloadProgress, UpdateHttpError
from app.updates.install import InstallScope
from app.updates.release import UPDATE_REPO, ReleaseAsset, ReleaseInfo
from app.updates.service import Downloader, UpdateDeps, UpdateService

SETUP = b"signed installer bytes" * 100
SETUP_NAME = "BS-RoFormer-Infer-Studio-v1.2.0-Setup-win64.exe"
_DL = f"https://github.com/{UPDATE_REPO}/releases/download/v1.2.0"
_GOOD_SIG = b"good signature"


@dataclass
class _Settings:
    check_updates: bool = True
    skipped_update_version: str = ""


@dataclass
class _SettingsManager:
    settings: _Settings = field(default_factory=_Settings)
    saves: int = 0

    def save(self) -> None:
        self.saves += 1


def _release(*, installer: bool = True, sums: bool = True, signature: bool = True) -> ReleaseInfo:
    return ReleaseInfo(
        version=(1, 2, 0),
        tag="v1.2.0",
        notes="- faster",
        page_url=f"https://github.com/{UPDATE_REPO}/releases/tag/v1.2.0",
        installer=ReleaseAsset(SETUP_NAME, f"{_DL}/{SETUP_NAME}", len(SETUP)) if installer else None,
        sums=ReleaseAsset("SHA256SUMS.txt", f"{_DL}/SHA256SUMS.txt", 100) if sums else None,
        signature=ReleaseAsset("SHA256SUMS.txt.sig", f"{_DL}/SHA256SUMS.txt.sig", 514) if signature else None,
    )


@dataclass
class _Fakes:
    release: ReleaseInfo | None = field(default_factory=_release)
    setup_bytes: bytes = SETUP
    sums_hash: str = hashlib.sha256(SETUP).hexdigest()
    signature: bytes = _GOOD_SIG
    fail_fetch: bool = False
    downloaded: list[str] = field(default_factory=list)
    launched: list[list[str]] = field(default_factory=list)
    quits: int = 0
    events: list[tuple[str, dict[str, Any]]] = field(default_factory=list)

    def fetch(self) -> ReleaseInfo | None:
        if self.fail_fetch:
            raise UpdateHttpError("offline")
        return self.release

    def download(self, url: str, dest: Path, size: int, progress: DownloadProgress | None, cancel: threading.Event | None) -> None:
        self.downloaded.append(dest.name)
        if url.endswith("SHA256SUMS.txt"):
            data = self.sums()
        else:
            data = self.signature if url.endswith(".sig") else self.setup_bytes
        _ = dest.write_bytes(data)
        if progress is not None:
            progress(len(data), size)

    def sums(self) -> bytes:
        return f"{self.sums_hash}  {SETUP_NAME}\n".encode()

    def verify(self, sums: bytes, signature: bytes) -> bool:
        return sums == self.sums() and signature == _GOOD_SIG

    def quit(self) -> None:
        self.quits += 1


def _service(
    tmp_path: Path,
    fakes: _Fakes,
    *,
    scope: InstallScope = "all",
    enabled: bool = True,
    download: Downloader | None = None,
) -> tuple[UpdateService, _SettingsManager]:
    mgr = _SettingsManager()
    svc = UpdateService(
        settings_manager=mgr,
        emit=lambda kind, payload: fakes.events.append((kind, payload)),
        quit_app=fakes.quit,
        current_version=(1, 0, 0),
        scope=scope,
        download_dir=tmp_path / "dl",
        enabled=enabled,
        deps=UpdateDeps(
            fetch_release=fakes.fetch,
            download=download or fakes.download,
            verify_sums=fakes.verify,
            launch=fakes.launched.append,
        ),
    )
    return svc, mgr


def test_newer_release_is_offered(tmp_path: Path) -> None:
    fakes = _Fakes()
    svc, _ = _service(tmp_path, fakes)
    state = svc.check_now()
    assert state["phase"] == "available"
    assert state["version"] == "1.2.0" and state["current"] == "1.0.0"
    assert state["can_install"] is True
    assert state["notes"] == "- faster"
    assert fakes.events[-1] == ("update", state)


def test_nothing_offered_when_up_to_date_offline_disabled_or_skipped(tmp_path: Path) -> None:
    fakes = _Fakes(release=None)
    assert _service(tmp_path, fakes)[0].check_now()["phase"] == "idle"
    fakes = _Fakes(fail_fetch=True)
    assert _service(tmp_path, fakes)[0].check_now()["phase"] == "idle"  # offline is silent
    assert not fakes.events
    fakes = _Fakes()
    svc, mgr = _service(tmp_path, fakes)
    mgr.settings.check_updates = False
    assert svc.check_now()["phase"] == "idle"
    mgr.settings.check_updates = True
    mgr.settings.skipped_update_version = "1.2.0"
    assert svc.check_now()["phase"] == "idle"
    assert _service(tmp_path, _Fakes(), enabled=False)[0].check_now()["phase"] == "idle"  # running from source


def test_skip_remembers_version_and_does_nothing_else(tmp_path: Path) -> None:
    fakes = _Fakes()
    svc, mgr = _service(tmp_path, fakes)
    _ = svc.check_now()
    state = svc.skip()
    assert state["phase"] == "idle"
    assert mgr.settings.skipped_update_version == "1.2.0" and mgr.saves == 1
    assert not fakes.launched and fakes.quits == 0


def test_install_verifies_then_runs_installer_and_quits(tmp_path: Path) -> None:
    fakes = _Fakes()
    svc, _ = _service(tmp_path, fakes, scope="user")
    _ = svc.check_now()
    state = svc.install_now()
    assert state["phase"] == "installing"
    assert len(fakes.launched) == 1
    cmd = fakes.launched[0]
    assert Path(cmd[0]).read_bytes() == SETUP
    assert "/CURRENTUSER" in cmd and "/relaunch=1" in cmd
    assert fakes.quits == 1
    phases = [p["phase"] for k, p in fakes.events if k == "update"]
    assert phases[-3:] == ["downloading", "verifying", "installing"]


def test_checksum_mismatch_never_runs_installer(tmp_path: Path) -> None:
    fakes = _Fakes(setup_bytes=b"tampered")
    svc, _ = _service(tmp_path, fakes)
    _ = svc.check_now()
    state = svc.install_now()
    assert state["phase"] == "error"
    assert not fakes.launched and fakes.quits == 0
    assert not list((tmp_path / "dl").rglob("*.exe"))


def test_bad_signature_stops_before_the_installer_is_downloaded(tmp_path: Path) -> None:
    fakes = _Fakes(signature=b"signed by someone else")
    svc, _ = _service(tmp_path, fakes)
    _ = svc.check_now()
    state = svc.install_now()
    assert state["phase"] == "manual" and state["message"]
    assert state["can_install"] is False
    assert SETUP_NAME not in fakes.downloaded
    assert not fakes.launched and fakes.quits == 0


def test_installer_missing_from_signed_sums_is_not_run(tmp_path: Path) -> None:
    fakes = _Fakes()
    svc, _ = _service(tmp_path, fakes)
    _ = svc.check_now()
    fakes.sums = lambda: b"ab" * 32 + b"  BS-RoFormer-Infer-Studio-v1.1.0-Setup-win64.exe\n"  # old, validly signed sums
    assert svc.install_now()["phase"] == "manual"
    assert SETUP_NAME not in fakes.downloaded
    assert not fakes.launched and fakes.quits == 0


def test_portable_or_missing_assets_offer_manual_download_only(tmp_path: Path) -> None:
    cases: list[tuple[_Fakes, InstallScope]] = [
        (_Fakes(), "portable"),
        (_Fakes(release=_release(installer=False)), "all"),
        (_Fakes(release=_release(sums=False)), "all"),
        (_Fakes(release=_release(signature=False)), "all"),
    ]
    for fakes, scope in cases:
        svc, _ = _service(tmp_path, fakes, scope=scope)
        state = svc.check_now()
        assert state["phase"] == "available" and state["can_install"] is False and state["message"]
        assert svc.install_now()["phase"] == "available"  # refused, nothing downloaded
        assert not fakes.launched and not fakes.downloaded


def test_install_without_offer_is_refused(tmp_path: Path) -> None:
    fakes = _Fakes()
    svc, _ = _service(tmp_path, fakes)
    assert svc.install_now()["phase"] == "idle"
    assert not fakes.launched


def test_manual_check_ignores_disabled_setting_and_skip(tmp_path: Path) -> None:
    fakes = _Fakes()
    svc, mgr = _service(tmp_path, fakes)
    mgr.settings.check_updates = False
    mgr.settings.skipped_update_version = "1.2.0"
    assert svc.check_now(manual=True)["phase"] == "available"


def test_cancelled_download_returns_to_offer(tmp_path: Path) -> None:
    fakes = _Fakes()

    def _cancelled(url: str, dest: Path, size: int, progress: DownloadProgress | None, cancel: threading.Event | None) -> None:
        assert cancel is not None
        cancel.set()  # what update_cancel() does while a download runs
        raise UpdateHttpError("Download cancelled")

    svc, _ = _service(tmp_path, fakes, download=_cancelled)
    _ = svc.check_now()
    assert svc.install_now()["phase"] == "available"
    assert not fakes.launched


def test_settings_toggle_and_web_api(tmp_path: Path) -> None:
    from app.storage.settings import AppSettings
    from app.webui.bridge_updates import UpdatesApi

    assert AppSettings().check_updates is True and AppSettings().skipped_update_version == ""
    fakes = _Fakes()
    svc, mgr = _service(tmp_path, fakes)
    api = UpdatesApi(svc)
    assert api.update_check_now()["data"]["phase"] == "available"
    assert api.update_skip()["data"]["phase"] == "idle"
    assert mgr.settings.skipped_update_version == "1.2.0"
    assert UpdatesApi(None).update_install()["ok"] is False
