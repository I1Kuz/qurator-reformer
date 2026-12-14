"""Minimal HTTPS client for the updater, stdlib only (the frozen GUI bundle does not ship requests)."""

from __future__ import annotations

import contextlib
import json
import os
import threading
import urllib.error
import urllib.parse
import urllib.request
from collections.abc import Callable
from pathlib import Path
from typing import Protocol

USER_AGENT = "BSRoFormer-Studio-Updater"
_TIMEOUT_SEC = 15.0
_MAX_JSON_BYTES = 2 * 1024 * 1024
_CHUNK = 256 * 1024

DownloadProgress = Callable[[int, int], None]


class UpdateHttpError(Exception):
    pass


class _Readable(Protocol):
    def read(self, amt: int, /) -> bytes: ...


def _open(url: str, *, allow_http: bool, accept: str) -> urllib.request.Request:
    scheme = urllib.parse.urlparse(url).scheme
    if scheme != "https" and not (allow_http and scheme == "http"):
        raise UpdateHttpError(f"Refusing non-HTTPS URL: {url}")
    return urllib.request.Request(url, headers={"User-Agent": USER_AGENT, "Accept": accept})


def fetch_json(url: str, *, allow_http: bool = False) -> object | None:
    """GETs a JSON document; None on 404. allow_http exists only for local tests."""
    req = _open(url, allow_http=allow_http, accept="application/vnd.github+json")
    try:
        with urllib.request.urlopen(req, timeout=_TIMEOUT_SEC) as resp:  # scheme checked in _open
            body = resp.read(_MAX_JSON_BYTES + 1)
    except urllib.error.HTTPError as exc:
        if exc.code == 404:
            return None
        raise UpdateHttpError(f"HTTP {exc.code} for {url}") from exc
    except (urllib.error.URLError, OSError) as exc:
        raise UpdateHttpError(str(exc)) from exc
    if len(body) > _MAX_JSON_BYTES:
        raise UpdateHttpError("Response too large")
    try:
        return json.loads(body.decode("utf-8"))
    except (UnicodeDecodeError, ValueError) as exc:
        raise UpdateHttpError("Invalid JSON") from exc


def _copy_stream(
    resp: _Readable,
    part: Path,
    expected_size: int,
    progress: DownloadProgress | None,
    cancel: threading.Event | None,
) -> None:
    done = 0
    with part.open("wb") as out:
        while True:
            if cancel is not None and cancel.is_set():
                raise UpdateHttpError("Download cancelled")
            chunk = resp.read(_CHUNK)
            if not chunk:
                break
            done += len(chunk)
            if done > expected_size:
                raise UpdateHttpError("Download is larger than announced")
            _ = out.write(chunk)
            if progress is not None:
                progress(done, expected_size)
        out.flush()
        os.fsync(out.fileno())
    if done != expected_size:
        raise UpdateHttpError(f"Download size {done} != {expected_size}")


def download_to(
    url: str,
    dest: Path,
    expected_size: int,
    progress: DownloadProgress | None,
    cancel: threading.Event | None,
    *,
    allow_http: bool = False,
) -> None:
    """Downloads url to dest (via dest.part); the file must be exactly expected_size bytes."""
    req = _open(url, allow_http=allow_http, accept="application/octet-stream")
    dest.parent.mkdir(parents=True, exist_ok=True)
    part = dest.with_name(f"{dest.name}.part")
    try:
        with urllib.request.urlopen(req, timeout=_TIMEOUT_SEC) as resp:  # scheme checked in _open
            _copy_stream(resp, part, expected_size, progress, cancel)
        os.replace(part, dest)
    except urllib.error.HTTPError as exc:
        raise UpdateHttpError(f"HTTP {exc.code} for {url}") from exc
    except (urllib.error.URLError, OSError) as exc:
        raise UpdateHttpError(str(exc)) from exc
    finally:
        with contextlib.suppress(OSError):
            part.unlink(missing_ok=True)
