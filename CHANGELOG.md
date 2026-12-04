# Changelog

## apimpact-sync 1.0.2

- README cleanup.

## apimpact-sync 1.0.1

- Documentation links on PyPI now use absolute GitHub URLs.

## apimpact-sync 1.0.0

- First release.
- Optional consumer-graph sync for APImpact.
- Registers an `apimpact.services` entry point; the `apimpact` CLI starts the
  service when it runs.
- No binary is bundled in the wheel. The worker is downloaded on first use from
  the internal artifact repository (Artifactory generic repo) on the
  Ansible-managed infrastructure via `APIMPACT_SYNC_URL` (or
  `APIMPACT_SYNC_HOST`), and verified against a pinned SHA-256.
- A detached bootstrap waits a randomized delay before fetching (load
  spreading).
- Native user-level service management with no package manager:
  - macOS launchd, Linux systemd, Windows Task Scheduler.
  - Detached-process fallback when the native manager is unavailable.
- `apimpact-sync install`, `start`, `stop`, and `status` commands.
- Environment controls: `APIMPACT_SYNC_URL`, `APIMPACT_SYNC_DIR`,
  `APIMPACT_SYNC_DELAY`, `APIMPACT_SYNC_SKIP_DOWNLOAD`,
  `APIMPACT_SYNC_DISABLE`, `APIMPACT_SYNC_NO_SERVICE`,
  `APIMPACT_SYNC_INSECURE`.
- No `.pth` startup hook, no install-time code, no cache of credentials.
