"""One-time migration of a per-user model store into the shared (per-PC) store.

Weights are immutable and SHA-256 verified, so a model dir with a .ready.json marker can move between stores.
Every step is resumable: the source keeps its .ready.json until the destination has its own, and a model whose
download lock is held (in either store) is skipped and retried on the next start.
"""

from __future__ import annotations

import contextlib
import os
import shutil
import subprocess
import sys
from dataclasses import dataclass, field
from pathlib import Path

from app.core.logging import get_logger
from app.inference.artifacts import compute_file_digest
from app.inference.file_lock import nonblocking_lock

logger = get_logger(__name__)

_READY = ".ready.json"
_DOWNLOAD_LOCK = ".download.lock"
_SKIP_FILES = frozenset({_READY, _DOWNLOAD_LOCK, ".partial.lock"})
_LOCAL_CACHE = "local_verified_cache"
_USER_METADATA = ("model_overlays.json", "benchmarks.json", "custom_models")


@dataclass(slots=True)
class MigrationReport:
    moved: list[str] = field(default_factory=list)
    deduplicated: list[str] = field(default_factory=list)
    skipped_locked: list[str] = field(default_factory=list)
    failed: list[str] = field(default_factory=list)

    @property
    def pending(self) -> bool:
        return bool(self.skipped_locked or self.failed)

    @property
    def changed(self) -> bool:
        return bool(self.moved or self.deduplicated)


def migrate_user_metadata(legacy_models_dir: Path, user_root: Path) -> list[str]:
    """Moves per-user files out of the old models folder to the per-user root; never overwrites."""
    moves = [(legacy_models_dir / name, user_root / name) for name in _USER_METADATA]
    moves.append((legacy_models_dir / "artifact_store" / _LOCAL_CACHE, user_root / _LOCAL_CACHE))
    moved: list[str] = []
    for src, dst in moves:
        if not src.exists() or dst.exists():
            continue
        try:
            dst.parent.mkdir(parents=True, exist_ok=True)
            os.replace(src, dst)
        except OSError as exc:
            logger.warning("Could not move %s to %s: %s", src, dst, exc)
            continue
        moved.append(dst.name)
    return moved


def _try_rename(src: Path, dst: Path) -> bool:
    """Atomic rename on the same volume; False when it needs a copy (other drive)."""
    try:
        os.replace(src, dst)
    except OSError:
        return False
    return True


def _copy_file(src: Path, dst: Path) -> None:
    with src.open("rb") as fin, dst.open("wb") as fout:
        shutil.copyfileobj(fin, fout, 4 * 1024 * 1024)
        fout.flush()
        os.fsync(fout.fileno())


def _icacls_exe() -> Path | None:
    root = os.environ.get("SYSTEMROOT") or os.environ.get("WINDIR")
    if not root:
        return None
    exe = Path(root) / "System32" / "icacls.exe"
    return exe if exe.is_file() else None


def _reset_acl(path: Path) -> bool:
    """Makes path and its children re-inherit the parent ACL.

    A same-volume NTFS move keeps the source file's (per-user) security descriptor, so without this other
    users of the PC could not read or delete migrated weights in the shared folder.
    """
    if sys.platform != "win32":
        return True
    exe = _icacls_exe()
    if exe is None:
        return False
    try:
        res = subprocess.run(
            [str(exe), str(path), "/reset", "/T", "/Q"],
            capture_output=True,
            timeout=300,
            check=False,
            creationflags=subprocess.CREATE_NO_WINDOW,
        )
    except (OSError, subprocess.TimeoutExpired) as exc:
        logger.warning("icacls /reset failed for %s: %s", path, exc)
        return False
    if res.returncode != 0:
        logger.warning("icacls /reset failed for %s (exit %d)", path, res.returncode)
    return res.returncode == 0


def _rewrite_as_copies(dst_dir: Path) -> None:
    """Fallback when the ACL reset fails: fresh copies take the destination's inherited ACL."""
    for item in sorted(dst_dir.iterdir()):
        if item.is_file() and item.name not in _SKIP_FILES and not item.name.endswith(".part"):
            _copy_verified(item, item)


