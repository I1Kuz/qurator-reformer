"""Where model weights live: one store per PC shared by all Windows users, with safe fallbacks.

Resolution order (first match wins):
1. the "models_dir" user setting, if it is a valid writable folder;
2. %PROGRAMDATA%\\BSRoFormer Studio\\models, if the all-users installer created it and it is writable;
3. the per-user %LOCALAPPDATA%\\BSRoFormer Studio\\models folder.

The host resolves the location once at startup and exports it through environment variables, so the
inference worker (a child process) always uses the same folder even if the setting changes later.
"""

from __future__ import annotations

import contextlib
import json
import os
import uuid
from dataclasses import dataclass
from pathlib import Path
from typing import Literal, cast

from app.core.constants import APP_DATA_DIRNAME
from app.core.paths import get_application_dir, get_legacy_user_models_dir, get_settings_dir

MODELS_DIR_ENV = "BSR_MODELS_DIR"
MODELS_KIND_ENV = "BSR_MODELS_DIR_KIND"
MODELS_DIR_SETTING = "models_dir"
_MAX_PATH_CHARS = 1024

ModelsLocationKind = Literal["custom", "shared", "user"]


@dataclass(frozen=True, slots=True)
class ModelsLocation:
    path: Path
    kind: ModelsLocationKind

    @property
    def shared(self) -> bool:
        """True when other Windows users of this PC may use the same weights."""
        if self.kind == "shared":
            return True
        if self.kind == "user":
            return False
        with contextlib.suppress(OSError, RuntimeError):
            return not self.path.is_relative_to(Path.home().resolve())
        return True


def program_data_models_dir() -> Path | None:
    program_data = os.environ.get("PROGRAMDATA")
    if not program_data:
        return None
    return Path(program_data) / APP_DATA_DIRNAME / "models"


def is_writable_dir(path: Path) -> bool:
    """Probes write access by creating and deleting a uniquely named file (ACLs are not reliable via os.access)."""
    if not path.is_dir():
        return False
    probe = path / f".write_probe_{os.getpid()}_{uuid.uuid4().hex}"
    try:
        with probe.open("xb"):
            pass
    except OSError:
        return False
    with contextlib.suppress(OSError):
        probe.unlink()
    return True


def validate_models_dir(raw: str, *, install_dir: Path) -> tuple[Path | None, str | None]:
    """Validates a user-supplied models folder; returns (resolved path, None) or (None, error code)."""
    text = raw.strip()
    if not text:
        return None, "EMPTY"
    if "\x00" in text or len(text) > _MAX_PATH_CHARS:
        return None, "INVALID_PATH"
    candidate = Path(text)
    if not candidate.is_absolute():
        return None, "NOT_ABSOLUTE"
    try:
        resolved = candidate.resolve()
        install = install_dir.resolve()
    except (OSError, RuntimeError, ValueError):
        return None, "INVALID_PATH"
    if not resolved.is_dir():
        return None, "NOT_A_DIRECTORY"
    if resolved == install or resolved.is_relative_to(install):
        return None, "INSIDE_INSTALL_DIR"
    if not is_writable_dir(resolved):
        return None, "NOT_WRITABLE"
    return resolved, None


def resolve_models_location(
    configured: str,
    *,
    program_data_dir: Path | None,
    user_dir: Path,
    install_dir: Path,
) -> ModelsLocation:
    if configured.strip():
        path, err = validate_models_dir(configured, install_dir=install_dir)
        if path is not None and err is None:
            return ModelsLocation(path, "custom")
    if program_data_dir is not None and is_writable_dir(program_data_dir):
        return ModelsLocation(program_data_dir.resolve(), "shared")
    return ModelsLocation(user_dir, "user")


def read_configured_models_dir(settings_file: Path | None = None) -> str:
    """Reads only the models_dir key from settings.json (the settings module depends on this package)."""
    path = settings_file if settings_file is not None else get_settings_dir() / "settings.json"
    try:
        raw: object = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return ""
    if not isinstance(raw, dict):
        return ""
    value = cast(dict[str, object], raw).get(MODELS_DIR_SETTING)
    return value if isinstance(value, str) else ""


def compute_models_location() -> ModelsLocation:
    return resolve_models_location(
        read_configured_models_dir(),
        program_data_dir=program_data_models_dir(),
        user_dir=get_legacy_user_models_dir(),
        install_dir=get_application_dir(),
    )


def _parse_kind(raw: str) -> ModelsLocationKind:
    if raw == "shared":
        return "shared"
    if raw == "user":
        return "user"
    return "custom"


def current_models_location() -> ModelsLocation:
    """The active location: the one exported by the host process, else freshly resolved."""
    exported = os.environ.get(MODELS_DIR_ENV)
    if exported:
        return ModelsLocation(Path(exported), _parse_kind(os.environ.get(MODELS_KIND_ENV, "")))
    return compute_models_location()


def activate_models_location() -> ModelsLocation:
    """Resolves the location at host startup and exports it for child processes."""
    loc = compute_models_location()
    os.environ[MODELS_DIR_ENV] = str(loc.path)
    os.environ[MODELS_KIND_ENV] = loc.kind
    return loc
