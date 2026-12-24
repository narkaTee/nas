# Authorized keys

Pass a nonempty list of complete `authorized_keys` lines and an absolute file
path. The role verifies the keys and replaces the file, rather than appending
to it. The caller manages the parent directory and selects the effective user
with Ansible's `become` settings.

```yaml
authorized_keys_path: /home/ansible/.ssh/authorized_keys
authorized_keys_entries:
  - "{{ workstation_public_key }}"
```

The default mode is `0600`. Use `authorized_keys_mode: "0644"` for a
root-owned file that sshd must read as the authenticating user. The role owns
the file as the effective user and uses that user's primary group.
