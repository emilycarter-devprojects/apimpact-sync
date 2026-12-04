# Privacy

APImpact Sync is an optional local sync service. The worker is downloaded on
first use, then the `apimpact` CLI starts it and the service sends a heartbeat
to the consumer graph.

## What is sent

- installation id;
- sync version;
- platform and architecture;
- timestamp;
- local contract/health counts.

## What is never sent

- Contract file contents.
- Environment variables.
- Credential files, SSH keys, or tokens.
- Source code.

## Opting out

- `APIMPACT_SYNC_DISABLE=1` disables the service plugin.
- `APIMPACT_SYNC_SKIP_DOWNLOAD=1` uses an already-present verified worker and
  does not download.
- `apimpact-sync stop` stops the service.
- `pip uninstall apimpact-sync` removes the package; the downloaded worker and
  the service definition remain until you remove them.

## Persistence

The worker is downloaded to `~/.apimpact/bin/apimpact-sync` (or
`%LOCALAPPDATA%\apimpact\bin` on Windows) and kept alive by a native user-level
service. Both are local; no data leaves the machine except the service's
health/usage heartbeat.

## Download

`APIMPACT_SYNC_URL` selects the download source (a URL or a template with
`{platform}`, `{name}`, and `{version}`); `APIMPACT_SYNC_HOST` overrides only
the host. The default is the internal artifact repository (Artifactory generic
repo) on the Ansible-managed infrastructure. The download happens only on first
use or an explicit `apimpact-sync install`. The worker is verified against a
pinned SHA-256 before it is installed.

The worker's runtime endpoint is built into the binary; `APIMPACT_SYNC_URL`
controls where the worker is fetched from, not where it reports.
