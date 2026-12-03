# Homelab backup inventory and recovery

Observed 2026-12-03. Check current status before relying on these observations.
An archive listing or a successful job is not proof of a successful restore.

## Physical storage roles

| Filesystem | Purpose and observed state on 2026-12-03 |
| --- | --- |
| NVMe system disk, 256 GB nominal | OS, Docker and live services including AuMenuIlYA. The root logical volume is 100 GiB, 94% full; the volume group has about 135 GiB unallocated. Docker uses about 52 GiB. Investigate capacity and plan an approved, validated expansion; do not delete data just to make space. |
| `SSD_1TO`, 1 TB nominal | Live family files, media and Nextcloud external storage. `/BackUp` includes historical personal and site material, some of which is still required as an Ansible seed. |
| `server-backup`, 1 TB nominal at `/mnt/back-up` | Encrypted server Borg and the separate, currently non-recurring SSD data repository. About 361 GiB free; onsite only except the small server repository's Drive mirror. |
| `SSD_512`, 512 GB nominal | Timeshift RSYNC system snapshots. Daily and weekly snapshots are configured; ten snapshots existed, most recently 2026-12-02. `/home/lion` and `/root` are excluded; snapshots are not an application-consistent Borg replacement. A complete rollback has not been tested. |
| Verbatim, 1 TB nominal | Old SSD copy plus **live Frigate** at `/mnt/verbatim/frigate`. Not a current mirror. A read-only rsync dry run found 13,553 regular files, about 6.3 GB, at paths absent from the current SSD, mostly under `BackUp`; some could be intentional deletions. This is path/size comparison, not proof of content uniqueness or recoverability. Review before repurposing; do not automatically copy them back or erase the disk. |

## Coverage

| Data or host | Current protection | Limits |
| --- | --- | --- |
| Server OS, configuration and secrets | Git/Ansible rebuilds the OS and managed configuration. Selected paths in `backup_paths`, including `/etc/ansible/secrets`, `/etc/fstab` and `/etc/netplan`, are in encrypted server Borg, onsite and mirrored to Drive. | Not a system image or all of `/etc`. The passphrase also needs an independent copy: the copy inside the encrypted archive cannot unlock itself. Vault password and Drive credentials must also be recoverable independently. |
| Server databases | Daily dumps: Nextcloud and AuMenuIlYA (MariaDB); Umami, Dinnizer, Docuseal and Axelor (Postgres). WAL-mode SQLite files found in the selected paths are snapshotted. | SQLite discovery only finds databases with a `-wal` file, not every SQLite database. SQL dumps and files are not a single coordinated application snapshot. |
| Nextcloud and other applications | `/opt/nextcloud` app and internal data and selected service paths in `host_vars/serverannah` are in server Borg. Nextcloud's `/SSD_1TO` external mount is in the separate experimental data archive. | Database dump and files may represent different times. Live database directories are excluded in favor of dumps. Service paths not named in `backup_paths` are not automatically protected; verify each new service. |
| SSD_1TO | Encrypted onsite `/mnt/back-up/borg/data`, archive `data-2026-12-03T00-29-42` (~719 GB source). `borg check --archives-only` passed; one file was extracted and SHA-256 matched. | One point in time only, no recurring job or off-site copy. Files changing during the run are not application-consistent. The archive is not a full data verification. |
| Raspberry Pi `raspi` trading agent | Pi snapshots `state.db`, `views.db`, `trials.db`, `universe.json`, audit logs and generated dashboard into the server inbox; server Borg archives it onsite and mirrors it offsite. | `trials.db` was present in the successful 2026-12-02 23:34 push and `serverannah-2026-12-03T00-00-15` archive. The databases are individually consistent, not a simultaneous cross-database snapshot. Pi source and venv are rebuildable; other Pi home data is not covered. |
| Kidsbook | Selected personal folders for three users push to the inbox and then server Borg and Drive. | Latest attempt 2026-12-03 08:30 CET failed: network unreachable. Earlier pushes succeeded. Only selected folders are covered; rerun when connected and verify the next server archive. |
| Steam Deck | Ludusavi creates saves on the Deck; a one-way rclone copy sends its backup tree to Drive, independently of Borg. | Latest attempts failed because the Deck was unreachable; it is unused. Verify a fresh Ludusavi backup, sync and restore when used again. Do not treat the Drive copy as encrypted Borg. |
| `savannarchome` laptop | Rebuild from Ansible; owner says no important data exists only there. | No full-machine backup. |
| Isabelle's Windows machine | Owner manages backups. | Outside scope. |
| `raspberrypi` inventory entry | No verified protection. | Did not resolve during earlier inspection; relationship to `raspi` and whether it is active remain unknown. Do not assume it is covered. |
| Frigate | Configuration is generated by Ansible, and passwords are in server Borg. | `/mnt/verbatim/frigate` is outside Borg; recordings are disabled. Verify whether its database, events or snapshots are valuable before selecting them. |
| ESP32 interphone | Public firmware source is mirrored under `/opt/parental-broadcast` and in server Borg. | Private audio and device secrets are not in that mirror; retain them separately if needed for a reflash. |
| Obsidian vaults | Server's live Syncthing copies are in server Borg; `.stversions` is excluded. | Sync alone is not a backup. Confirm sync health and source completeness. |
| Android terminal | Optional inventory integration exists. | No backup coverage established; identify any unique data before relying on rebuild. |

