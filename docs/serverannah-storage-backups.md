# Homelab backup inventory and recovery

Observed 2026-12-03. Check current status before relying on these observations.
An archive listing or a successful job is not proof of a successful restore.

## Physical storage roles

| Filesystem | Purpose and observed state on 2026-12-03 |
| --- | --- |
| NVMe system disk, 256 GB nominal | OS, Docker and live services including AuMenuIlYA. On 2026-12-03 the root logical volume was expanded to 235 GiB; the resulting filesystem had about 135 GiB available. |
| `SSD_1TO`, 1 TB nominal | Live family files, media and Nextcloud external storage. The owner confirms `/BackUp` contains essential, unique family and professional backups that must be retained and backed up; one site subdirectory also serves as an Ansible seed. |
| `server-backup`, 1 TB nominal at `/mnt/back-up` | Encrypted server Borg and separate SSD data repository. About 361 GiB free on 2026-12-03; onsite only except the small server repository's Drive mirror. Verify the latest data job before relying on it. |
| `SSD_512`, 512 GB nominal | Timeshift RSYNC system snapshots. Daily and weekly snapshots are configured; ten snapshots existed, most recently 2026-12-02. `/home/lion` and `/root` are excluded; snapshots are not an application-consistent Borg replacement. A complete rollback has not been tested. |
| Verbatim, 1 TB nominal | SSD mirror target plus the retained Frigate fallback at `/mnt/verbatim/frigate`. The daily mirror runs after a successful data backup and propagates deletions. A historical dry run found 13,553 regular files absent from the SSD; the owner confirmed these were intentionally deleted. Check the latest job before assuming the mirror is current. |

## Coverage

| Data or host | Current protection | Limits |
| --- | --- | --- |
| Server OS, configuration and secrets | Git/Ansible rebuilds the OS and managed configuration. Selected paths in `backup_paths`, including `/etc/ansible/secrets`, `/etc/fstab` and `/etc/netplan`, are in encrypted server Borg, onsite and mirrored to Drive. | Not a system image or all of `/etc`. The passphrase also needs an independent copy: the copy inside the encrypted archive cannot unlock itself. Vault password and Drive credentials must also be recoverable independently. |
| Server databases | Scheduled daily dumps: Nextcloud and AuMenuIlYA (MariaDB); Umami, Dinnizer, Docuseal and Odoo's `dinnizer` database (Postgres). WAL-mode SQLite files found in the selected paths are snapshotted. | SQLite discovery only finds databases with a `-wal` file, not every SQLite database. SQL dumps and files are not a single coordinated application snapshot. |
| Nextcloud and other applications | `/opt/nextcloud` app and internal data and selected service paths in `host_vars/serverannah` are in server Borg. Nextcloud's `/SSD_1TO` external mount is in the separate experimental data archive. | Database dump and files may represent different times. Live database directories are excluded in favor of dumps. Service paths not named in `backup_paths` are not automatically protected; verify each new service. |
| Excaliself PostgreSQL on Serverannah | Intentionally excluded from Borg. | This is an accepted exclusion, not an outstanding backup task. |
| SSD_1TO | Encrypted onsite `/mnt/back-up/borg/data`, archive `data-2026-12-03T00-29-42` (~719 GB source). `borg check --archives-only` passed; one file was extracted and SHA-256 matched. Daily backup is configured. | Verify recent successful runs; there is no off-site copy. Files changing during a run are not application-consistent. The archive is not a full data verification. |
| Raspberry Pi `raspi` trading agent | Pi snapshots `state.db`, `views.db`, `trials.db`, `universe.json`, audit logs and generated dashboard into the server inbox; server Borg archives it onsite and mirrors it offsite. | `trials.db` was present in the successful 2026-12-02 23:34 push and `serverannah-2026-12-03T00-00-15` archive. The databases are individually consistent, not a simultaneous cross-database snapshot. Pi source and venv are rebuildable; other Pi home data is not covered. |
| Kidsbook | Selected personal folders for three users push to the inbox and then server Borg and Drive. | Latest attempt 2026-12-03 08:30 CET failed: network unreachable. Earlier pushes succeeded. Only selected folders are covered; rerun when connected and verify the next server archive. |
| Steam Deck | Ludusavi creates saves on the Deck; a one-way rclone copy sends its backup tree to Drive, independently of Borg. | Latest attempts failed because the Deck was unreachable; it is unused. Verify a fresh Ludusavi backup, sync and restore when used again. Do not treat the Drive copy as encrypted Borg. |
| `savannarchome` laptop | Rebuild from Ansible; owner says no important data exists only there. | No full-machine backup. |
| Isabelle's Windows machine | Owner manages backups. | Outside scope. |
| `raspberrypi` inventory entry | No verified protection. | Did not resolve during earlier inspection; relationship to `raspi` and whether it is active remain unknown. Do not assume it is covered. |
| Frigate | Configuration is generated by Ansible, passwords are in server Borg, and live state is on `/mnt/SSD_1TO/frigate`. The container was healthy on 2026-12-05. | Recordings and snapshots are configured disabled. The original directory `/mnt/verbatim/frigate` is retained outside Borg as a migration fallback. |
| ESP32 interphone | Public firmware source is mirrored under `/opt/parental-broadcast` and in server Borg. | Private audio and device secrets are not in that mirror; retain them separately if needed for a reflash. |
| Obsidian vaults | Server's live Syncthing copies are in server Borg; `.stversions` is excluded. | Sync alone is not a backup. Confirm sync health and source completeness. |
| Android terminal | Optional inventory integration exists. | No backup coverage established; identify any unique data before relying on rebuild. |

