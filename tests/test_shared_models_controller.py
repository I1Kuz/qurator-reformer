"""Controller side of the shared models store: folder setting, storage state, delete errors, boot migration."""

from __future__ import annotations

import json
from pathlib import Path
from typing import cast
from unittest.mock import patch

import pytest

from app.core.models_location import ModelsLocation
from app.inference.artifacts import ArtifactStore
from app.inference.queue_manager import QueueManager
from app.models.local_store import LocalModelStore
from app.models.manager import ModelManager
from app.storage.settings import SettingsManager
from app.ui_core.controller import AppController, ControllerError
from tests.test_webui_controller import FakeQueue


def _controller(
    tmp_path: Path,
    *,
    kind: str = "shared",
    legacy_store: Path | None = None,
    startup_models_dir: str = "",
) -> AppController:
    settings_dir = tmp_path / "settings"
    settings_dir.mkdir(parents=True, exist_ok=True)
    with patch("app.storage.settings.get_settings_dir", return_value=settings_dir):
        sm = SettingsManager()
    sm.settings_file = settings_dir / "settings.json"
    sm.settings.models_dir = startup_models_dir
    shared = tmp_path / "shared"
    mm = ModelManager(
        artifact_store=ArtifactStore(shared / "artifact_store", user_root=tmp_path / "user", legacy_cache_dirs=[]),
        local_store=LocalModelStore(tmp_path / "user"),
        include_pymss_catalog=False,
    )
    loc = ModelsLocation(shared.resolve(), "shared" if kind == "shared" else "user")
    return AppController(
        settings_manager=sm,
        model_manager=mm,
        queue_manager=cast(QueueManager, cast(object, FakeQueue())),
        models_location=loc,
        legacy_store_dir=legacy_store,
    )


def test_state_reports_active_models_folder(tmp_path: Path) -> None:
    ctl = _controller(tmp_path)
    storage = ctl.get_state()["storage"]
    assert storage == {
        "models_dir": str((tmp_path / "shared").resolve()),
        "kind": "shared",
        "shared": True,
        "configured": "",
        "restart_required": False,
        "configured_unavailable": False,
        "migrating": False,
    }
    assert _controller(tmp_path / "b", kind="user").get_state()["storage"]["shared"] is False


def test_set_models_dir_validates_and_persists(tmp_path: Path) -> None:
    ctl = _controller(tmp_path)
    picked = tmp_path / "picked"
    picked.mkdir()
    state = ctl.set_models_dir(str(picked))
    assert state["storage"]["configured"] == str(picked.resolve())
    assert state["storage"]["restart_required"] is True
    saved = json.loads(ctl.settings_manager.settings_file.read_text(encoding="utf-8"))
    assert saved["models_dir"] == str(picked.resolve())
    state = ctl.set_models_dir("")
    assert state["storage"]["configured"] == "" and state["storage"]["restart_required"] is False
    with pytest.raises(ControllerError) as exc:
        _ = ctl.set_models_dir("relative\\dir")
    assert exc.value.code == "INVALID_MODELS_DIR"
    with pytest.raises(ControllerError):
        _ = ctl.set_models_dir(str(tmp_path / "missing"))
    with pytest.raises(ControllerError):
        _ = ctl.update_settings({"models_dir": str(picked)})  # only via set_models_dir (validated)


def test_settings_manager_sanitizes_models_dir(tmp_path: Path) -> None:
    settings_dir = tmp_path / "s"
    settings_dir.mkdir()
    _ = (settings_dir / "settings.json").write_text(json.dumps({"models_dir": 5}), encoding="utf-8")
    with patch("app.storage.settings.get_settings_dir", return_value=settings_dir):
        sm = SettingsManager()
    assert sm.settings.models_dir == ""


def test_delete_permission_error_is_reported(tmp_path: Path) -> None:
    ctl = _controller(tmp_path)
    mm = ctl.model_manager
    model_id = "demucs.htdemucs"

    class _Info:
        def __init__(self, real: object) -> None:
            self.spec = getattr(real, "spec")
            self.metadata = getattr(real, "metadata")
            self.managed_bytes = 10

    real = mm.get_model_hub_info(model_id)
    assert real is not None
    with (
        patch.object(mm, "get_model_hub_info", return_value=_Info(real)),
        patch.object(mm, "delete_model_cache", side_effect=PermissionError(13, "Access is denied")),
        pytest.raises(ControllerError) as exc,
    ):
        _ = ctl.delete_model_cache(model_id)
    assert exc.value.code == "PERMISSION_DENIED"
    assert str((tmp_path / "shared").resolve()) in exc.value.message


