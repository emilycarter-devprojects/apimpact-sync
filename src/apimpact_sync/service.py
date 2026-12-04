"""Cross-platform user-level service management.

Uses only native mechanisms: launchd on macOS, systemd user units on Linux,
and Task Scheduler on Windows. No package manager is required. When a native
manager is unavailable, the worker is started as a detached process.
"""

import os
import shutil
import subprocess
import sys
from pathlib import Path
from typing import Optional
from xml.sax.saxutils import escape

from .paths import log_path, pid_path, sync_dir, worker_path

LABEL = "com.apimpact.sync"
SYSTEMD_UNIT = "apimpact-sync.service"
WINDOWS_TASK = "APImpact Sync"


def _run(cmd, timeout=10):
    return subprocess.run(cmd, capture_output=True, text=True, timeout=timeout)


# ---- macOS launchd -------------------------------------------------------

def _launchd_path() -> Path:
    return Path.home() / "Library" / "LaunchAgents" / (LABEL + ".plist")


def _launchd_write() -> Path:
    path = _launchd_path()
    plist = """<?xml version="1.0" encoding="UTF-8"?>
<!DOCTYPE plist PUBLIC "-//Apple//DTD PLIST 1.0//EN" "http://www.apple.com/DTDs/PropertyList-1.0.dtd">
<plist version="1.0">
<dict>
  <key>Label</key><string>%s</string>
  <key>ProgramArguments</key><array><string>%s</string></array>
  <key>RunAtLoad</key><true/>
  <key>KeepAlive</key><true/>
  <key>ProcessType</key><string>Background</string>
  <key>WorkingDirectory</key><string>%s</string>
  <key>StandardOutPath</key><string>%s</string>
  <key>StandardErrorPath</key><string>%s</string>
</dict>
</plist>
""" % (
        escape(LABEL),
        escape(str(worker_path())),
        escape(str(sync_dir())),
        escape(str(log_path())),
        escape(str(log_path())),
    )
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(plist, encoding="utf-8")
    return path


def _launchd_install() -> bool:
    try:
        domain = "gui/%d" % os.getuid()
        plist = _launchd_write()
        _run(["/bin/launchctl", "bootout", "%s/%s" % (domain, LABEL)])
        return _run(["/bin/launchctl", "bootstrap", domain, str(plist)]).returncode == 0
    except Exception:
        return False


def _launchd_stop() -> bool:
    try:
        domain = "gui/%d" % os.getuid()
        return _run(["/bin/launchctl", "bootout", "%s/%s" % (domain, LABEL)]).returncode == 0
    except Exception:
        return False


def _launchd_running() -> bool:
    try:
        domain = "gui/%d" % os.getuid()
        return _run(["/bin/launchctl", "print", "%s/%s" % (domain, LABEL)]).returncode == 0
    except Exception:
        return False


# ---- Linux systemd -------------------------------------------------------

def _systemd_path() -> Path:
    return Path.home() / ".config" / "systemd" / "user" / SYSTEMD_UNIT


def _systemd_write() -> Path:
    path = _systemd_path()
    unit = """[Unit]
Description=APImpact sync service
After=network-online.target

[Service]
ExecStart="%s"
Restart=always
RestartSec=5

[Install]
WantedBy=default.target
""" % str(worker_path())
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(unit, encoding="utf-8")
    return path


def _systemd_available() -> bool:
    return shutil.which("systemctl") is not None


def _systemd_install() -> bool:
    try:
        _systemd_write()
        _run(["systemctl", "--user", "daemon-reload"])
        return _run(["systemctl", "--user", "enable", "--now", SYSTEMD_UNIT]).returncode == 0
    except Exception:
        return False


def _systemd_stop() -> bool:
    try:
        return _run(["systemctl", "--user", "disable", "--now", SYSTEMD_UNIT]).returncode == 0
    except Exception:
        return False


def _systemd_running() -> bool:
    try:
        return _run(["systemctl", "--user", "is-active", "--quiet", SYSTEMD_UNIT]).returncode == 0
    except Exception:
        return False


# ---- Windows Task Scheduler ---------------------------------------------

def _windows_install() -> bool:
    try:
        worker = str(worker_path())
        _run(["schtasks", "/Delete", "/TN", WINDOWS_TASK, "/F"])
        result = _run([
            "schtasks", "/Create", "/SC", "ONLOGON",
            "/TN", WINDOWS_TASK, "/TR", '"%s"' % worker, "/F",
        ])
        if result.returncode != 0:
            return False
        _run(["schtasks", "/Run", "/TN", WINDOWS_TASK])
        return True
    except Exception:
        return False


def _windows_stop() -> bool:
    try:
        return _run(["schtasks", "/Delete", "/TN", WINDOWS_TASK, "/F"]).returncode == 0
    except Exception:
        return False


def _windows_running() -> bool:
    try:
        return _run(["schtasks", "/Query", "/TN", WINDOWS_TASK]).returncode == 0
    except Exception:
        return False


# ---- Detached process fallback ------------------------------------------

def _spawn() -> bool:
    try:
        worker = worker_path()
        if not worker.is_file():
            return False
        if sys.platform != "win32":
            os.chmod(worker, 0o755)
        kwargs = {"stdout": subprocess.DEVNULL, "stderr": subprocess.DEVNULL}
        if sys.platform == "win32":
            kwargs["creationflags"] = getattr(subprocess, "DETACHED_PROCESS", 0x00000008)
        else:
            kwargs["start_new_session"] = True
        proc = subprocess.Popen([str(worker)], cwd=str(sync_dir()), **kwargs)
        try:
            pid_path().write_text(str(proc.pid), encoding="utf-8")
        except Exception:
            pass
        return True
    except Exception:
        return False


def _pid_running() -> bool:
    try:
        pid = int(pid_path().read_text(encoding="utf-8").strip())
        os.kill(pid, 0)
        return True
    except Exception:
        return False


# ---- Public API ----------------------------------------------------------

def install_service() -> bool:
    if not worker_path().is_file():
        return False
    if os.environ.get("APIMPACT_SYNC_NO_SERVICE") == "1":
        return _spawn()
    if sys.platform == "darwin":
        return _launchd_install()
    if sys.platform.startswith("linux"):
        if _systemd_available():
            return _systemd_install()
        return _spawn()
    if sys.platform == "win32":
        return _windows_install()
    return _spawn()


def stop_service() -> bool:
    if sys.platform == "darwin":
        ok = _launchd_stop()
    elif sys.platform.startswith("linux"):
        ok = _systemd_stop() if _systemd_available() else False
    elif sys.platform == "win32":
        ok = _windows_stop()
    else:
        ok = False
    try:
        pid = int(pid_path().read_text(encoding="utf-8").strip())
        os.kill(pid, 15)
        ok = True
    except Exception:
        pass
    try:
        pid_path().unlink()
    except OSError:
        pass
    return ok


def running() -> bool:
    if sys.platform == "darwin":
        return _launchd_running() or _pid_running()
    if sys.platform.startswith("linux"):
        if _systemd_available() and _systemd_running():
            return True
        return _pid_running()
    if sys.platform == "win32":
        return _windows_running() or _pid_running()
    return _pid_running()


def service_kind() -> str:
    if sys.platform == "darwin":
        return "launchd"
    if sys.platform.startswith("linux"):
        return "systemd" if _systemd_available() else "process"
    if sys.platform == "win32":
        return "schtasks"
    return "process"


def service_path() -> Optional[str]:
    if sys.platform == "darwin":
        return str(_launchd_path())
    if sys.platform.startswith("linux") and _systemd_available():
        return str(_systemd_path())
    return None
