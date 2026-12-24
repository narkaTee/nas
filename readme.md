# Host Setup

Started as a repo for my nas. Morphed into a repo for multiple hosts 🤷

# Pre Requisites

```bash
uv run ansible-galaxy install -r requirements.yaml
```

# Hosts

## Nas

**Provision locally!**

Fileshare backups and various services in nspawn containers.

see [nas](docs/nas.md)

### Commands

```sh
./setup nas                          # Provision the NAS
./container-setup.sh                 # Provision NAS containers
./container-setup.sh --limit grafana --check --diff  # Preview Grafana changes
```

## ha-host

```sh
./setup ha-host                      # Provision the HA host
```

**Provision locally in tmux!** Bride setup could interfere with the ssh connection.

Debian machine running a VM for home assiatant.

Why the heck not bare-metal? Because I want to be able to properly monitor the hardware with node exporter
and do other linux stuff!

see [ha-host](docs/ha-host.md)

## pi-roam-box

After bootstrap, store the printed IP in the `host` field of the `pi-roam-box` 1Password item.
If you have multiple accounts, prefix the command with `OP_ACCOUNT='YOUR_ACCOUNT_ID'`.

```sh
uv run ansible-playbook playbook-pi-roam-box.yaml
```

The playbook reads the IP from 1Password once per run.

# Hetzner bootstrap

Requires Bash, `hcloud`, `jq`, `timeout`, and OpenSSH with a key loaded in the agent. Use `fzf` for `--select`. The script uses the current `hcloud` context or `HCLOUD_TOKEN`. If you use 1Password, make the token available or the hcloud plugin it setup.

```sh
./utils/bootstrap-hcloud pi-roam-box            # fsn1, cpx12
./utils/bootstrap-hcloud --select pi-roam-test  # or -s
```

`--select` uses `fzf` to pick a location, then a server type in that location sorted by monthly price. Select a key by number to create a billable Debian 13 VM. An existing name is refused. First boot sets up key-only SSH for `ansible` and enables SSHGuard.

The script waits for SSH and cloud-init before printing the connection command. Its host key check uses a temporary file, so your first manual SSH connection still asks you to verify the fingerprint.

```sh
ssh ansible@203.0.113.10  # replace with the printed IP
```

If first boot fails, inspect `/var/log/cloud-init-output.log` on the VM. The script does not install Pi Roam or delete a VM on failure.