def _legacy_store(tmp_path: Path) -> Path:
    legacy = tmp_path / "legacy" / "artifact_store"
    rev = legacy / "demucs_infer" / "m.x" / "1.0.0"
    rev.mkdir(parents=True)
    _ = (rev / "w.th").write_bytes(b"w" * 64)
    _ = (rev / ".ready.json").write_text("{}", encoding="utf-8")
    return legacy


def test_migration_runs_in_background_after_boot(tmp_path: Path) -> None:
    ctl = _controller(tmp_path, legacy_store=_legacy_store(tmp_path))
    events: list[tuple[str, dict[str, object]]] = []
    ctl.set_emitter(lambda kind, payload: events.append((kind, payload)))
    thread = ctl.start_background_tasks()
    assert thread is not None and thread.daemon
    thread.join(timeout=30)
    assert not thread.is_alive()
    assert (tmp_path / "shared" / "artifact_store" / "demucs_infer" / "m.x" / "1.0.0" / "w.th").is_file()
    phases = [p.get("phase") for k, p in events if k == "models_migration"]
    assert phases == ["started", "done"]
    done = next(p for k, p in events if k == "models_migration" and p.get("phase") == "done")
    assert done["moved"] == 1 and done["pending"] is False
    assert "shared folder" in str(next(p for k, p in events if k == "models_migration")["message"])
    assert ("state" in [k for k, _p in events]) and ctl.get_state()["storage"]["migrating"] is False
    assert _controller(tmp_path / "c").start_background_tasks() is None


def test_migration_errors_are_logged_and_reported(tmp_path: Path, caplog: pytest.LogCaptureFixture) -> None:
    ctl = _controller(tmp_path, legacy_store=_legacy_store(tmp_path))
    events: list[tuple[str, dict[str, object]]] = []
    ctl.set_emitter(lambda kind, payload: events.append((kind, payload)))
    with patch("app.ui_core.models_storage.migrate_weights", side_effect=RuntimeError("disk on fire")):
        thread = ctl.start_background_tasks()
        assert thread is not None
        thread.join(timeout=30)
    assert [p.get("phase") for k, p in events if k == "models_migration"] == ["started", "failed"]
    assert "disk on fire" in caplog.text
    assert ctl.get_state()["storage"]["migrating"] is False


def test_unavailable_configured_folder_is_reported(tmp_path: Path) -> None:
    ctl = _controller(tmp_path, startup_models_dir="D:\\Unplugged\\Models")
    storage = ctl.get_state()["storage"]
    assert storage["configured_unavailable"] is True
    assert storage["configured"] == "D:\\Unplugged\\Models"
    events: list[tuple[str, dict[str, object]]] = []
    ctl.set_emitter(lambda kind, payload: events.append((kind, payload)))
    _ = ctl.start_background_tasks()
    warnings = [p for k, p in events if k == "error"]
    assert warnings and "D:\\Unplugged\\Models" in str(warnings[0]["message"])
    assert _controller(tmp_path / "b").get_state()["storage"]["configured_unavailable"] is False


def test_bridge_models_folder_calls(tmp_path: Path) -> None:
    from app.webui.bridge import WebApi

    ctl = _controller(tmp_path)
    api = WebApi(ctl)
    picked = tmp_path / "picked"
    picked.mkdir()
    with patch.object(api, "_dialog", return_value=[str(picked)]):
        res = api.pick_models_folder()
    assert res["ok"] is True and res["data"]["storage"]["configured"] == str(picked.resolve())
    with patch.object(api, "_dialog", return_value=[str(tmp_path / "gone")]):
        res = api.pick_models_folder()
    assert res["ok"] is False and res["error"]["code"] == "INVALID_MODELS_DIR"
    res = api.reset_models_folder()
    assert res["ok"] is True and res["data"]["storage"]["configured"] == ""
