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

After bootstrap, fill in these fields in the `pi-roam-box` 1Password item:

| Field | Value |
|---|---|
| `host` | VM public IPv4 address for SSH and the public DNS `A` record |
| `ipv6` | VM public IPv6 address for the public DNS `AAAA` record |
| `user` | Dedicated Linux user for Pi Roam, for example `piroam` |
| `zone` | Cloudflare DNS zone, for example `example.com` |
| `cloudflare-api-token` | Token with DNS edit permission for that zone |
| `letsencrypt-email` | Optional ACME account contact email |
| `wireguard-private-key` | `[Interface] PrivateKey` from the export |
| `wireguard-remote-public-key` | `[Peer] PublicKey` from the export |
| `wireguard-remote-endpoint` | `[Peer] Endpoint` from the export, including the port |
| `wireguard-preshared-key` | `[Peer] PresharedKey` from the export |

Generate wireguard credentials manually or if you are lucky the remote site can generate a config for you.

`pi-roam.<zone>` points to the private WireGuard address for the app.
`pi-roam-host.<zone>` points to the VM's public IPv4 and IPv6 addresses. All
three Cloudflare records are DNS-only.
The playbook reads the host item and the public key from the `priv` SSH Key
item. Keep the matching key available through your local SSH agent. Before
replacing the management keys, the playbook verifies that `priv` can already
log in as `ansible`. If you have multiple 1Password accounts, prefix the
command with `OP_ACCOUNT='YOUR_ACCOUNT_ID'`.

```sh
uv run ansible-playbook playbook-pi-roam-box.yaml
```

It stores the VM's WireGuard config at `/etc/wireguard/wg0.conf` with root-only access so the tunnel can start after reboot.

Pi Roam runs on `127.0.0.1:8799`. The playbook creates a DNS-only Cloudflare
record pointing to `10.77.0.2`, gets a Let's Encrypt certificate via DNS, and
proxies HTTPS only over WireGuard. Certbot renews it and reloads nginx after
successful renewal. Without `letsencrypt-email`, Certbot registers without a
contact email.

For the first sign-in, open an SSH forward from the home LAN:

```sh
ssh -L 8799:127.0.0.1:8799 <user>@<ip>
pi-roam # prints login links
```

Sign in at `http://localhost:8799` and add the full hostname, such as
`pi-roam.example.com`, in Pi Roam's **Public address** settings. Then visit
`https://pi-roam.example.com` from the LAN.
Remember to add a DNS rebinding exception for that hostname.

See the [Pi Roam role](roles/pi_roam/README.md) for switching installers.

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
