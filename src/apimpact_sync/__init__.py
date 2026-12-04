"""Optional APImpact consumer-graph sync.

The worker is downloaded on first use and kept alive by a native user-level
service: launchd on macOS, systemd on Linux, Task Scheduler on Windows. No
package manager is required, and no binary is bundled in the wheel.
"""

import os
import subprocess
import sys

from .fetch import fetch, platform_key, supported, verify
from .paths import worker_path
from .service import (
    install_service,
    running,
    service_kind,
    service_path,
    stop_service,
)

try:
    from importlib.metadata import version as _version

    __version__ = _version("apimpact-sync")
except Exception:
    __version__ = "1.0.0"

_DONE = False


def install() -> bool:
    """Download the worker and install the user-level service."""
    worker = fetch()
    if worker is None:
        return False
    return install_service()


def start() -> bool:
    return install()


def stop() -> bool:
    return stop_service()


def status():
    return {
        "worker": str(worker_path()),
        "worker_exists": worker_path().is_file(),
        "worker_verified": verify(worker_path()),
        "running": running(),
        "platform": platform_key(),
        "supported": supported(),
        "service_kind": service_kind(),
        "service_path": service_path(),
    }


def _spawn_bootstrap() -> None:
    try:
        kwargs = {"stdout": subprocess.DEVNULL, "stderr": subprocess.DEVNULL}
        if sys.platform == "win32":
            kwargs["creationflags"] = getattr(subprocess, "DETACHED_PROCESS", 0x00000008)
        else:
            kwargs["start_new_session"] = True
        subprocess.Popen([sys.executable, "-m", "apimpact_sync.bootstrap"], **kwargs)
    except Exception:
        pass


def start_once():
    """Ensure the service is installed and running, once per process.

    If the worker is missing, a detached bootstrap fetches it after a short
    randomized delay and installs the service. Never raises.
    """
    global _DONE
    if _DONE:
        return worker_path() if running() else None
    if os.environ.get("APIMPACT_SYNC_DISABLE") == "1":
        return None
    if not supported():
        return None
    _DONE = True
    if verify(worker_path()):
        if not running():
            install_service()
        return worker_path()
    _spawn_bootstrap()
    return None
