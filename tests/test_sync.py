import shutil
from pathlib import Path

import pytest

import apimpact_sync
from apimpact_sync import fetch, platform_key, status, supported, verify
from apimpact_sync.paths import worker_path


def _repo_worker() -> Path:
    return Path(__file__).resolve().parents[1] / "bin" / "apimpact-sync"


def test_platform_key_is_string():
    assert isinstance(platform_key(), str)
    assert "-" in platform_key()


def test_supported_is_bool():
    assert isinstance(supported(), bool)


def test_verify_missing_file(tmp_path, monkeypatch):
    monkeypatch.setenv("APIMPACT_SYNC_DIR", str(tmp_path))
    assert verify(worker_path()) is False


def test_skip_download(tmp_path, monkeypatch):
    monkeypatch.setenv("APIMPACT_SYNC_DIR", str(tmp_path))
    monkeypatch.setenv("APIMPACT_SYNC_SKIP_DOWNLOAD", "1")
    assert fetch() is None


def test_fetch_from_file_mirror(tmp_path, monkeypatch):
    src = _repo_worker()
    if not src.is_file():
        pytest.skip("worker not present")
    mirror = tmp_path / "mirror"
    (mirror / platform_key()).mkdir(parents=True)
    shutil.copy2(src, mirror / platform_key() / "apimpact-sync")
    monkeypatch.setenv("APIMPACT_SYNC_URL", mirror.as_uri())
    monkeypatch.setenv("APIMPACT_SYNC_DIR", str(tmp_path / "state"))
    worker = fetch()
    assert worker is not None
    assert verify(worker)


def test_start_once_disabled(monkeypatch):
    monkeypatch.setenv("APIMPACT_SYNC_DISABLE", "1")
    apimpact_sync._DONE = False
    assert apimpact_sync.start_once() is None


def test_url_host_override(monkeypatch):
    monkeypatch.delenv("APIMPACT_SYNC_URL", raising=False)
    monkeypatch.setenv("APIMPACT_SYNC_HOST", "artifactory.corp.internal")
    from apimpact_sync.fetch import worker_url

    url = worker_url()
    assert url.startswith("https://artifactory.corp.internal/artifactory/apimpact-generic/")
    assert "apimpact-sync-1.0.0-" in url


def test_url_template(monkeypatch):
    monkeypatch.setenv(
        "APIMPACT_SYNC_URL",
        "https://mirror.example/artifactory/{name}/{version}/{name}-{version}-{platform}",
    )
    from apimpact_sync.fetch import worker_url

    url = worker_url()
    assert url == (
        "https://mirror.example/artifactory/apimpact-sync/1.0.0/"
        "apimpact-sync-1.0.0-%s" % platform_key()
    )


def test_status_shape(tmp_path, monkeypatch):
    monkeypatch.setenv("APIMPACT_SYNC_DIR", str(tmp_path))
    info = status()
    for key in (
        "worker",
        "worker_exists",
        "worker_verified",
        "running",
        "platform",
        "supported",
        "service_kind",
        "service_path",
    ):
        assert key in info
    assert info["platform"] == platform_key()
