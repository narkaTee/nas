# Node.js

Install an official signed Node.js binary on Debian amd64 or arm64. The runtime
is available at `/opt/nodejs/current/bin/node`, and npm lives beside it.

```yaml
nodejs_major: 26
nodejs_bootstrap_version: v26.15.1
nodejs_release_cooldown_days: 3
nodejs_auto_updates: true
```

The pinned bootstrap release installs immediately and must match the configured
major. The daily timer only considers newer versions of that major. The
cooldown starts when the updater first verifies the signed checksum for a
specific version. A changed checksum for an observed version stops the update.
Set `nodejs_auto_updates: false` to stop and remove the timer and service without
removing Node.js.

The updater smoke tests the new binary as an unprivileged user before switching
`current` atomically. The old runtime stays available through `previous`. It
does not restart applications using Node.js. Running processes need a restart
to pick up the new runtime.
