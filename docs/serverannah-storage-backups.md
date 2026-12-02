# Serverannah storage and backup inventory

Observed 2026-12-02. Capacity and usage change over time; verify mounts and job
results before making recovery or deletion decisions.

| Mount | Observed role | Observed usage | Protection and limitations |
| --- | --- | --- | --- |
| `/` | Server OS and services | 85 GiB | Selected service paths, configuration, secrets and database dumps are included in the daily server Borg archive. This is not a full system image. |
| `/mnt/SSD_1TO` | Media, personal files, Nextcloud and other data | 671 GiB | Not included in the daily server Borg archive. The older Verbatim copy is incomplete and is not known to be updated automatically. |
| `/mnt/SSD_512` | Timeshift snapshots | 77 GiB | Local snapshots, not an independent off-site backup. Snapshot coverage and restoration have not been verified by this inventory. |
| `/mnt/verbatim` | Older SSD_1TO copy and Frigate data | 496 GiB | `SSD_1TO` is a historical copy, not a verified current backup. Frigate data is separate. Unique files and recovery coverage require comparison. |
| `/mnt/back-up` | Replacement 1 TB backup disk | 5.6 GiB | Daily encrypted server Borg repository at `borg/serverannah`; its separate cloud mirror covers that repository only, not the whole SSD_1TO. |

The experimental `autoconfig-data-backup.timer` is disabled pending a review of
the whole homelab's live data and backup strategy. Its first run, which also
included older backup disks, was stopped and did not produce a verified backup.
The partial repository at `/mnt/back-up/borg/data` has not been removed. A
manual SSD_1TO-only run was started on 2026-12-02 as an interim safeguard; its
completion and a restore test must be checked before relying on it.

The experimental configuration now names only SSD_1TO, but is not active and
its quota, retention, recovery procedure and handling of live files require
review before use. Before the manual run Borg reported no completed archives
in this data repository. Keep Verbatim intact while identifying
its role; the user does not want historic deleted files retained simply because
they remain in a backup. A local copy alone does not provide off-site disaster
protection.

## Other machines and services

| Source | Configured protection | Observed state on 2026-12-02 and limits |
| --- | --- | --- |
| Kidsbook | Selected standard personal folders for three users are pushed to the server inbox; the server Borg job archives that inbox and mirrors it off-site. | Latest push succeeded. Other locations and applications are not automatically covered. |
| `raspi` | Trading-agent state, views and clinical-trial snapshots, plus audit log, are pushed to the server inbox. | State, views and audit log were confirmed in the server Borg archive. `trials.db` was missing and has been added to the push configuration; verify deployment and a subsequent archive. This is not a full Pi or home-directory backup. |
| Steam Deck | Ludusavi saves are copied directly to Google Drive. | The latest attempts failed while the Deck was unreachable; the owner reports it has not been in use. The next successful sync still needs verification when the Deck is used. |
| `savannarchome` | Ansible-managed laptop; owner says no important data exists only on it. | Rebuild from Ansible rather than an independent full-machine backup. |
| `raspberrypi` | Coverage not established. | Hostname did not resolve during inspection; its relationship to `raspi` is unconfirmed. |
| Windows host | Managed by its owner at Isabelle's house. | Outside this backup scope. |
| Frigate | Configuration and media directory on Verbatim. | About 4.6 MiB observed; recording is disabled in host configuration. Its recoverability is not established by the server Borg source list. |

Syncthing replicates the two Obsidian vaults to the server, where the normal
server Borg job protects them. Replication alone is not versioned backup.
The server repository mirrors to the cloud, but a mirror can propagate
corruption or deletions and is not an immutable independent recovery point.
Database dumps need restore testing; a successful archive alone does not prove
application-consistent recovery.

The owner accepts an on-site-only large-data backup for now: a full off-site
copy is not currently practical. A fire, flood or theft can still destroy both
the original and the on-site copy. Backup media and Timeshift snapshots are not
themselves automatically treated as primary data sources.

The old 500 GB WD backup disk was erased after replacement. Server Borg logs
show its managed server repository used about 8.4 GB before replacement; the
other data previously on that disk has not been identified. The new server
repository and cloud mirror do not restore that old disk's unknown contents or
its former Borg archive history.

The server repository's configured source list is `backup_paths` in
`host_vars/serverannah`; database dumps and exclusions are configured by the
server role. Check the systemd timer and the last job result, and perform a
restore test before relying on any backup. The 200 GB Google Drive plan cannot
hold an uncompressed full copy of the 671 GiB SSD_1TO.
