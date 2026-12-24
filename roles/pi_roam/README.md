# Pi Roam

Set `pi_roam_user` to a dedicated Linux username. The account has a private
home, a locked password, and a Bash login shell. The role does not grant SSH
keys or sudo access to it.

```yaml
pi_roam_user: piroam
pi_roam_version: "1.11.0"
pi_roam_source: npm
```

The role uses Node from `/opt/nodejs/current/bin`. It installs the pinned npm
package without lifecycle scripts under
`~/.local/share/pi-roam-ansible/releases/<version>`. It runs the default Pi in
systemd on `127.0.0.1:8799`. The unprivileged user can run `pi-roam` via
`~/bin/pi-roam` from a Debian login shell.

The role does not manage config in `~/.config/pi/server/default` or sessions
and app data under `~/.local/share/pi`. Those use Pi Roam's default XDG paths.
There is no automatic Pi Roam upgrade. Take a backup of the stopped runtime
user's home before changing versions.

## Use the official installer later

1. Stop `pi-roam.service` and take a backup of the runtime user's home.
2. Run the official Pi Roam installer as that **same user**, with
   `--yes --no-enroll` if you do not want Radius enrollment. It installs its
   own runtime and launcher at `~/.local/bin/pi-roam`.
3. Set `pi_roam_source: official` in the host vars and rerun the playbook. It
   points the service and login wrapper at the official launcher and does not
   run the npm installer or copy any state.
