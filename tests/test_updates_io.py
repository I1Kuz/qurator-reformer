"""Updater I/O: HTTP fetch/download (stdlib only), Authenticode checks and installer launch scope."""

from __future__ import annotations

import http.server
import json
import os
import sys
import threading
from collections.abc import Iterator
from contextlib import contextmanager
from pathlib import Path

import pytest

from app.updates.authenticode import SignatureInfo, is_trusted, read_signature, signer_common_name
from app.updates.http import UpdateHttpError, download_to, fetch_json
from app.updates.install import install_scope, installer_command

_PAYLOAD = b"installer-bytes" * 5000


class _Handler(http.server.BaseHTTPRequestHandler):
    def do_GET(self) -> None:
        if self.path == "/latest":
            body = json.dumps({"tag_name": "v1.2.0"}).encode()
        elif self.path == "/setup.exe":
            body = _PAYLOAD
        else:
            self.send_error(404)
            return
        self.send_response(200)
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        _ = self.wfile.write(body)

    def log_message(self, format: str, *args: object) -> None:
        return


@contextmanager
def _server() -> Iterator[str]:
    srv = http.server.ThreadingHTTPServer(("127.0.0.1", 0), _Handler)
    thread = threading.Thread(target=srv.serve_forever, daemon=True)
    thread.start()
    try:
        yield f"http://127.0.0.1:{srv.server_address[1]}"
    finally:
        srv.shutdown()
        srv.server_close()


def test_fetch_json_and_404() -> None:
    with _server() as base:
        assert fetch_json(f"{base}/latest", allow_http=True) == {"tag_name": "v1.2.0"}
        assert fetch_json(f"{base}/missing", allow_http=True) is None


def test_fetch_rejects_plain_http_by_default() -> None:
    with pytest.raises(UpdateHttpError):
        _ = fetch_json("http://127.0.0.1:1/latest")


def test_download_writes_file_and_reports_progress(tmp_path: Path) -> None:
    seen: list[tuple[int, int]] = []
    dest = tmp_path / "setup.exe"
    with _server() as base:
        download_to(f"{base}/setup.exe", dest, len(_PAYLOAD), lambda d, t: seen.append((d, t)), None, allow_http=True)
    assert dest.read_bytes() == _PAYLOAD
    assert seen and seen[-1] == (len(_PAYLOAD), len(_PAYLOAD))
    assert not list(tmp_path.glob("*.part"))


def test_download_size_mismatch_fails_and_leaves_nothing(tmp_path: Path) -> None:
    dest = tmp_path / "setup.exe"
    with _server() as base, pytest.raises(UpdateHttpError):
        download_to(f"{base}/setup.exe", dest, len(_PAYLOAD) - 1, None, None, allow_http=True)
    assert not dest.exists() and not list(tmp_path.iterdir())


def test_download_cancel(tmp_path: Path) -> None:
    cancel = threading.Event()
    cancel.set()
    with _server() as base, pytest.raises(UpdateHttpError, match="cancel"):
        download_to(f"{base}/setup.exe", tmp_path / "s.exe", len(_PAYLOAD), None, cancel, allow_http=True)


def test_signer_common_name() -> None:
    assert signer_common_name("CN=SignPath Foundation, O=SignPath Foundation, C=US") == "SignPath Foundation"
    assert signer_common_name('O=X, CN="Evil, Inc.", C=US') == "Evil, Inc."
    assert signer_common_name("O=No CN") is None


def test_is_trusted_requires_valid_status_and_pinned_signer() -> None:
    good = SignatureInfo(status="Valid", subject="CN=SignPath Foundation, O=SignPath Foundation")
    assert is_trusted(good)
    assert not is_trusted(SignatureInfo(status="HashMismatch", subject=good.subject))
    assert not is_trusted(SignatureInfo(status="Valid", subject="CN=SignPath Foundation Fake"))
    assert not is_trusted(SignatureInfo(status="Valid", subject="CN=Someone Else"))
    assert not is_trusted(None)


def test_read_signature_on_real_files(tmp_path: Path) -> None:
    if sys.platform != "win32":
        return
    unsigned = tmp_path / "unsigned.exe"
    _ = unsigned.write_bytes(b"MZ not really an exe")
    info = read_signature(unsigned)
    assert info is not None and info.status != "Valid"
    root = Path(os.environ.get("SYSTEMROOT", r"C:\Windows"))
    signed = read_signature(root / "System32" / "WindowsPowerShell" / "v1.0" / "powershell.exe")
    assert signed is not None and signed.status == "Valid"
    assert not is_trusted(signed)  # validly signed, but by Microsoft, not by us


def test_install_scope(tmp_path: Path) -> None:
    local = tmp_path / "Local"
    per_user = local / "Programs" / "Studio"
    per_machine = tmp_path / "Program Files" / "Studio"
    portable = tmp_path / "Downloads" / "Studio"
    for d in (per_user, per_machine, portable):
        d.mkdir(parents=True)
    _ = (per_user / "unins000.exe").write_bytes(b"")
    _ = (per_machine / "unins000.exe").write_bytes(b"")
    assert install_scope(per_user, str(local)) == "user"
    assert install_scope(per_machine, str(local)) == "all"
    assert install_scope(portable, str(local)) == "portable"


def test_installer_command(tmp_path: Path) -> None:
    setup = tmp_path / "setup.exe"
    cmd = installer_command(setup, "user")
    assert cmd[0] == str(setup)
    assert {"/SILENT", "/SUPPRESSMSGBOXES", "/NORESTART", "/CLOSEAPPLICATIONS", "/relaunch=1", "/CURRENTUSER"} <= set(cmd)
    assert "/ALLUSERS" in installer_command(setup, "all")
    with pytest.raises(ValueError):
        _ = installer_command(setup, "portable")
