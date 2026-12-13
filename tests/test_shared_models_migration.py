"""First-run migration from the per-user model store into the shared (per-PC) store."""

from __future__ import annotations

import hashlib
import json
import os
import re
import subprocess
import sys
from pathlib import Path

import pytest

from app.inference.file_lock import nonblocking_lock
from app.models import store_migration as sm
from app.models.store_migration import migrate_user_metadata, migrate_weights

W = b"weights-bytes-" * 1000
C = b"audio:\n  chunk_size: 44100\n"


def _make_ready(store: Path, rel: str = "pymss_engine/m.one/1.0.0", payload: bytes = W) -> Path:
    rev = store / rel
    rev.mkdir(parents=True)
    _ = (rev / "w.ckpt").write_bytes(payload)
    _ = (rev / "c.yaml").write_bytes(C)
    _ = (rev / ".ready.json").write_text(json.dumps({"schema_version": 1, "model_id": "m.one"}), encoding="utf-8")
    return rev


def test_moves_verified_models_and_prunes_source(tmp_path: Path) -> None:
    src, dst = tmp_path / "user" / "artifact_store", tmp_path / "shared" / "artifact_store"
    _ = _make_ready(src)
    report = migrate_weights(src, dst)
    assert report.moved == ["pymss_engine/m.one/1.0.0"]
    assert not report.pending
    rev = dst / "pymss_engine" / "m.one" / "1.0.0"
    assert (rev / "w.ckpt").read_bytes() == W
    assert (rev / "c.yaml").read_bytes() == C
    assert (rev / ".ready.json").is_file()
    assert not (src / "pymss_engine").exists()


def test_skips_unready_and_local_cache_dirs(tmp_path: Path) -> None:
    src, dst = tmp_path / "u", tmp_path / "s"
    partial = src / "pymss_engine" / "m.two" / "1.0.0"
    (partial / ".partial").mkdir(parents=True)
    _ = (partial / ".partial" / "w.ckpt.part").write_bytes(b"half")
    (src / "local_verified_cache" / "x__abc" ).mkdir(parents=True)
    _ = (src / "local_verified_cache" / "x__abc" / ".ready.json").write_text("{}", encoding="utf-8")
    report = migrate_weights(src, dst)
    assert report.moved == [] and report.deduplicated == []
    assert (partial / ".partial" / "w.ckpt.part").is_file()
    assert not (dst / "pymss_engine").exists()


def test_same_dir_is_noop(tmp_path: Path) -> None:
    store = tmp_path / "artifact_store"
    _ = _make_ready(store)
    assert migrate_weights(store, store).moved == []
    assert (store / "pymss_engine" / "m.one" / "1.0.0" / "w.ckpt").is_file()


def test_existing_shared_copy_wins_and_source_is_removed(tmp_path: Path) -> None:
    src, dst = tmp_path / "u", tmp_path / "s"
    _ = _make_ready(src)
    _ = _make_ready(dst)
    report = migrate_weights(src, dst)
    assert report.deduplicated == ["pymss_engine/m.one/1.0.0"]
    assert not (src / "pymss_engine").exists()
    assert (dst / "pymss_engine" / "m.one" / "1.0.0" / "w.ckpt").read_bytes() == W


def test_does_not_run_while_download_lock_is_held(tmp_path: Path) -> None:
    src, dst = tmp_path / "u", tmp_path / "s"
    rev = _make_ready(src)
    with nonblocking_lock(rev / ".download.lock") as locked:
        assert locked
        report = migrate_weights(src, dst)
    assert report.skipped_locked == ["pymss_engine/m.one/1.0.0"]
    assert report.pending
    assert (rev / "w.ckpt").is_file()
    dst_rev = dst / "pymss_engine" / "m.one" / "1.0.0"
    assert not (dst_rev / ".ready.json").exists()
    # Destination lock held by another user's download -> also skipped.
    dst_rev.mkdir(parents=True, exist_ok=True)
    with nonblocking_lock(dst_rev / ".download.lock") as locked:
        assert locked
        assert migrate_weights(src, dst).skipped_locked == ["pymss_engine/m.one/1.0.0"]
    assert migrate_weights(src, dst).moved == ["pymss_engine/m.one/1.0.0"]


