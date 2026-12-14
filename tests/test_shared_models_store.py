"""Shared (per-PC) model weights store: location resolution, folder validation and per-user path split."""

from __future__ import annotations

import json
from pathlib import Path

import pytest

from app.core import models_location as ml
from app.core.models_location import (
    MODELS_DIR_ENV,
    MODELS_KIND_ENV,
    ModelsLocation,
    activate_models_location,
    resolve_models_location,
    validate_models_dir,
)
from app.inference.artifacts import ArtifactStore


@pytest.fixture
def appdata(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> Path:
    local = tmp_path / "localappdata"
    monkeypatch.setenv("LOCALAPPDATA", str(local))
    monkeypatch.delenv(MODELS_DIR_ENV, raising=False)
    monkeypatch.delenv(MODELS_KIND_ENV, raising=False)
    return local


# --- resolution order -----------------------------------------------------------------------------


def test_resolve_prefers_valid_user_setting(tmp_path: Path) -> None:
    custom = tmp_path / "custom"
    custom.mkdir()
    program_data = tmp_path / "pd" / "models"
    program_data.mkdir(parents=True)
    loc = resolve_models_location(
        str(custom), program_data_dir=program_data, user_dir=tmp_path / "user", install_dir=tmp_path / "app"
    )
    assert loc == ModelsLocation(custom.resolve(), "custom")


def test_resolve_uses_program_data_when_present_and_writable(tmp_path: Path) -> None:
    program_data = tmp_path / "pd" / "models"
    program_data.mkdir(parents=True)
    loc = resolve_models_location("", program_data_dir=program_data, user_dir=tmp_path / "user", install_dir=tmp_path / "app")
    assert loc.kind == "shared"
    assert loc.path == program_data.resolve()
    assert loc.shared is True
    assert list(program_data.iterdir()) == []  # the write probe cleans up after itself


def test_resolve_falls_back_to_user_dir_without_program_data(tmp_path: Path) -> None:
    user = tmp_path / "user" / "models"
    loc = resolve_models_location(
        "", program_data_dir=tmp_path / "missing", user_dir=user, install_dir=tmp_path / "app"
    )
    assert loc == ModelsLocation(user, "user")
    assert loc.shared is False
    assert resolve_models_location("", program_data_dir=None, user_dir=user, install_dir=tmp_path / "app").kind == "user"


def test_resolve_skips_unwritable_program_data(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    program_data = tmp_path / "pd" / "models"
    program_data.mkdir(parents=True)
    monkeypatch.setattr(ml, "is_writable_dir", lambda _p: False)
    loc = resolve_models_location("", program_data_dir=program_data, user_dir=tmp_path / "user", install_dir=tmp_path / "app")
    assert loc.kind == "user"


def test_resolve_ignores_invalid_setting(tmp_path: Path) -> None:
    program_data = tmp_path / "pd"
    program_data.mkdir()
    for bad in ("relative/dir", str(tmp_path / "does-not-exist"), str(tmp_path / "app" / "models")):
        loc = resolve_models_location(bad, program_data_dir=program_data, user_dir=tmp_path / "user", install_dir=tmp_path / "app")
        assert loc.kind == "shared", bad


def test_activate_exports_location_for_worker_and_reads_settings(appdata: Path, tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    custom = tmp_path / "picked"
    custom.mkdir()
    settings_file = appdata / "BSRoFormer Studio" / "settings" / "settings.json"
    settings_file.parent.mkdir(parents=True)
    _ = settings_file.write_text(json.dumps({"models_dir": str(custom)}), encoding="utf-8")
    monkeypatch.setenv("PROGRAMDATA", str(tmp_path / "no-programdata"))
    loc = activate_models_location()
    assert loc == ModelsLocation(custom.resolve(), "custom")
    import os

    assert os.environ[MODELS_DIR_ENV] == str(custom.resolve())
    assert os.environ[MODELS_KIND_ENV] == "custom"
    # Child processes (inference worker) inherit the env and resolve the same directory.
    from app.core.paths import get_shared_models_dir
    from app.inference.worker_process import SessionState

    assert get_shared_models_dir() == custom.resolve()
    assert SessionState().get_artifact_store().managed_root == (custom / "artifact_store").resolve()


def test_activate_defaults_to_program_data(appdata: Path, tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    pd_root = tmp_path / "programdata"
    (pd_root / "BSRoFormer Studio" / "models").mkdir(parents=True)
    monkeypatch.setenv("PROGRAMDATA", str(pd_root))
    loc = activate_models_location()
    assert loc.kind == "shared"
    assert loc.path == (pd_root / "BSRoFormer Studio" / "models").resolve()


def test_activate_falls_back_to_per_user_dir(appdata: Path, tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("PROGRAMDATA", str(tmp_path / "empty-programdata"))
    loc = activate_models_location()
    assert loc == ModelsLocation(appdata / "BSRoFormer Studio" / "models", "user")


# --- validation of the picked folder (untrusted input) --------------------------------------------


def test_validate_models_dir_accepts_writable_absolute_dir(tmp_path: Path) -> None:
    target = tmp_path / "Models"
    target.mkdir()
    path, err = validate_models_dir(str(target), install_dir=tmp_path / "app")
    assert err is None and path == target.resolve()


@pytest.mark.parametrize(
    ("raw", "code"),
    [
        ("", "EMPTY"),
        ("relative\\models", "NOT_ABSOLUTE"),
        ("bad\x00name", "INVALID_PATH"),
    ],
)
def test_validate_models_dir_rejects_bad_strings(tmp_path: Path, raw: str, code: str) -> None:
    path, err = validate_models_dir(raw, install_dir=tmp_path / "app")
    assert path is None and err == code


def test_validate_models_dir_rejects_missing_file_install_and_unwritable(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    install = tmp_path / "app"
    (install / "runtime").mkdir(parents=True)
    assert validate_models_dir(str(tmp_path / "nope"), install_dir=install)[1] == "NOT_A_DIRECTORY"
    a_file = tmp_path / "file.txt"
    _ = a_file.write_text("x", encoding="utf-8")
    assert validate_models_dir(str(a_file), install_dir=install)[1] == "NOT_A_DIRECTORY"
    assert validate_models_dir(str(install), install_dir=install)[1] == "INSIDE_INSTALL_DIR"
    assert validate_models_dir(str(install / "runtime" / ".."/ "runtime"), install_dir=install)[1] == "INSIDE_INSTALL_DIR"
    writable = tmp_path / "ro"
    writable.mkdir()
    monkeypatch.setattr(ml, "is_writable_dir", lambda _p: False)
    assert validate_models_dir(str(writable), install_dir=install)[1] == "NOT_WRITABLE"


# --- per-user vs shared path split ----------------------------------------------------------------


def test_default_store_splits_shared_weights_and_per_user_data(appdata: Path, tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    shared = tmp_path / "shared_models"
    shared.mkdir()
    monkeypatch.setenv(MODELS_DIR_ENV, str(shared))
    monkeypatch.setenv(MODELS_KIND_ENV, "shared")
    store = ArtifactStore()
    user_root = appdata / "BSRoFormer Studio"
    assert store.managed_root == (shared / "artifact_store").resolve()
    assert store.user_root == user_root.resolve()
    # Loose legacy files of the per-user models folder stay discoverable.
    assert user_root / "models" in store.legacy_cache_dirs

    from app.models.local_store import LocalModelStore

    assert LocalModelStore().custom_dir == (user_root / "custom_models").resolve()


def test_explicit_managed_root_keeps_user_data_next_to_it(tmp_path: Path) -> None:
    store = ArtifactStore(tmp_path / "models" / "artifact_store", legacy_cache_dirs=[])
    assert store.user_root == (tmp_path / "models").resolve()
    other = ArtifactStore(tmp_path / "s" / "artifact_store", user_root=tmp_path / "u", legacy_cache_dirs=[])
    assert other.user_root == (tmp_path / "u").resolve()


def test_overlays_benchmarks_and_matched_configs_locations(tmp_path: Path) -> None:
    from app.models.local_store import LocalModelStore
    from app.models.manager import ModelManager

    store = ArtifactStore(tmp_path / "shared" / "artifact_store", user_root=tmp_path / "user", legacy_cache_dirs=[])
    mm = ModelManager(
        artifact_store=store,
        local_store=LocalModelStore(tmp_path / "user"),
        include_pymss_catalog=False,
    )
    assert mm.get_user_data_dir() == (tmp_path / "user").resolve()
    assert mm.user_overlay_path == (tmp_path / "user" / "model_overlays.json").resolve()
    assert mm.matched_configs_dir == (tmp_path / "shared" / "matched_configs").resolve()


def test_installer_creates_shared_models_dir_only_for_all_users_install() -> None:
    iss = (Path(__file__).resolve().parent.parent / "installer" / "setup.iss").read_text(encoding="utf-8")
    dirs = iss.split("[Dirs]", 1)[1].split("\n[", 1)[0]
    entry = next(line for line in dirs.splitlines() if line.startswith("Name:"))
    assert '"{commonappdata}\\BSRoFormer Studio\\models"' in entry
    assert "Permissions: users-modify" in entry
    assert "uninsneveruninstall" in entry
    assert "Check: IsAdminInstallMode" in entry
    uninstall = iss.split("[UninstallDelete]", 1)[1].split("\n[", 1)[0]
    assert "commonappdata" not in uninstall