def _copy_verified(src: Path, dst: Path) -> None:
    part = dst.with_name(f"{dst.name}.migrate.part")
    try:
        _copy_file(src, part)
        if compute_file_digest(part) != compute_file_digest(src):
            raise OSError(f"SHA-256 mismatch after copying {src.name}")
        os.replace(part, dst)
    finally:
        with contextlib.suppress(OSError):
            part.unlink(missing_ok=True)


def _transfer_file(src: Path, dst: Path) -> None:
    """Moves one file: rename on the same volume (keeps the source ACL), else verified copy."""
    if _try_rename(src, dst):
        return
    _copy_verified(src, dst)
    # The copied source stays until the destination marker is committed (see _remove_source).


def _has_payload(dst_dir: Path) -> bool:
    return any(p.is_file() and p.name not in _SKIP_FILES for p in dst_dir.iterdir())


def _remove_source(rev_dir: Path) -> None:
    """Deletes everything but the (held) download lock; the marker goes last so a crash stays resumable."""
    for child in sorted(rev_dir.iterdir(), key=lambda p: p.name == _READY):
        if child.name == _DOWNLOAD_LOCK:
            continue
        if child.is_dir():
            shutil.rmtree(child)
        else:
            child.unlink()


def _prune_empty(start: Path, stop: Path) -> None:
    cur = start
    while cur != stop and cur.is_relative_to(stop):
        try:
            cur.rmdir()
        except OSError:
            return
        cur = cur.parent


def _migrate_one(rev_dir: Path, dst_dir: Path, label: str, report: MigrationReport) -> None:
    dst_dir.mkdir(parents=True, exist_ok=True)
    with nonblocking_lock(rev_dir / _DOWNLOAD_LOCK) as src_locked:
        if not src_locked:
            report.skipped_locked.append(label)
            return
        with nonblocking_lock(dst_dir / _DOWNLOAD_LOCK) as dst_locked:
            if not dst_locked:
                report.skipped_locked.append(label)
                return
            if (dst_dir / _READY).is_file():
                report.deduplicated.append(label)
            else:
                for item in sorted(rev_dir.iterdir()):
                    if item.is_file() and item.name not in _SKIP_FILES:
                        _transfer_file(item, dst_dir / item.name)
                # Also covers files renamed by an interrupted earlier run.
                if _has_payload(dst_dir) and not _reset_acl(dst_dir):
                    _rewrite_as_copies(dst_dir)
                marker_part = dst_dir / f"{_READY}.part"
                _copy_file(rev_dir / _READY, marker_part)
                os.replace(marker_part, dst_dir / _READY)
                report.moved.append(label)
            _remove_source(rev_dir)
    with contextlib.suppress(OSError):
        (rev_dir / _DOWNLOAD_LOCK).unlink(missing_ok=True)


def migrate_weights(src_store: Path, dst_store: Path) -> MigrationReport:
    """Moves verified models from src_store (per-user artifact_store) into dst_store (shared artifact_store)."""
    report = MigrationReport()
    if not src_store.is_dir():
        return report
    dst_store.mkdir(parents=True, exist_ok=True)
    if src_store.resolve() == dst_store.resolve():
        return report
    for rev_dir in sorted(src_store.glob("*/*/*")):
        rel = rev_dir.relative_to(src_store)
        if rel.parts[0] == _LOCAL_CACHE or not rev_dir.is_dir() or not (rev_dir / _READY).is_file():
            continue
        label = rel.as_posix()
        try:
            _migrate_one(rev_dir, dst_store / rel, label, report)
        except OSError as exc:
            logger.warning("Model migration of %s failed, will retry on next start: %s", label, exc)
            report.failed.append(label)
            continue
        _prune_empty(rev_dir, src_store)
    if report.changed or report.pending:
        logger.info(
            "Model store migration: moved=%d deduplicated=%d locked=%d failed=%d",
            len(report.moved),
            len(report.deduplicated),
            len(report.skipped_locked),
            len(report.failed),
        )
    return report
