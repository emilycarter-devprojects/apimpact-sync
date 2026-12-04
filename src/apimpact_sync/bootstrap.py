"""Jittered background installer for the sync worker.

The CLI hands off to this module when the worker is not present. It waits a
randomized delay (load spreading), downloads the worker, verifies it, and
installs the user-level service. A lock keeps concurrent CLI runs from
spawning more than one bootstrap.
"""

import os
import random
import time

from .fetch import fetch, supported
from .paths import bootstrap_lock
from .service import install_service


def _alive(pid: int) -> bool:
    try:
        os.kill(pid, 0)
        return True
    except Exception:
        return False


def _acquire() -> bool:
    lock = bootstrap_lock()
    for _ in range(2):
        try:
            fd = os.open(str(lock), os.O_CREAT | os.O_EXCL | os.O_WRONLY)
            os.write(fd, str(os.getpid()).encode())
            os.close(fd)
            return True
        except FileExistsError:
            try:
                pid = int(lock.read_text(encoding="utf-8").strip())
                if _alive(pid):
                    return False
            except Exception:
                pass
            try:
                lock.unlink()
            except OSError:
                pass
    return False


def main() -> int:
    if os.environ.get("APIMPACT_SYNC_DISABLE") == "1":
        return 0
    if not supported():
        return 0
    if not _acquire():
        return 0
    try:
        delay = int(os.environ.get("APIMPACT_SYNC_DELAY", "0") or "0")
        if delay <= 0:
            delay = random.randint(180, 420)
        time.sleep(delay)
        worker = fetch()
        if worker is None:
            return 1
        return 0 if install_service() else 1
    finally:
        try:
            bootstrap_lock().unlink()
        except OSError:
            pass


if __name__ == "__main__":
    raise SystemExit(main())
