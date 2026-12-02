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

The separately scheduled `autoconfig-data-backup.timer` backs up all three data
mounts to `/mnt/back-up/borg/data`, using Borg's normal chunk deduplication
across them. It is local only: it is **not** included in the server Borg cloud
mirror. The first run may take many hours and is not a verified backup until
the service succeeds and a restore is tested. Live files may change during
backup; Borg reports that as a warning and the service fails rather than
pruning previous archives. Live database consistency still requires database
dumps, as provided separately by the server backup.

The data repository has an 830 GB Borg storage quota to preserve space for the
server repository and avoid filling the backup disk. Compression and
deduplication may or may not make the three filesystems fit. A quota failure
means the backup is incomplete; it requires more backup capacity, not removal
of source files. Retention is seven daily, four weekly and one monthly archive,
subject to available capacity. Keep the existing Verbatim data intact. Both
large-data copies are in the same location and do not provide off-site disaster
protection.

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