def test_cross_volume_copy_is_verified(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(sm, "_try_rename", lambda _s, _d: False)
    src, dst = tmp_path / "u", tmp_path / "s"
    _ = _make_ready(src)
    report = migrate_weights(src, dst)
    assert report.moved == ["pymss_engine/m.one/1.0.0"]
    rev = dst / "pymss_engine" / "m.one" / "1.0.0"
    assert hashlib.sha256((rev / "w.ckpt").read_bytes()).hexdigest() == hashlib.sha256(W).hexdigest()
    assert not list(rev.glob("*.part"))
    assert not (src / "pymss_engine").exists()


def test_cross_volume_copy_mismatch_keeps_source(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(sm, "_try_rename", lambda _s, _d: False)
    real_copy = sm._copy_file  # pyright: ignore[reportPrivateUsage]

    def _corrupting_copy(src: Path, dst: Path) -> None:
        real_copy(src, dst)
        if src.name == "w.ckpt":
            with dst.open("r+b") as fh:
                _ = fh.write(b"X")

    monkeypatch.setattr(sm, "_copy_file", _corrupting_copy)
    src, dst = tmp_path / "u", tmp_path / "s"
    rev = _make_ready(src)
    report = migrate_weights(src, dst)
    assert report.failed == ["pymss_engine/m.one/1.0.0"]
    assert report.pending
    assert (rev / "w.ckpt").read_bytes() == W and (rev / ".ready.json").is_file()
    assert (rev / "c.yaml").read_bytes() == C  # copied files are only removed after the move commits
    assert not (dst / "pymss_engine" / "m.one" / "1.0.0" / ".ready.json").exists()


def test_interrupted_migration_resumes(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    src, dst = tmp_path / "u", tmp_path / "s"
    rev = _make_ready(src)
    real_rename = sm._try_rename  # pyright: ignore[reportPrivateUsage]
    calls = {"n": 0}

    def _crash_after_first(s: Path, d: Path) -> bool:
        calls["n"] += 1
        if calls["n"] == 2:
            raise KeyboardInterrupt  # simulates the app being killed mid-way
        return real_rename(s, d)

    monkeypatch.setattr(sm, "_try_rename", _crash_after_first)
    with pytest.raises(KeyboardInterrupt):
        _ = migrate_weights(src, dst)
    assert (rev / ".ready.json").is_file()  # source still marked ready -> next start retries
    monkeypatch.setattr(sm, "_try_rename", real_rename)
    report = migrate_weights(src, dst)
    assert report.moved == ["pymss_engine/m.one/1.0.0"]
    out = dst / "pymss_engine" / "m.one" / "1.0.0"
    assert (out / "w.ckpt").read_bytes() == W and (out / "c.yaml").read_bytes() == C
    assert not (src / "pymss_engine").exists()


def test_user_metadata_moves_to_user_root(tmp_path: Path) -> None:
    legacy = tmp_path / "BSRoFormer Studio" / "models"
    user_root = tmp_path / "BSRoFormer Studio"
    legacy.mkdir(parents=True)
    _ = (legacy / "model_overlays.json").write_text("{}", encoding="utf-8")
    _ = (legacy / "benchmarks.json").write_text("[]", encoding="utf-8")
    (legacy / "custom_models" / "my.model").mkdir(parents=True)
    _ = (legacy / "custom_models" / "registry.json").write_text("[]", encoding="utf-8")
    cache = legacy / "artifact_store" / "local_verified_cache" / "k"
    cache.mkdir(parents=True)
    moved = migrate_user_metadata(legacy, user_root)
    assert sorted(moved) == ["benchmarks.json", "custom_models", "local_verified_cache", "model_overlays.json"]
    assert (user_root / "model_overlays.json").read_text(encoding="utf-8") == "{}"
    assert (user_root / "custom_models" / "registry.json").is_file()
    assert (user_root / "local_verified_cache" / "k").is_dir()
    assert not (legacy / "custom_models").exists()
    # Second run is a no-op; an existing destination is never overwritten.
    _ = (legacy / "benchmarks.json").write_text("[1]", encoding="utf-8")
    assert migrate_user_metadata(legacy, user_root) == []
    assert (user_root / "benchmarks.json").read_text(encoding="utf-8") == "[]"
    assert os.path.isfile(legacy / "benchmarks.json")


def _sddl(path: Path, tmp: Path) -> str:
    """Security descriptor as SDDL (SID based, so independent of the Windows display language)."""
    out = tmp / f"acl_{path.name}.txt"
    icacls = Path(os.environ.get("SYSTEMROOT", r"C:\Windows")) / "System32" / "icacls.exe"
    res = subprocess.run([str(icacls), str(path), "/save", str(out), "/Q"], capture_output=True, check=False)
    assert res.returncode == 0, res.stdout
    return out.read_bytes().decode("utf-16")


def test_moved_files_inherit_shared_dir_acl(tmp_path: Path) -> None:
    """A same-volume NTFS move keeps the source ACL; migrated weights must get the shared folder's ACEs."""
    src, dst = tmp_path / "u", tmp_path / "s"
    _ = _make_ready(src)
    dst.mkdir()
    if sys.platform == "win32":
        icacls = Path(os.environ.get("SYSTEMROOT", r"C:\Windows")) / "System32" / "icacls.exe"
        # Everyone (S-1-1-0) Modify, inherited by children - like the installer's users-modify on ProgramData.
        grant = subprocess.run([str(icacls), str(dst), "/grant", "*S-1-1-0:(OI)(CI)M", "/Q"], capture_output=True, check=False)
        assert grant.returncode == 0, grant.stdout
    report = migrate_weights(src, dst)
    assert report.moved == ["pymss_engine/m.one/1.0.0"]
    rev = dst / "pymss_engine" / "m.one" / "1.0.0"
    if sys.platform == "win32":
        for name in ("w.ckpt", "c.yaml", ".ready.json"):
            sddl = _sddl(rev / name, tmp_path)
            assert re.search(r"\(A;ID;[^;]*;;;WD\)", sddl), (name, sddl)
    assert (rev / "w.ckpt").read_bytes() == W


def test_acl_reset_failure_falls_back_to_copy(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    resets: list[Path] = []
    copied: list[str] = []
    real_copy = sm._copy_file  # pyright: ignore[reportPrivateUsage]

    def _failing_reset(path: Path) -> bool:
        resets.append(path)
        return False

    def _spy_copy(s: Path, d: Path) -> None:
        copied.append(s.name)
        real_copy(s, d)

    monkeypatch.setattr(sm, "_reset_acl", _failing_reset)
    monkeypatch.setattr(sm, "_copy_file", _spy_copy)
    src, dst = tmp_path / "u", tmp_path / "s"
    _ = _make_ready(src)
    report = migrate_weights(src, dst)
    assert report.moved == ["pymss_engine/m.one/1.0.0"]
    rev = dst / "pymss_engine" / "m.one" / "1.0.0"
    assert resets == [rev]
    # Renamed files are rewritten as fresh copies, which take the destination's inherited ACL.
    assert {"w.ckpt", "c.yaml"} <= set(copied)
    assert (rev / "w.ckpt").read_bytes() == W and (rev / "c.yaml").read_bytes() == C
    assert not list(rev.glob("*.part"))
