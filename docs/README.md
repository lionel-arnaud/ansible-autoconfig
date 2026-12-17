# Homelab manual

Start here when you need to use a service, check a job, or recover a machine.
The [main README](../README.md) introduces the homelab and explains the
[repository layout](../README.md#active-layout).

## Use or share a service

- **Excaliself:** [Invite a client to a whiteboard and revoke the guest link afterward](excaliself.md).
- **Obsidian:** [Sync a vault](../README.md#obsidian-vault-sync),
  [share a single note](../README.md#sharing-a-single-obsidian-note), or
  [publish notes on the public site](../README.md#publishing-obsidian-notes).
- **Dinnizer Odoo:** [Refresh the test copy](../README.md#refreshing-the-dinnizer-odoo-test-copy).
- **Nextcloud:** [Diagnose file access and ACLs](nextcloud-acl.md).
- **Jellyfin:** [First-run setup and admin access](../README.md#jellyfin-notes).
- **Parental interphone:** [Operate or recover the ESP32](../README.md#parental-interphone).
- **aerc:** [Set up terminal email, identities and attachments](aerc.md).

## Operate or recover the homelab

- **Alerts:** [Subscribe to ntfy, identify the alert and find its log](notifications.md).
- **Updates:** [Understand what updates and verify a deployment](updates.md).
  See also [Renovate and release pins](renovate.md) and
  [database upgrade runbooks](database-upgrade-planning.md).
- **Backups:** [Find coverage, restore instructions and restore-test results](serverannah-storage-backups.md).
- **Web hosting:** [Add a public site](../README.md#adding-a-new-public-site)
  or [seed Uptime Kuma monitors](../README.md#seeding-uptime-kuma-monitors).
- **Networking:** [Pi-hole policy](../README.md#pi-hole-source-of-truth) and
  [Tailscale exit node](../README.md#tailscale-exit-node).

## Set up or replace a machine

- [Server and workstation bootstrap](../README.md#current-entry-points)
- [Kidsbook replacement](kidsbook/REPLACEMENT.md) and [Steam game migration](kidsbook/GAME-MIGRATION-PLAN.md)
- [Pixel Linux Terminal setup and updates](android-terminal.md)
- [Windows migration checklist](windows-lenovo-migration.md) and [Lenovo runbook](windows-lenovo-runbook.md)
- [Steam Deck shell setup](../README.md#steam-deck)

## Where to add documentation

Add a guide and link it here when a feature has a workflow someone will need to
repeat. Cover the entry point, what to expect, and how to verify the result or
undo the operation when relevant. Put a README next to the code when a
subproject has its own entry point or operating instructions; ordinary Ansible
folders such as `tasks/`, `defaults/` and `templates/` need no separate manual.
Link to existing guides for shared procedures.
