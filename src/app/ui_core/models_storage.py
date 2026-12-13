"""Models folder setting and storage status for the UI controller."""

from __future__ import annotations

import threading
from collections.abc import Callable
from pathlib import Path
from typing import Any, final

from app.core.i18n import get_translations
from app.core.logging import get_logger
from app.core.models_location import ModelsLocation, validate_models_dir
from app.core.paths import get_application_dir
from app.models.store_migration import MigrationReport, migrate_weights
from app.ui_core.errors import ControllerError, Emit

logger = get_logger(__name__)


def configured_unavailable(location: ModelsLocation, startup_configured: str) -> bool:
    """The models folder chosen in Settings was not usable at startup (e.g. its drive is unplugged)."""
    return bool(startup_configured.strip()) and location.kind != "custom"


def storage_state(
    location: ModelsLocation,
    configured: str,
    startup_configured: str,
    *,
    migrating: bool = False,
) -> dict[str, Any]:
    return {
        "models_dir": str(location.path),
        "kind": location.kind,
        "shared": location.shared,
        "configured": configured,
        "restart_required": configured != startup_configured,
        "configured_unavailable": configured_unavailable(location, startup_configured),
        "migrating": migrating,
    }


def unavailable_warning(location: ModelsLocation, startup_configured: str) -> str:
    return get_translations().models_storage.configured_unavailable.format(
        path=startup_configured, active=str(location.path)
    )


@final
class ModelsMigrationTask:
    """Moves the old per-user store into the active store on a background thread after boot."""

    def __init__(
        self,
        legacy_store: Path | None,
        active_store: Path,
        *,
        emit: Emit,
        on_changed: Callable[[], None],
    ) -> None:
        self._legacy_store: Path | None = legacy_store
        self._active_store: Path = active_store
        self._emit: Emit = emit
        self._on_changed: Callable[[], None] = on_changed
        self._thread: threading.Thread | None = None

    @property
    def running(self) -> bool:
        return self._thread is not None and self._thread.is_alive()

    def needed(self) -> bool:
        src = self._legacy_store
        if src is None or not src.is_dir() or src.resolve() == self._active_store.resolve():
            return False
        return any(src.glob("*/*/*/.ready.json"))

    def start(self) -> threading.Thread | None:
        if self.running or not self.needed():
            return None
        self._thread = threading.Thread(target=self._run, name="models-migration", daemon=True)
        self._thread.start()
        return self._thread

    def run_now(self) -> MigrationReport | None:
        if self._legacy_store is None or not self.needed():
            return None
        report = migrate_weights(self._legacy_store, self._active_store)
        if report.changed:
            self._on_changed()
        return report

    def _run(self) -> None:
        t = get_translations().models_storage
        self._emit("models_migration", {"phase": "started", "message": t.migrating})
        try:
            report = self.run_now()
        except Exception as exc:
            logger.exception("Moving models to the shared folder failed")
            self._emit("models_migration", {"phase": "failed", "message": f"{t.migration_failed} ({exc})"})
            return
        moved = len(report.moved) if report is not None else 0
        pending = bool(report is not None and report.pending)
        message = t.migration_failed if pending else t.migration_done
        self._emit("models_migration", {"phase": "done", "message": message, "moved": moved, "pending": pending})


def validated_models_dir(raw: object, *, install_dir: Path | None = None) -> str:
    """Returns the normalized folder ('' resets to the default) or raises a user-facing ControllerError."""
    if not isinstance(raw, str):
        raise ControllerError("INVALID_MODELS_DIR", get_translations().models_storage.err_INVALID_PATH)
    if not raw.strip():
        return ""
    path, err = validate_models_dir(raw, install_dir=install_dir if install_dir is not None else get_application_dir())
    if path is None or err is not None:
        text = getattr(get_translations().models_storage, f"err_{err}", None)
        raise ControllerError("INVALID_MODELS_DIR", text if isinstance(text, str) else str(err))
    return str(path)


def permission_error(location: ModelsLocation) -> ControllerError:
    return ControllerError(
        "PERMISSION_DENIED",
        get_translations().models_storage.err_permission.format(path=str(location.path)),
    )