`/mnt/verbatim` is a mirror destination, not a large-data source; do not
import it wholesale. Timeshift on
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

The configured daily large-data runner selects the whole `/mnt/SSD_1TO`
filesystem, including the essential `/BackUp`
directory (~186 GiB). The owner confirms that family and professional backups
there must be retained; do not exclude or delete them based on their age or
names. `/mnt/verbatim` must remain excluded from the Borg source.

On 2026-12-03 the 916 GiB backup filesystem had 361 GiB available; the data
repository has a Borg storage quota of 830 GB shared with no other repo, while
the filesystem also holds server Borg and needs free working space. The quota
does not guarantee space for retention, temporary chunks, checkpoints,
compaction or other repositories. The runner refuses to start below 100 GiB free;
this is not a reservation and a large run can consume that headroom. Monitor
actual growth and provision a larger disk if necessary. The runner locks concurrent invocations, checks both mount
UUIDs, and skips prune and compact if `borg create` warns or fails; interrupted
checkpoint archives are not successful completed backups. Its disaster-recovery
retention keeps two daily and one weekly archive, not long-term history.
After a successful Borg run, the configured mirror uses rsync with deletion to
make `/mnt/verbatim/SSD_1TO` reflect the SSD. A mirror propagates accidental
deletions; only retained Borg archives protect against them. Both mount UUIDs
are checked. Monitor job success, space, and regularly test restores.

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
or trading-agent recovery. The private test extracts on serverannah were
removed on 2026-12-05.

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
the current database files and WAL/SHM sidecars separately, and restore the
snapshots with correct owner and mode into the configured trading root. Keep
paper `state.db` and live `state-live.db` under their respective names and
restore the audit logs. If recovering live, deploy with `trading_agent_live_read_only`
set to `"yes"` and reconcile the account before allowing trading. Do not overwrite
or mix old WAL/SHM files with restored snapshots. `universe.json` is a cache, and
the dashboard is generated.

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

### Nextcloud recovery coverage

