"""Unit tests for frozen Windows distribution runtime & uv discovery helpers."""

from __future__ import annotations

import importlib.util
import sys
from pathlib import Path
from unittest.mock import patch

import pytest

from app.core import paths
from app.inference.artifacts import ArtifactStore
from app.models import addons
from app.models.catalog import pymss_catalog
from app.models.local_store import LocalModelStore
from app.models.manager import ModelManager


def test_get_python_exe_prefers_bundle_then_appdata_both_layouts(tmp_path: Path, monkeypatch: object) -> None:
    _ = monkeypatch
    app_dir = tmp_path / "app"
    appdata = tmp_path / "appdata"
    exe_fake = app_dir / "BS-RoFormer-Infer Studio.exe"
    app_dir.mkdir(parents=True)
    exe_fake.write_bytes(b"")

    with (
        patch.object(paths, "get_application_dir", return_value=app_dir),
        patch.object(paths, "get_app_data_dir", return_value=appdata),
        patch.object(sys, "frozen", True, create=True),
        patch.object(sys, "executable", str(exe_fake)),
    ):
        # 1. Nothing exists yet -> returns non-existent installed_runtime (never sys.executable!)
        fallback = paths.get_python_exe()
        assert fallback == app_dir / "runtime" / "python.exe"
        assert paths.is_usable_external_python(fallback) is False

        # 2. AppData venv layout (runtime/Scripts/python.exe created by installer/uv) is found cleanly
        appdata_scripts_py = appdata / "runtime" / "Scripts" / "python.exe"
        appdata_scripts_py.parent.mkdir(parents=True)
        appdata_scripts_py.write_bytes(b"")
        assert paths.get_python_exe() == appdata_scripts_py
        assert paths.is_usable_external_python(appdata_scripts_py) is True

        # 3. Bundle-local runtime overrides AppData runtime when present
        bundle_scripts_py = app_dir / "runtime" / "Scripts" / "python.exe"
        bundle_scripts_py.parent.mkdir(parents=True)
        bundle_scripts_py.write_bytes(b"")
        assert paths.get_python_exe() == bundle_scripts_py


def test_find_uv_discovers_bundled_uv_exe(tmp_path: Path) -> None:
    app_dir = tmp_path / "app"
    app_dir.mkdir()
    bundled_uv = app_dir / "uv.exe"
    bundled_uv.write_bytes(b"")

    with (
        patch.object(addons.shutil, "which", return_value=None),
        patch.object(addons, "get_application_dir", return_value=app_dir),
        patch.object(addons, "get_app_data_dir", return_value=tmp_path / "appdata"),
        patch.object(addons, "get_python_exe", return_value=tmp_path / "none" / "python.exe"),
    ):
        assert addons.find_uv() == bundled_uv


def test_thin_gui_discovers_packaged_pymss_catalog_without_runtime(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """All users see the full PyMSS catalog even in thin GUI without an installed runtime."""
    missing_python = tmp_path / "other_user" / "runtime" / "python.exe"
    monkeypatch.setattr(pymss_catalog, "get_python_exe", lambda: missing_python)
    real_find_spec = importlib.util.find_spec
    monkeypatch.setattr(
        importlib.util,
        "find_spec",
        lambda name, package=None: None if name == "pymss" else real_find_spec(name, package),
    )

    specs, _cats = pymss_catalog.load_pymss_catalog()
    assert len(specs) > 100

    manager = ModelManager(
        artifact_store=ArtifactStore(tmp_path / "artifacts"),
        local_store=LocalModelStore(tmp_path / "local"),
    )
    assert len(manager.get_all_models()) > 100
