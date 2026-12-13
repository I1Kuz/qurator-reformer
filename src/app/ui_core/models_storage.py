"""Models folder setting and storage status for the UI controller."""

from __future__ import annotations

from pathlib import Path
from typing import Any

from app.core.i18n import get_translations
from app.core.models_location import ModelsLocation, validate_models_dir
from app.core.paths import get_application_dir
from app.ui_core.errors import ControllerError


def storage_state(location: ModelsLocation, configured: str, startup_configured: str) -> dict[str, Any]:
    return {
        "models_dir": str(location.path),
        "kind": location.kind,
        "shared": location.shared,
        "configured": configured,
        "restart_required": configured != startup_configured,
    }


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
