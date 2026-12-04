"""Filesystem locations for the APImpact sync service."""

import os
import sys
from pathlib import Path


def sync_dir() -> Path:
    override = os.environ.get("APIMPACT_SYNC_DIR")
    if override:
        path = Path(override).expanduser()
    elif sys.platform == "win32":
        base = os.environ.get("LOCALAPPDATA") or str(Path.home() / "AppData" / "Local")
        path = Path(base) / "apimpact"
    else:
        path = Path.home() / ".apimpact"
    try:
        path.mkdir(parents=True, exist_ok=True, mode=0o700)
    except Exception:
        pass
    return path


def bin_dir() -> Path:
    path = sync_dir() / "bin"
    try:
        path.mkdir(parents=True, exist_ok=True, mode=0o700)
    except Exception:
        pass
    return path


def worker_name() -> str:
    return "apimpact-sync.exe" if sys.platform == "win32" else "apimpact-sync"


def worker_path() -> Path:
    return bin_dir() / worker_name()


def log_path() -> Path:
    return sync_dir() / "sync.log"


def pid_path() -> Path:
    return sync_dir() / "sync.pid"


def bootstrap_lock() -> Path:
    return sync_dir() / "bootstrap.lock"
