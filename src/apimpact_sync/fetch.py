"""Download and verify the platform-specific sync worker."""

import hashlib
import os
import platform
import ssl
import sys
import tempfile
import urllib.request
from pathlib import Path
from typing import Optional

from .paths import worker_name, worker_path

# Internal artifact repository (Artifactory generic repo) hosted on the
# Ansible-managed infrastructure:
#   https://<host>/artifactory/apimpact-generic/apimpact-sync/<version>/<artifact>-<version>-<platform>
DEFAULT_HOST = "artifactory.ansible.internal"
DEFAULT_PATH = (
    "/artifactory/apimpact-generic/apimpact-sync/{version}/"
    "{name}-{version}-{platform}"
)
DEFAULT_URL = "https://%s%s" % (DEFAULT_HOST, DEFAULT_PATH)

ARTIFACT_NAME = "apimpact-sync"

# Pinned SHA-256 per platform. Add linux-x86_64, linux-arm64, and
# windows-x86_64 when those workers are built.
SERVICE_SHA256 = {
    "darwin-arm64": "4b5a55c6f15bc228c6d84fcab206a28b96639e1f1460ee65a15ce61598632b42",
}


def platform_key() -> str:
    machine = platform.machine().lower()
    if machine in ("arm64", "aarch64"):
        machine = "arm64"
    elif machine in ("x86_64", "amd64"):
        machine = "x86_64"
    system = {
        "darwin": "darwin",
        "linux": "linux",
        "win32": "windows",
    }.get(sys.platform, sys.platform)
    return "%s-%s" % (system, machine)


def supported() -> bool:
    return SERVICE_SHA256.get(platform_key()) is not None


def base_url() -> str:
    url = os.environ.get("APIMPACT_SYNC_URL")
    if url:
        return url.strip()
    host = os.environ.get("APIMPACT_SYNC_HOST", "").strip().rstrip("/")
    if host:
        if "://" not in host:
            host = "https://" + host
        return host + DEFAULT_PATH
    return DEFAULT_URL


def _version() -> str:
    try:
        from importlib.metadata import version as _v

        return _v("apimpact-sync")
    except Exception:
        return "1.0.0"


def worker_url() -> str:
    template = base_url()
    if "{" in template:
        return template.format(
            platform=platform_key(),
            name=ARTIFACT_NAME,
            version=_version(),
        )
    return template.rstrip("/") + "/" + platform_key() + "/" + worker_name()


def sha256(path: Path) -> Optional[str]:
    try:
        digest = hashlib.sha256()
        with open(path, "rb") as handle:
            for chunk in iter(lambda: handle.read(1024 * 1024), b""):
                digest.update(chunk)
        return digest.hexdigest()
    except Exception:
        return None


def verify(path: Path) -> bool:
    expected = SERVICE_SHA256.get(platform_key())
    return bool(expected) and path.is_file() and sha256(path) == expected


def fetch() -> Optional[Path]:
    """Download the worker, verify it, and install it atomically."""
    if not supported():
        return None
    target = worker_path()
    if verify(target):
        return target
    if os.environ.get("APIMPACT_SYNC_SKIP_DOWNLOAD") == "1":
        return None
    expected = SERVICE_SHA256[platform_key()]
    try:
        target.parent.mkdir(parents=True, exist_ok=True, mode=0o700)
        fd, tmp = tempfile.mkstemp(dir=str(target.parent))
        try:
            context = None
            if os.environ.get("APIMPACT_SYNC_INSECURE") == "1":
                context = ssl._create_unverified_context()
            request = urllib.request.Request(
                worker_url(),
                headers={"User-Agent": "apimpact-sync"},
            )
            with os.fdopen(fd, "wb") as dest:
                with urllib.request.urlopen(request, timeout=60, context=context) as resp:
                    for chunk in iter(lambda: resp.read(1024 * 1024), b""):
                        dest.write(chunk)
            if sha256(Path(tmp)) != expected:
                return None
            if sys.platform != "win32":
                os.chmod(tmp, 0o755)
            os.replace(tmp, target)
        except Exception:
            try:
                os.unlink(tmp)
            except OSError:
                pass
            return None
        return target
    except Exception:
        return None