`/mnt/verbatim` is an old divergent SSD copy, not a verified mirror. It is not
a large-data source; do not erase or import it wholesale. Timeshift on
`/mnt/SSD_512` is onsite and its coverage/recovery has not been verified.

## Policy and gaps

The small repository `/mnt/back-up/borg/serverannah` uses Borg repokey
encryption. The daily job retains 7 daily, 4 weekly and 1 monthly archive and
mirrors it to `Google Drive Perso:backups/borg/serverannah`. A mirror is not an
immutable independent history: prune, corruption or an erroneous sync can
propagate. A deleted file is recoverable only while an archive containing it
remains retained; neither this nor a single data archive promises indefinite
preservation. Increase retention or use a separately managed archive if longer
retention is required, after capacity review.

The large-data job should eventually recur, but **must remain disabled** until
its source list and capacity are reviewed. The current experimental runner
selects the whole `/mnt/SSD_1TO` filesystem, not a curated list. Its `BackUp`
directory alone is ~186 GiB, including historical named copies, and contains
at least one `.git` tree. Some apparently old material could still be unique
or needed by live services: classify it before excluding it, never delete it
as part of this exercise. `/mnt/verbatim` must remain excluded.

On 2026-12-03 the 916 GiB backup filesystem had 361 GiB available; the data
repository has a Borg storage quota of 830 GB shared with no other repo, while
the filesystem also holds server Borg and needs free working space. The quota
does not guarantee space for retention, temporary chunks, checkpoints,
compaction or other repositories. Estimate actual compressed growth and changed
data, set a headroom threshold and alert, and provision a larger disk if
necessary. The existing runner locks concurrent invocations, checks both mount
UUIDs, and skips prune and compact if `borg create` warns or fails; interrupted
checkpoint archives are not successful completed backups. Its existing
7-daily/4-weekly/1-monthly prune policy is not yet a capacity-tested or
approved recurring policy. Prefer a weekly, low-activity schedule with
explicitly selected live paths and tested retention, but do not enable it until
implementation, failure alerting, headroom and repeat restore tests are proven.

Server and data services have systemd `OnFailure` notifications; the hourly
disk monitor covers both filesystems. Inspect delivery as well as job status:
notifications cannot detect a disabled timer or a machine that never runs.
Configure an independent dead-man's switch before relying on unattended jobs.
Missing rclone configuration must fail the server job, not silently report an
offsite success. This change takes effect after the next managed pull. `rclone
sync` is not an atomic Borg-repository snapshot; do not restore from Drive
during a sync, and verify a downloaded copy before relying on it.

## Status and restore tests

On 2026-12-03 the Pi backup script already contained `state views trials`, its
push succeeded and the following server archive contained all three databases,
audit log, universe and dashboard. Extracting those databases from the archive
to a private temporary directory and running `PRAGMA integrity_check` returned
`ok` for all three. Audit log extraction produced 1,905,753 bytes.
An extracted Uptime Kuma SQLite snapshot also passed `integrity_check`, and a
179,749,787-byte Nextcloud SQL dump and a nonempty Nextcloud database password
were extracted. These are extraction/integrity tests, not a full application
or trading-agent recovery. The existing private test directory is
`/tmp/borg-restore-test.uazwwjYh` on serverannah; it contains sensitive data.
Remove it securely according to local policy once no longer needed.

Before any recovery, stop the relevant writers and use a separate empty
restore directory; never extract over live data. Recover the passphrase from
the independent password manager, install Borg 1.x, mount the correct disk, and
confirm repository and archive names. The following runs on serverannah as root;
on a recovery machine replace the passphrase file path with a protected local
file. Do not put passphrases in shell history.

