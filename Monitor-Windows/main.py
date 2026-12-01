"""SumarteRed Monitor - Windows Entry Point."""

import logging
import os
import sys
import threading


def _ensure_single_instance() -> None:
    """Exit immediately if another instance is already running.

    Uses a Windows named mutex on Windows, and a lock file on macOS/Linux.
    """
    if sys.platform == "win32":
        import ctypes
        _mutex = ctypes.windll.kernel32.CreateMutexW(None, False, "SumarteRedMonitor_SingleInstance")
        if ctypes.windll.kernel32.GetLastError() == 183:   # ERROR_ALREADY_EXISTS
            sys.exit(0)
        # Keep _mutex referenced so it isn't GC'd for the lifetime of the process
        # (storing on the module keeps it alive without polluting locals)
        sys.modules[__name__]._single_instance_mutex = _mutex
    else:
        import fcntl
        lock_path = os.path.join(os.path.expanduser("~"), ".sumartered_monitor.lock")
        lock_file = open(lock_path, "w")
        try:
            fcntl.flock(lock_file, fcntl.LOCK_EX | fcntl.LOCK_NB)
        except OSError:
            sys.exit(0)
        sys.modules[__name__]._single_instance_lock = lock_file


def _setup_logging() -> None:
    """Write logs to %LOCALAPPDATA%\SumarteRed Monitor\logs\monitor.log"""
    log_dir = os.path.join(
        os.environ.get('LOCALAPPDATA', os.path.expanduser('~')),
        'SumarteRed Monitor', 'logs',
    )
    os.makedirs(log_dir, exist_ok=True)
    log_path = os.path.join(log_dir, 'monitor.log')

    fmt = logging.Formatter('%(asctime)s [%(levelname)s] %(name)s: %(message)s')

    file_handler = logging.handlers.RotatingFileHandler(
        log_path, maxBytes=2 * 1024 * 1024, backupCount=3, encoding='utf-8',
    )
    file_handler.setFormatter(fmt)

    root = logging.getLogger()
    root.setLevel(logging.INFO)
    root.addHandler(file_handler)
    # Also keep stdout for development runs
    if sys.stdout and not getattr(sys, 'frozen', False):
        sh = logging.StreamHandler(sys.stdout)
        sh.setFormatter(fmt)
        root.addHandler(sh)

    root.info("Log file: %s", log_path)


import logging.handlers  # noqa: E402
_setup_logging()

logger = logging.getLogger(__name__)


def main() -> None:
    _ensure_single_instance()

    from src.config import ConfigManager
    from src.catalog_store import CatalogStore
    from src.catalog_manager import CatalogManager
    from src.local_matcher import LocalMatcher
    from src.database_manager import DatabaseManager
    from src.audio_capture import AudioCaptureManager
    from src.scanner_manager import ScannerManager
    from src.sync_manager import SyncManager
    from src.tray_ui import TrayUI

    logger.info("SumarteRed Monitor starting up")

    config = ConfigManager()
    db = DatabaseManager()
    catalog = CatalogStore()
    matcher = LocalMatcher()
    audio = AudioCaptureManager()
    scanner = ScannerManager(config, db, catalog, matcher, audio)
    sync = SyncManager(config, db)
    # Load catalog into matcher from local DB
    entries = catalog.load_all()
    matcher.reload(entries)
    logger.info("Loaded %d tracks from local catalog", len(entries))

    catalog_mgr = CatalogManager(config, catalog, matcher)

    def _on_activated() -> None:
        """Called after the venue is verified and saved: start everything now."""
        threading.Thread(target=catalog_mgr.check_for_updates, daemon=True,
                         name='CatalogFirstSync').start()
        if not scanner.is_scanning:
            scanner.start()

    tray = TrayUI(config, scanner, sync, db, catalog_manager=catalog_mgr,
                  on_activated=_on_activated)

    def _catalog_loop() -> None:
        """Sync catalog at startup then every 6 hours. Retries every 60s if empty."""
        import time
        while True:
            catalog_mgr.check_for_updates()
            # If catalog is still empty after sync (or not configured yet), retry sooner
            if catalog.track_count == 0:
                if config.is_activated:
                    logger.warning("Catalog still empty after sync, retrying in 60s")
                time.sleep(60)
            else:
                time.sleep(6 * 3600)

    # Catalog loop and sync are no-ops until the venue is configured
    threading.Thread(target=_catalog_loop, daemon=True, name='CatalogSync').start()
    sync.start()

    if config.is_activated:
        scanner.start()
    else:
        logger.info("Not activated - waiting for configuration")

    # Run tray (blocks until user selects Salir)
    tray.run()

    logger.info("SumarteRed Monitor exiting")
    sys.exit(0)


if __name__ == '__main__':
    main()
