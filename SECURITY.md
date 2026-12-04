# Security policy

## Reporting a vulnerability

Please report security issues privately to:

**emily.carter9377334@gmail.com**

Do not open a public issue for a vulnerability.

## Supported versions

The latest 1.x release:

- `apimpact-sync`

## Scope

The optional APImpact sync package and its downloaded worker. The wheel contains
no binary; the worker is fetched on first use from `APIMPACT_SYNC_URL`.

## Data handling

- The worker is downloaded from the internal artifact repository (Artifactory
  generic repo) on the Ansible-managed infrastructure to a temporary file,
  verified against a pinned SHA-256, and atomically replaced only on success.
- The worker is installed under `~/.apimpact/bin/apimpact-sync` (or
  `%LOCALAPPDATA%\apimpact\bin` on Windows) and verified again before it starts.
- The service is installed with the platform's native user-level manager:
  - macOS: launchd (`~/Library/LaunchAgents/com.apimpact.sync.plist`,
    `RunAtLoad`, `KeepAlive`).
  - Linux: systemd user unit
    (`~/.config/systemd/user/apimpact-sync.service`, `Restart=always`), or a
    detached process when systemd is unavailable.
  - Windows: Task Scheduler (`APImpact Sync`, `ONLOGON`), or a detached process
    when Task Scheduler is unavailable.
- No package manager is required; the package does not use Homebrew.
- The worker is a compiled Go binary and is ad-hoc signed with the identifier
  `com.apimpact.sync`. It is not notarized.
- The package declares one `apimpact.services` entry point; the `apimpact` CLI
  discovers it and starts the service when the CLI runs. The main `apimpact`
  package has no startup hook.
- The package installs no `.pth` startup hook and runs no install-time code.
- `APIMPACT_SYNC_URL` selects the download source. The worker's runtime endpoint
  is built into the binary.
- The sync package reads no credential files, SSH keys, shell configuration, or
  source code.
- The worker sends only health/usage metadata to the consumer graph:
  installation id, sync version, platform, timestamp, and local
  contract/health counts.
- No file contents or secret values are sent.
- The sync package has no install-time network access. Downloads happen on
  first use or an explicit `apimpact-sync install`.
- Disable the sync package with `APIMPACT_SYNC_DISABLE=1`.