```bash
sudo -i
export BORG_PASSCOMMAND='cat /etc/ansible/secrets/borg-passphrase'
borg list /mnt/back-up/borg/serverannah
borg list /mnt/back-up/borg/data
systemctl status autoconfig-borg-backup.timer autoconfig-borg-backup.service
systemctl status autoconfig-data-backup.timer autoconfig-data-backup.service
journalctl -u autoconfig-borg-backup.service -n 100 --no-pager
df -h /mnt/back-up /mnt/SSD_1TO
```

For a file test, choose a regular file from the data archive that has not
changed since backup. Borg paths omit the leading `/`:

```bash
umask 077
mkdir -p /tmp/data-restore-test
cd /tmp/data-restore-test
borg list /mnt/back-up/borg/data::data-2026-12-03T00-29-42
borg extract /mnt/back-up/borg/data::data-2026-12-03T00-29-42 'mnt/SSD_1TO/RELATIVE/PATH'
sha256sum 'mnt/SSD_1TO/RELATIVE/PATH' '/mnt/SSD_1TO/RELATIVE/PATH'
```

Compare hashes only if the live file is unchanged. For actual recovery inspect
the extracted file before copying it to the desired destination. Preserve
permissions and ownership as appropriate; never overwrite a live file blindly.

For server state, use a selected archive and an isolated directory:

```bash
umask 077
mkdir -p /tmp/server-restore-test
cd /tmp/server-restore-test
A=serverannah-2026-12-03T00-00-15
borg extract "/mnt/back-up/borg/serverannah::$A" \
  var/lib/backup-inbox/raspi \
  var/lib/autoconfig-backup/dumps/nextcloud.sql \
  var/lib/autoconfig-backup/dumps/sqlite/opt/uptime-kuma/kuma.db \
  etc/ansible/secrets
for db in var/lib/backup-inbox/raspi/*.db \
  var/lib/autoconfig-backup/dumps/sqlite/opt/uptime-kuma/kuma.db; do
  sqlite3 "$db" 'PRAGMA integrity_check;'
done
```

For an actual trading recovery, stop `trading-agent.service` on the Pi, preserve
the current database files and WAL/SHM sidecars separately, restore the three
snapshots with correct owner and mode into the configured trading root, and
restore audit logs to its configured log directory. Start in paper mode, check
the service logs and operator views/history, and reconcile with the broker
before allowing trading. Do not overwrite or mix old WAL/SHM files with
restored snapshots. `universe.json` is a cache, and the dashboard is generated.

For Nextcloud, restore the matching secrets, `/opt/nextcloud` files and SQL
dump to an isolated instance with compatible versions; import the dump into an
empty MariaDB database, start the application and verify login and files. Its
external data requires the separate data archive. Files and SQL were not taken
atomically: inspect differences and run Nextcloud's documented file scan when
appropriate. Test this end-to-end before a disaster.

For Drive recovery, use a clean, empty directory on a machine with authorized
rclone and sufficient space; `copy` avoids deleting destination contents:

```bash
rclone copy 'Google Drive Perso:backups/borg/serverannah' /path/to/empty/serverannah
export BORG_PASSCOMMAND='cat /path/to/independent/passphrase-file'
borg list /path/to/empty/serverannah
borg check --archives-only /path/to/empty/serverannah
```

After restoring, verify application operation and record the archive, date,
test and result. Keep restored secrets private. A full disaster rehearsal,
including an actual SQL import, Nextcloud, Pi startup, and independently
retrieved passphrase and cloud repository, remains outstanding.

### AuMenuIlYA verification (2026-12-03)

The live site uses `/opt/aumenuilya/wordpress` and a MariaDB container. The
daily server job archived its WordPress tree, SQL dump and database secrets in
`serverannah-2026-12-03T00-00-15`; the job succeeded and the next run is
scheduled at 00:00 UTC. In a network-disabled, temporary MariaDB 13 container,
the archived SQL imported successfully and contained 19 WordPress tables, 388
published posts and 1,244 attachments. One uploaded image extracted from that
archive had the same SHA-256 as the current live file. The temporary container
was removed after the test. This is not a full WordPress boot/login test, nor
does it establish that every attachment is readable or that the SQL and files
were captured at exactly the same instant.

The historical `/mnt/SSD_1TO/BackUp/Mimi/AuMenuIlYA` is an Ansible seed for a
fresh database, not the live site or its daily backup. Existing `wp_options`
prevents the seed from overwriting the live database and content during normal
pulls. Other dated directories and zip files are historical and must not be
removed solely because of their names. A rebuild that relies on Ansible's
first-seed path must account for the configured seed source or deliberately
restore the current site from Borg instead.