The [December 7 post-cutover rehearsal](database-upgrade-planning.md#nextcloud-production-cutover-to-mariadb-1234-2026-12-07)
restored the Nextcloud SQL dump and started the archived application and
internal data in isolation. On 2026-12-11 both scheduled Borg jobs and the
Verbatim mirror completed successfully. One file each under `nextcloud` and
`nextcloud-data` was recovered from `data-2026-12-11T02-00-04`; both matched
the SSD and mirror by SHA-256. This checked files directly, without mounting
the external storage in a recovered Nextcloud instance.

Two encrypted Nextcloud collections were published on 2026-12-11 under
`s3://lionel-offsite-archive/annual/2026/`:

| Prefix | Borg snapshot | Contents | Encrypted size |
| --- | --- | --- | --- |
| `nextcloud-server/` | `serverannah-2026-12-11T00-00-19` | Nextcloud app and internal data, logical SQL dump, and Nextcloud rebuild secrets | 0.63 GiB, 2 parts |
| `nextcloud-ssd/` | `data-2026-12-11T02-00-04` | `nextcloud` and `nextcloud-data` on the SSD | 1.72 GiB, 3 parts |

AWS checksums and inventory matched for both, and the downloaded manifests
decrypted and matched the local records. The Nextcloud collections have not
been thawed or restored as an application from AWS. The two Borg snapshots
were taken separately. Nextcloud mounts the entire SSD, so these two
collections alone do not cover every file reachable through its external
mount. `/BackUp` has its own AWS collection.

### AuMenuIlYA verification (2026-12-03)

The live site uses `/opt/aumenuilya/wordpress` and a MariaDB container. The
daily server job archived its WordPress tree, SQL dump and database secrets in
`serverannah-2026-12-03T00-00-15`; the job succeeded and the next run is
scheduled at 00:00 UTC. In a network-disabled, temporary MariaDB 13 container,
the archived SQL imported successfully and contained 19 WordPress tables, 388
published posts and 1,244 attachments. One uploaded image extracted from that
archive had the same SHA-256 as the current live file. A later rehearsal
restored this SQL and WordPress tree into separate containers on an internal-only
network: the home and login pages, a temporary administrator login and one
restored image each returned HTTP 200. Outbound WordPress HTTP and cron were
disabled, no ports were published, and the temporary containers, network and
files were removed. This does not establish that every attachment is readable,
that SQL and files were captured atomically, or that recovery credentials can be
retrieved independently after a complete server loss.

On 2026-12-05, the live database showed that update checks for WordPress core,
plugins and themes had run at approximately 23:45 UTC the previous evening.
Each recurring event was next due at 11:44 UTC, and none of the 29 scheduled
jobs was overdue at inspection. This is evidence that scheduled update checks
are moving; an actual Jetpack automatic upgrade was not observed.

The historical `/mnt/SSD_1TO/BackUp/Mimi/AuMenuIlYA` is an Ansible seed for a
fresh database, not the live site or its daily backup. Existing `wp_options`
prevents the seed from overwriting the live database and content during normal
pulls. Other dated directories and zip files are historical and must not be
removed solely because of their names. A rebuild that relies on Ansible's
first-seed path must account for the configured seed source or deliberately
restore the current site from Borg instead.

## Outstanding recovery work

These are not yet completed:

- Repeat the successful isolated AuMenuIlYA rehearsal using independently
  recovered offsite credentials and backup on separate recovery hardware.
- Independently restore the first production collection on separate hardware
  using the AWS workflow below.
- Plan beneficiary access with the chosen password manager and trusted contact.
  Never email vault credentials or backup keys in plaintext. Request-based
  emergency access is not the same as an automatic non-response notification.
- Independently verify recovery of Borg/Ansible/Drive credentials and rehearse
  server, Nextcloud and Pi recovery.
- Verify an actual Jetpack automatic upgrade. The live WordPress database
  showed recent update checks and no overdue cron jobs on 2026-12-05.
- Preserve and verify the laptop's `Documents/Mails/WanadooIB` archive; assess
  other unique home data.
- Verify the next scheduled data backup and mirror. The 2026-12-03 manual run
  succeeded; April's Drive copy was removed and numbered duplicates added
  afterward. The next mirror must propagate both changes. The Drive export
  itself was a one-off, not a recurring backup.

## Annual AWS cold archive

Use the existing private `lionel-offsite-archive` bucket in Stockholm
(`eu-north-1`), with public access blocked and SSE-S3 enabled. Use short-lived
browser sign-in (`aws login --profile offsite-test` on the current laptop)
rather than shared access keys. The project limit remains $20/month. The
archive also uses independent client-side encryption; AWS's encryption and key
recovery do not unlock it.

On 2026-12-05 an encrypted non-private sample was restored from Deep Archive
after a reboot, decrypted, and matched its original SHA-256. A multipart
rehearsal in S3 Standard exercised an interrupted producer, replay, a staged
publish retry, wrong-key rejection, and byte-for-byte downloads. A separate
direct Deep Archive PUT returned the
expected SHA-256 in `HeadObject` without having to thaw the object. These tests
used disposable data and keys; their objects and local files were removed.

On 2026-12-07, the first production collection, all of `/mnt/SSD_1TO/BackUp`
from `data-2026-12-05T02-00-03`, was published at
`s3://lionel-offsite-archive/annual/2026/back-up/`. All 227 Deep Archive parts
(176.9 GiB encrypted) passed S3 SHA-256 and length verification. The final
inventory matched the journal, and the downloaded Standard manifest decrypted
and matched the local manifest. Storage for this collection is about
US$0.18/month before tax. A Bulk restore of `part-000102.tar.zst.gpg` was
requested at 15:57 UTC. On 2026-12-09 the object was downloaded, decrypted,
and decompressed; both ciphertext and plaintext SHA-256 matched the downloaded
manifest. This spot check verified one 1 GiB segment of the original tar
stream. A full restore with credentials retrieved independently remains
outstanding.

The following additional SSD collections passed S3 checksum and final
inventory verification by 2026-12-13:

| Prefix under `annual/2026/` | Borg snapshot | SSD paths | Encrypted size |
| --- | --- | --- | --- |
| `personal-ssd/` | `data-2026-12-11T02-00-04` | `Voice Mémos`, `Programming`, `frigate`, `Humour` | 3.51 GiB, 4 parts |
| `documentaries/` | `data-2026-12-11T02-00-04` | `Docus` | 21.20 GiB, 22 parts |
| `music/` | `data-2026-12-11T02-00-04` | `Music` | 31.00 GiB, 34 parts |
| `tv-shows/` | `data-2026-12-11T02-00-04` | `TV Shows` | 48.60 GiB, 49 parts |
| `movies/` | `data-2026-12-11T02-00-04` | `Movies` | 107.28 GiB, 111 parts |
| `games/` | `data-2026-12-12T02-00-02` | `Games` | 22.88 GiB, 99 parts |
| `books/` | `data-2026-12-12T02-00-02` | `Books` | 87.46 GiB, 91 parts |
| `pictures/` | `data-2026-12-12T02-00-02` | `Pictures` | 74.91 GiB, 76 parts |

Including `back-up/` and both Nextcloud collections, the 2026 inventory
contains **11 collections, 718 Deep Archive parts and 576.12 GiB** of
encrypted payload. All 11 Standard manifests were downloaded, decrypted,
and compared with their local journals. The SSD inventory covers the named
data directories; it excludes `.Trash-1000` and `lost+found`. There is no
separate Calibre collection. This is coverage of the listed snapshots:
changes since capture require newer backups. The AWS server collection
covers Nextcloud rebuild state; use Borg for other server services.

### Coverage and staging

Start with all of `BackUp` (226 GiB logical in `data-2026-12-05T02-00-03`),
then cover the other essential SSD paths and service snapshots in separately
recoverable collections. Record the chosen Borg archive and filesystem
paths for each collection. If different snapshots are used, record their
dates rather than treating the result as a
single point-in-time image. Keep the daily disk-backed Borg and Drive
recovery paths. Borg's `export-tar` preserves file contents, ownership, modes,
links and whole-second modification times, but loses ACLs and xattrs and may
expand sparse files. Recover from Borg when those metadata matter.

The laptop had 309 GiB available, while the SSD held about 712 GiB. Stage and
publish one collection at a time on the laptop, leaving at least 50 GiB free.
The separate LAN staging step releases Borg's read lock before the slower AWS
upload or browser reauthentication. Start staging after its source backup
finishes; do not let an export contend with the next 02:00 UTC data job (which
also triggers the disk mirror). Large collections can be divided into
subdirectories if needed; tar hard links are only preserved within a
collection. A direct upload only needs one encrypted part of local space, but
keeps the Borg lock while waiting for AWS and is best reserved for small
exports. Do not use `--bypass-lock` or point AWS at a live Borg repository.

Before the first upload, put a unique high-entropy archive passphrase in
Bitwarden and make sure it can be recovered away from the laptop. Keep an
offline recovery copy and instructions that identify the AWS login/project,
bucket, region and completed collection prefixes. Do not send the passphrase
by email or chat. For the commands below, use a temporary private file with
the passphrase on its first line, outside the repository. Keep enough
independently accessible information to recover both AWS access and the
passphrase after losing the house and laptop.

### Stage and publish a collection

Requires Python 3.11+, GnuPG, zstd, SSH access to the Borg host, and a current
AWS CLI v2. Use a new prefix per collection and annual generation. For example,
from the repository on the laptop, after confirming the currently retained
Borg archive and setting `KEY_FILE` to the private passphrase file:

```bash
archive=data-YYYY-MM-DDTHH-MM-SS  # substitute the exact Borg archive name
workspace="$HOME/.local/share/offsite-stage/2026/back-up"
offsite=(python3 scripts/offsite_archive.py --profile offsite-test \
  --bucket lionel-offsite-archive --prefix annual/2026/back-up --key-file "$KEY_FILE")

"${offsite[@]}" upload --stage-only --reserve-gib 50 --workspace "$workspace" \
  --source "$archive:mnt/SSD_1TO/BackUp" -- \
  ssh -T serverannah \
  "sudo -n env BORG_PASSCOMMAND='cat /etc/ansible/secrets/borg-passphrase' \
  borg export-tar /mnt/back-up/borg/data::$archive - mnt/SSD_1TO/BackUp"

aws login --profile offsite-test
"${offsite[@]}" publish --workspace "$workspace"
```

The script splits a tar stream into 1 GiB pieces, compresses each with zstd
and encrypts it with GnuPG AES-256. It uses conditional single-object PUTs and
checks S3's stored ciphertext SHA-256 and length before releasing the local
part. The encrypted `manifest.json.gpg` in S3 Standard is the completion
marker. Leave the private workspace journal in place until publishing is
verified. After an expired session or interrupted publish, reauthenticate and
rerun `publish` with the same workspace; it does not reopen Borg. To resume
interrupted staging, replay the exact retained source archive and command.
Keep the same Borg version and selection: replay checks the previously staged
plaintext digests and rejects a different stream. If the source was pruned or
changed, start a new workspace and prefix and account separately for any
objects already uploaded.

### Recover from AWS

On separate hardware, retrieve the key from Bitwarden or the offline recovery
copy and sign in to AWS without the original laptop's cached session. Start
with `back-up/` for the full-collection rehearsal. Allow space for about
226 GiB of logical data plus working space, and roughly twice that if keeping
both the tar and the extracted files. Point `offsite` at one completed
collection prefix. By default, `request` submits
Bulk thaws for that collection and reports available or in-progress parts on
subsequent runs. Allow up to 48 hours for Bulk (Standard generally takes up
to 12 hours and costs more). The default temporary copy lasts seven days.

```bash
"${offsite[@]}" request
# Once every part is ready, use a new private destination with sufficient space.
umask 077
"${offsite[@]}" download > collection.tar.partial &&
  mv -n -- collection.tar.partial collection.tar
tar -tf collection.tar
```

The local temporary directory (set via `TMPDIR` if needed) requires about
2 GiB and briefly holds verified plaintext, so use a private location on
trusted storage. The script checks the ciphertext and decrypted SHA-256 of
each part in manifest order. If download fails, a partial tar may remain; do
not extract it. A smaller recovery disk can pipe the output into `tar` with
`set -o pipefail`, extracting only into an empty, isolated directory and
accepting the result only when the entire pipeline succeeds. Requesting or
downloading one collection does not require thawing the rest. Do not delete
an earlier generation before the replacement is verified and independently
restorable.

### Cost envelope

On 2026-12-05, the [Stockholm Deep Archive price
list](https://pricing.us-east-1.amazonaws.com/offers/v1.0/aws/AmazonS3GlacierDeepArchive/current/eu-north-1/index.json)
listed $0.00099/GB-month and $0.055 per 1,000 PUTs. At 712 billed GB and
about 712 parts that is about **$0.70/month** and **$0.04 in PUTs** before
compression, metadata, taxes or overlap. Objects have a 180-day minimum and
40 KB of extra metadata each. At the same rate, the completed 2026 generation
costs about **$0.60/month** for Deep Archive storage before taxes and overlap.
Budget retrieval separately: Bulk is $0.003/GB and Standard $0.02/GB, plus
request fees and temporary Standard storage.
Internet egress is $0.09/GB at the first paid tier, after the account's
shared monthly 100 GB allowance. A 712 GB Bulk restore downloaded to the
laptop with seven days of temporary copies is about **$61** before taxes if
that allowance is unused. A full single-month Internet restore can exceed
the $20 limit; plan an emergency budget or retrieve smaller collections
across billing months. Confirm current rates and project limit behavior
before a large restore.

AWS documentation: [archival storage costs and retrieval](https://docs.aws.amazon.com/AmazonS3/latest/userguide/archival-storage.html).
