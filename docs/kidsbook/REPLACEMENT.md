# Kidsbook Replacement Runbook

This is the repeatable path for replacing the children's computer without
recreating the parental controls, applications, or remote-management access by
hand.

## Before Replacing

The HP is the active `kidsbook` at `192.168.1.31`; its Wi-Fi MAC is
`e8:9e:b4:05:f2:a1`. The MacBook was retired after the December 2026 cutover.
Pi-hole's restricted profile covers the IP and the MAC; the container could
not identify the client by MAC alone. Verify that DHCP still assigns the
reserved IP, especially after a renewal. Avoid running two machines under the
same hostname while both are online.

1. Ensure the backup job has completed successfully and restore a sample file.
2. Record the new machine's Wi-Fi MAC address and update its DHCP reservation to
   `192.168.1.31` to keep the current address. If it changes, update
   `host_vars/kidsbook`, the vaulted laptop SSH alias and the Pi-hole MAC entry.
3. Keep the hostname `kidsbook`. The Ansible inventory and the self-managing
   pull use that name.
4. Copy any data outside the managed setup: home directories, browser profiles,
   Steam libraries and saves, school files, and desktop preferences.
5. In ScreenGuard, check the existing profiles and limits for Oscar and Romy.

## Install The Replacement

1. Install Linux Mint or Ubuntu with full-disk encryption where the hardware
   supports it. GNOME is supported; the role avoids XFCE-specific configuration.
2. Create the `daddy` administrator account and retain its sudo password in the
   family password manager. The children accounts are created by Ansible.
3. Set the hostname to `kidsbook`, join the home Wi-Fi, enable OpenSSH, and add
   the homelab public key to `/home/daddy/.ssh/authorized_keys`.
4. Confirm the host key fingerprint from the local console before replacing the
   `kidsbook_ssh_host_key` in `host_vars/kidsbook`. The fleet controllers use
   this key when Ansible regenerates their SSH configuration.
5. Run the repository bootstrap as root. It creates `/opt/ansible-pull` and
   installs the daily `autoconfig-pull` timer.

```bash
sudo ./scripts/bootstrap-server.sh
```

## Validate

1. Run an Ansible dry run on the replacement before applying it.

```bash
sudo ansible-playbook -i hosts --limit kidsbook local.yml --check
```

2. Apply the configuration after reviewing the check output.

```bash
sudo ansible-playbook -i hosts --limit kidsbook local.yml
```

3. Run the managed migration verification.

```bash
sudo ansible-playbook -i hosts --limit kidsbook local.yml --tags kids_verify
```

4. Confirm `screenguard-agent.service`, `autoconfig-pull.timer`, and
   `kidsbook-backup.timer` are all active and enabled.
5. Confirm the ntfy test reaches the existing serverannah channel.

```bash
sudo /usr/local/sbin/autoconfig-notify "Kidsbook test" default "Notification path is working"
```

6. A replacement generates a new restricted backup key. Read its public key
   with `sudo cat /etc/kidsbook-backup/backup_key.pub` on the replacement.
   In Serverannah's `backup_inbox_clients`, replace the retired machine's
   authorization with the new key and a new inbox name. The destination on
   Kidsbook remains `.`: Serverannah selects the inbox based on the key.
   The backup uses `rsync --delete`, so use a separate inbox to retain the
   previous machine's files. Verify a successful backup and sample restore.
7. In ScreenGuard, confirm the new agent is online and both existing child
   profiles are assigned to it. Give the active agent the display name
   `kidsbook` and label any retained offline predecessor as retired. Sign in as
   each child, check permitted hours and budget, and test a learning app and a
   game.
8. Restore the backed-up user data, then verify SSH with `ssh kidsbook`.

## Deliberate Decisions

- Backups must use a dedicated restricted key and the server's write-only backup
  inbox. Do not reuse an interactive SSH key.
- XRDP and iperf3 are currently LAN-reachable. Decide whether both belong on the
  replacement before enabling them.
- The managed role deliberately does not set account passwords. Set them during
  the OS installation or through a separately approved vaulted workflow.
