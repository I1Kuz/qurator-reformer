"""JS API for the update dialog (mixed into WebApi; pywebview exposes inherited public methods)."""

from __future__ import annotations

import webbrowser
from typing import Any

from app.core.logging import get_logger
from app.updates.release import RELEASES_PAGE
from app.updates.service import UpdateService

logger = get_logger(__name__)


def _ok(data: object = None) -> dict[str, Any]:
    return {"ok": True, "data": data}


def _unavailable() -> dict[str, Any]:
    return {"ok": False, "error": {"code": "UPDATES_UNAVAILABLE", "message": "Updates are not available"}}


class UpdatesApi:
    def __init__(self, updates: UpdateService | None) -> None:
        self._updates: UpdateService | None = updates

    def update_state(self) -> dict[str, Any]:
        return _ok(self._updates.state()) if self._updates else _unavailable()

    def update_check_now(self) -> dict[str, Any]:
        return _ok(self._updates.check_now(manual=True)) if self._updates else _unavailable()

    def update_install(self) -> dict[str, Any]:
        """Starts download + verification + install in the background; progress arrives as 'update' events."""
        if self._updates is None:
            return _unavailable()
        _ = self._updates.install_async()
        return _ok(self._updates.state())

    def update_skip(self) -> dict[str, Any]:
        return _ok(self._updates.skip()) if self._updates else _unavailable()

    def update_cancel(self) -> dict[str, Any]:
        if self._updates is None:
            return _unavailable()
        self._updates.cancel()
        return _ok(self._updates.state())

    def update_open_page(self) -> dict[str, Any]:
        """Opens the release page in the browser (only pages of our own GitHub releases)."""
        url = self._updates.state()["page_url"] if self._updates else ""
        if not isinstance(url, str) or not url.startswith(RELEASES_PAGE):
            url = RELEASES_PAGE
        try:
            _ = webbrowser.open(url)
        except webbrowser.Error as exc:
            logger.warning("Could not open %s: %s", url, exc)
        return _ok(None)
