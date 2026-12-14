import contextlib
import os
import sys
from pathlib import Path

# Ensure src/ is in the PYTHONPATH so imports like `from app.core...` work
current_dir = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(current_dir))

from app.core.logging import setup_logging
from app.core.models_location import activate_models_location
from app.core.paths import (
    ensure_directories,
    find_unused_user_runtime,
    get_legacy_user_models_dir,
    get_user_data_dir,
)
from app.models.store_migration import migrate_user_metadata


def _enable_dpi_awareness() -> None:
    """Enables Per-Monitor V2 DPI awareness on Windows to prevent UI blurriness."""
    if sys.platform != "win32":
        return
    import ctypes

    with contextlib.suppress(Exception):
        # PROCESS_PER_MONITOR_DPI_AWARE_V2 = 2 (Windows 10 1703+)
        _ = ctypes.windll.shcore.SetProcessDpiAwareness(2)
        return
    with contextlib.suppress(Exception):
        # Fallback for Windows 8.1 / older Windows 10
        _ = ctypes.windll.shcore.SetProcessDpiAwareness(1)
        return
    with contextlib.suppress(Exception):
        # Fallback for older Windows
        _ = ctypes.windll.user32.SetProcessDPIAware()


def _show_fatal_error(title: str, message: str) -> None:
    if sys.platform == "win32":
        import ctypes

        with contextlib.suppress(Exception):
            _ = ctypes.windll.user32.MessageBoxW(None, message, title, 0x10)
            return
    print(f"{title}: {message}", file=sys.stderr)


def main() -> None:
    _enable_dpi_awareness()
    ensure_directories()
    logger = setup_logging()
    unused_runtime = find_unused_user_runtime()
    if unused_runtime is not None:
        logger.warning("Unused per-user AI runtime (the shared one is used); you can delete it: %s", unused_runtime)
    # Weights folder shared by all users of this PC when possible; exported to the worker via env.
    models_location = activate_models_location()
    logger.info("Models folder: %s (%s)", models_location.path, models_location.kind)
    # After logging is set up, so failed moves are logged.
    _ = migrate_user_metadata(get_legacy_user_models_dir(), get_user_data_dir())
    # Force the library to use our models directory
    os.environ["BS_ROFORMER_MODELS_PATH"] = str(models_location.path)

    from app.webui.app import run_web_ui, webview_available

    if not webview_available():
        msg = "pywebview / Microsoft Edge WebView2 Runtime is required to run BS-RoFormer Infer Studio."
        logger.error(msg)
        _show_fatal_error("BS-RoFormer Infer Studio", msg)
        sys.exit(1)

    run_web_ui(debug="--debug" in sys.argv)


if __name__ == "__main__":
    main()
