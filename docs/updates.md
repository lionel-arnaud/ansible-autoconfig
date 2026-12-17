# Updates and upgrades

An update goes through three steps: a version becomes available, it reaches
the host through a package repository or the homelab's `main` branch, and the
host applies it. A merged PR or an “update ready” alert alone does not mean the
new version is running.

## What updates automatically?

| What | How it gets applied |
|---|---|
| Ansible settings and managed dotfiles | `autoconfig-pull.timer` runs daily with up to 30 minutes of random delay and catches up after a missed run. It syncs `/opt/ansible-pull` to `main` and applies the host's playbook. Make edits in a development checkout; the managed mirror discards local changes. |
| Ubuntu and Mint system packages | The main playbook refreshes APT and applies `dist-upgrade` against the currently configured distribution repositories. This updates packages within the configured release. |
| Savannarchome (Omarchy) | Use Omarchy's own system updater for full OS updates. The Ansible pull applies the managed configuration and installs its baseline packages; it skips the standalone Arch package-metadata refresh on Omarchy. |
| Server container images and repo dependencies | Renovate proposes new pins and can merge eligible changes. PostgreSQL and MariaDB image changes and Redis major updates require manual review. For moving tags, refresh and container recreation depend on each service's Ansible tasks. |
| ScreenGuard and TUIOS | Dedicated jobs propose independently verified release pins. GitHub Actions can merge their PRs after `release-pins` passes on the exact commit. The next successful pull on each relevant host applies the merged change. |
| Pixel Linux Terminal | [Update on demand](android-terminal.md#update) or include the awake VM in a fleet pull; it has no nightly timer. |

See the [Renovate policy](renovate.md) for eligibility and verification details.
For a database major release, follow the [service's migration plan](database-upgrade-planning.md)
before merging, including a restore check. Review Nextcloud's supported upgrade
path before a major change; its Renovate updates are eligible for automerge.
Reverting a pin cannot undo changes already made to the database or app data.

## Apply a merged change now

- On a managed Linux host, run `ap` where available, or
  `sudo systemctl start autoconfig-pull.service` on the target.
- On Savannarchome, run `fp` to [update the fleet in parallel](../README.md#run-the-home-fleet-from-the-laptop).
  Read the per-host results. An unreachable machine has no confirmed deployment.

These commands apply the whole host playbook, including package changes where
configured. If an update could restart a client-facing service, run it in a
maintenance window.

## Check what deployed

On a host using the standard pull service:

```sh
systemctl list-timers autoconfig-pull.timer
systemctl show autoconfig-pull.service -p Result -p ExecMainExitTimestamp
sudo journalctl -u autoconfig-pull.service -n 100 --no-pager
sudo git -C /opt/ansible-pull log -1 --oneline
```

Check that the result and timestamp are for the run you expected and that its
journal ends with a successful Ansible recap (`failed=0`, `unreachable=0`).
A successful one-shot service can be `inactive` after it finishes. The checkout
shows what was fetched; it can advance before Ansible fails. For an app
upgrade, also check the running version or image and try the affected workflow
in the app. For example, on Serverannah this shows Excaliself's configured
image reference and the image ID the container is actually using:

```sh
sudo docker inspect --format '{{.Config.Image}} {{.Image}}' excaliself
```

If the pull failed, use the [alert and log guide](notifications.md#find-the-error-or-a-missing-alert)
to find the failing task before retrying.
