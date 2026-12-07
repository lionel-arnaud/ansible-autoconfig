# Database upgrade planning for Serverannah

Renovate proposes PostgreSQL and MariaDB Docker image updates but does not
automatically merge them. A merged image-tag change can be deployed on a
subsequent Ansible pull; it is not itself a database migration. The release-pin
check does not verify database compatibility or migration safety.

The procedures below describe preparation and recovery, not checks that CI
enforces. Review compatibility, test a restore and rehearse each migration
before merging or deploying; see [fleet dependency updates](renovate.md). A notification
of a failed pull or job is not proof that all application failures will be
detected.

## Inventory and prerequisites

Historically, on 2026-11-29, the deployed PostgreSQL containers were Umami 15,
DocuSeal 18, Axelor 16 and Dinnizer 11; MariaDB was Nextcloud 11 and
AuMenuIlYA 11.4.
Nextcloud also used Redis 7. These are not a current inventory: subsequent
cutovers include Dinnizer to PostgreSQL 17 and AuMenuIlYA to MariaDB 13, as
recorded below. Inspect the actual server versions and deployed
image digests again before planning: tags such as `mariadb:11` can move.
PostgreSQL 11 was unsupported upstream at the time, motivating the separately
tested Dinnizer migration.

The Borg job produces logical dumps for these databases and includes service
data and secrets. Its last successful run alone does not prove recoverability:
restore the relevant dump and application files into an isolated environment,
check completeness, permissions, roles and extensions, and run application
smoke tests. The PostgreSQL job uses per-database `pg_dump`, not `pg_dumpall`,
so do not assume it captures cluster-wide roles and configuration. Establish
how to restore them without disclosing credentials. Verify available space,
application compatibility, current vendor-supported versions, a maintenance
window, and how to prevent scheduled Ansible runs from racing the cutover.

## PostgreSQL

### Separate service decisions, 2026-12-04

Renovate closed the former grouped PR #63 and now proposes per-service
updates. An image bump is not a substitute for these independent migrations:

| Service | Deployed source | Proposed target | Current decision |
| --- | --- | --- | --- |
| Umami | PostgreSQL 15 | 19 | Migrated on December 5 after a verified managed cutover and rollback rehearsal. |
| DocuSeal | PostgreSQL 18 | 19 | Migrated on December 5 after a Borg restore, signing test and managed rollback rehearsal. |
| Axelor | PostgreSQL 16 | 19 | Migrated on December 5 after an authenticated restore and managed rollback rehearsal. |
| Dinnizer | PostgreSQL 17 | 19 | Migrated the Serverannah override on December 5; see the production cutover below. |

PR #71 updates the deployed Dinnizer image override; PR #70 changes its role
default only and does not by itself affect Serverannah.

**Dinnizer mount blocker:** the inspected `postgres:17-alpine` image uses
`PGDATA=/var/lib/postgresql/data`, which is where the Ansible task mounts the
managed data directory. The inspected `postgres:19-alpine` image instead uses
`PGDATA=/var/lib/postgresql/19/docker` and declares `/var/lib/postgresql` as its
volume. The existing Dinnizer task does not mount its managed directory at that
new path. PR #71 alone must not be merged: the PostgreSQL 19 mount, restored
cluster location and existing-cluster guard must be designed and tested
together. The Axelor and Umami tasks also mount the old path; DocuSeal mounts
the PostgreSQL 18 path. Each PostgreSQL 19 proposal therefore needs its own
mount and persistence review. These observations refer to the image digests
inspected on 2026-12-04; moving tags can change.

For Dinnizer, `dinnizer_db_container_data_dir` makes the container mount
configurable while retaining the existing PostgreSQL 17 path by default.
An isolated PostgreSQL 19 test restored the Borg dump into a disposable volume
mounted at `/var/lib/postgresql/19/docker`; after container recreation the
cluster reopened and the users-table count matched. This was a Docker volume,
not the production bind mount. A subsequent isolated Ansible Docker-module
test used a temporary host bind mount at that same container path: after
restoring the dump and recreating the container, `PG_VERSION` was 19 and the
users-table count matched. It used a small test play, not the complete server
role or a production cutover. Neither test authorizes changing the managed
image, host data path, or mount path.

When Dinnizer's existing-database guard is enabled, Ansible requires the image's
`PGDATA` to be covered by the managed bind mount. It reads `PG_VERSION` at the
corresponding location on the host and requires it to match the image's
`PG_MAJOR` before starting the database container. This covers both the
PostgreSQL 17 mount at `/var/lib/postgresql/data` and the PostgreSQL 19 parent
mount at `/var/lib/postgresql`, where the marker is in `19/docker/PG_VERSION`.

These are observed major versions, not a claim that every patch tag is immutable.
On 2026-12-04 the official [Umami installation requirements](https://docs.umami.is/docs/install)
listed PostgreSQL 12.14 as a minimum, and the [Axelor AOS 9 installation guide](https://axelor.com/installation-guide/)
listed PostgreSQL 16 as a minimum and required `unaccent`. DocuSeal's
[on-premises requirements](https://www.docuseal.com/docs/on-premises-server-requirements)
recommended PostgreSQL without specifying a tested major-version range.
These broad requirements are not evidence that the specific PostgreSQL 19
image and each deployed application combination have been vendor-certified.

The 2026-12-04 00:00 UTC Serverannah Borg archive was tested by streaming each
of its Umami (PostgreSQL 15.19), DocuSeal (18.7) and Axelor (16.16) SQL dumps
into a separate disposable PostgreSQL 19 Alpine container with networking
disabled. Each `psql` restore used `ON_ERROR_STOP=1` and succeeded; the Umami
restore listed 30 public tables. The containers were removed after the tests.
These tests did not compare row counts or exercise the applications, all
cluster-wide roles and settings, backups of application files, or a cutover.
They do not establish that PostgreSQL 19 is supported by each application or
approve a production migration. The deployed Axelor image is Debian-based,
unlike the Alpine image used for this database-only test.

A separate Umami 3.5.0 container was then started against the restored Umami
dump on an internal-only Docker network, with temporary credentials and
telemetry disabled. Its heartbeat returned HTTP 200 on PostgreSQL 19. The test
containers, disposable database and network were removed. Login, tracking,
two-factor authentication, row-count equivalence, production secrets and rollback
were not tested; this is not approval for cutover.

DocuSeal 3.4.0 also served its homepage successfully against the restored
database on an internal-only network after its archived `docuseal.env` supplied
the application encryption key; its database URL was overridden to point at
the isolated database. A test with a temporary secret had instead produced an
Active Record decryption error. The temporary secret copy and test resources
were removed. This confirms neither document attachments, authenticated signing,
email nor rollback. Treat the archived application secret as recovery-critical.

Axelor AOS CE 9.0 was started against its restored dump in a disposable
Debian-based PostgreSQL 19 container on an internal-only network, using the
archived encryption password and a temporary database password. An HTTP request
to the application root returned a success or redirect response. The test used
an empty application data directory and a 1 GiB Java heap; it did not test
login, attachments, business workflows, row-count equivalence or rollback.
The test containers, network and temporary secret copy were removed.

Dinnizer's 2026-12-04 Borg dump (PostgreSQL 17.12) was restored independently
to disposable PostgreSQL 17 and 19 Alpine containers. Per-table row counts
matched for all nine public base tables. The deployed `dinnizer:autoconfig`
image served its homepage against the isolated PostgreSQL 19 restore, and
Rails reported no pending migrations. This did not compare row contents,
exercise authenticated actions or Cloudinary, or test recovery after new writes.
The isolated containers and network were removed.

A second isolated rehearsal restored the archive to PostgreSQL 17, used
`pg_dump` to transfer it to a separate PostgreSQL 19 cluster, and verified
matching users-table counts. The application homepage succeeded first against
the new cluster and then against the retained old cluster after restarting the
test application. No intentional user writes were made. This exercised a
pre-write return, not reconciliation of writes after cutover, a managed Ansible
switch, authenticated actions or production network integrations.

On another isolated PostgreSQL 19 restore, Dinnizer's Rails model created a
test user and verified its password inside a rolled-back transaction; the
test confirmed that user did not remain. This is a model-level write and
password check, not an HTTP login or a complete authenticated workflow.
A separate test submitted the isolated test user's credentials through the
HTTP sign-in form and received a 302 redirect away from the sign-in path.
The test did not verify the resulting session or a protected page, so the
redirect alone is not proof of successful authentication.
A later isolated test created a disposable user, signed in through the HTTP
form, and used the returned session to open the protected account-edit page;
the page returned HTTP 200 and contained the test user's email. This does not
test existing credentials, application workflows, or external integrations.

On 2026-12-05, the Dinnizer role switched an isolated PostgreSQL 17 restore
to a separate PostgreSQL 19.0 bind-mounted cluster and then back to the
retained PostgreSQL 17 cluster. Dinnizer's homepage and sign-in page returned
HTTP 200 on each switch. Ordered row-content hashes and row counts matched
for every public table, and sequence values and `is_called` flags matched.
On PostgreSQL 19, Rails had no pending migrations and successfully created
and verified a disposable user inside a rolled-back transaction. Separately,
the latest pre-cutover Borg SQL dump restored into PostgreSQL 17.

For a Dinnizer cutover, prepare a separate PostgreSQL 19 directory and
change the Serverannah image **and** data-directory overrides together; #71
alone does not do this. Before any live change, verify the target image's data
directory layout and ownership, free space and application support. Rehearse
the exact managed deployment and rollback against isolated copies. In an
approved maintenance window, prevent scheduled pulls and backups from racing,
stop application writes, create and verify a fresh logical dump and preserve the
stopped PostgreSQL 17 cluster. Restore into the new cluster, compare counts and
test the application before accepting writes. Record the original image, data
path and timer states; if validation fails before writes resume, restore both
managed overrides together and restart on the untouched old cluster. After new
writes, rollback needs explicit reconciliation rather than silently discarding
them. Restart any paused timers and verify a new backup after cutover.

For each service separately, select a target supported by the application and
review migration notes for every intervening major release. Rehearse using a
logical dump and restore into a **new** cluster and data directory; use a
compatible newer `pg_dump` and preserve necessary roles, extensions and
configuration. Compare schema and data and test the application against the
isolated restored database. PostgreSQL also supports `pg_upgrade`, but it has
different requirements and must be rehearsed before use.

At cutover, stop application writes, take and verify a fresh final backup,
restore it into the new cluster, validate it, then switch the application and
Ansible configuration together. Keep the old cluster untouched until recovery
is proven. If validation fails, return to the old version and data before
resuming writes; after writes on the new cluster, rolling back requires a plan
for those new writes. Never start a new major image on the old data directory
and assume the tag change performs migration.

See [PostgreSQL's upgrade guide](https://www.postgresql.org/docs/current/upgrading.html).

## MariaDB

### Separate service decisions, 2026-12-04

Renovate PR #62 combines two different upgrades. Nextcloud currently runs
MariaDB 11; its [Nextcloud 35 system requirements](https://docs.nextcloud.com/server/stable/admin_manual/installation/system_requirements.html)
list MariaDB 10.11, 11.4, 11.8 and 12.3, not 13. Do not deploy the proposed
MariaDB 13 image on that basis. First identify the exact running series, a
supported target, and MariaDB's supported upgrade path, then rehearse on a
restored copy with Nextcloud.

AuMenuIlYA runs MariaDB 13.0 and is proposed for 13.1. Review the upstream
upgrade notes and WordPress/plugin compatibility independently. Its MyISAM
tables require a consistent backup with writes stopped; rehearse a restore and
application smoke test before a separate cutover. The successful 13.0
rehearsal below is not evidence that 13.1 has been tested.

On 2026-12-04 the Borg archive from 00:00 UTC supplied SQL dumps for isolated,
network-disabled logical restores: Nextcloud into an empty MariaDB 12.3
container and AuMenuIlYA into an empty MariaDB 13.1 container. Both imports
completed without errors. Containers were removed afterwards. This tested
neither an in-place upgrade nor the restored applications, file data, row-count
equivalence or rollback. The routine AuMenuIlYA dump was not verified to have
been taken with writers stopped and must not be assumed consistent for MyISAM.
The Nextcloud 12.3 test is not a test of the MariaDB 13 proposal.

Treat 11.4 to 11.8 as a version-series upgrade requiring compatibility review,
not as an ordinary patch. Check the application's supported versions and the
[MariaDB upgrade paths](https://mariadb.com/docs/server/server-management/install-and-upgrade-mariadb/upgrading/mariadb-community-server-upgrade-paths).
Rehearse the documented upgrade and `mariadb-upgrade` where required on a
restored copy. Take a verified fresh logical backup and a recoverable copy of
the original data before cutover; stop writes and preserve the old instance.
Do not assume a downgrade can use upgraded data files. Review future
major-version changes for a supported path and application compatibility before
merging.

### Nextcloud 11.8 to 12.3 cutover plan

Use a logical dump and a fresh MariaDB 12.3 data directory. Keep the 11.8
directory and exact image available for rollback. The rehearsed target image
is `mariadb@sha256:627879448e584e4483ca080e2278c504e222324a745185b4e313a4e9a5ae3bba`.

Before any production cutover, pause Nextcloud requests and cron, then take
a final logical dump and a consistent copy or snapshot of the application
and data directories. Restore into 12.3 and compare the schema inventory and
data fingerprints before starting Nextcloud. Keep public writes and cron
paused while checking authenticated access, WebDAV, and the production-only
external storage configuration through controlled access. Roll back before
reopening writes if those checks fail: stop Nextcloud and 12.3, restore the
matching app and data snapshot, reconnect to the retained 11.8 cluster, and
verify service before resuming requests and cron. Reconcile any subsequent
writes before rolling back after reopening production.

Serverannah's cutover configuration pins 12.3.4 and mounts
`/opt/nextcloud/db-12.3`; the original `/opt/nextcloud/db` remains excluded
from Borg alongside the active raw database. Ansible checks for an initialized
data directory and verifies the Nextcloud schema using the application database
account before starting the app.

For the cutover, suspend and verify that the Nextcloud cron, Ansible pull,
and Borg backup jobs are inactive. With the production app stopped, take the
final dump and copy the app and data. Restore the final dump into the
production 12.3 directory and compare it before starting the managed app under
a private container name with cron disabled. Verify that an existing permitted
user can list the external SSD without writing to it. Retain the original
11.8.6 container and image. Give the app its public container name only after
the private checks pass. Verify public health, resume managed jobs, and verify
that Borg can restore the new logical dump.

### Nextcloud MariaDB 12.3 rehearsal, 2026-12-05

Local Borg archive `serverannah-2026-12-05T12-35-50` supplied the logical
dump, application tree and Nextcloud data directory. The dump checksum passed.
Fresh MariaDB 11.8.6 and 12.3.4 restores had the same 162 table names and
matching logical row-data hashes before Nextcloud started.

Nextcloud 35.0.3 used an isolated Redis instance and an internal-only Docker
network. The smoke test signed in through the browser login form over HTTP,
opened the authenticated Files page, and exercised listing, upload, download,
conditional update and deletion from two WebDAV sessions. `cron.php` ran and
advanced Nextcloud's last-run timestamp. After recreating both application and
MariaDB 12.3 containers, the test signed in again and read back a file uploaded
before recreation with its contents intact.

A separate headless Chromium check signed in on MariaDB 12.3.4 and loaded the
authenticated Files page. Its root-only records are in
`/var/lib/autoconfig-migration/nextcloud-chromium-20261205.JfywfR`.

Rollback stopped MariaDB 12.3 and restarted the retained rehearsal MariaDB
11.8.6 container. Its database fingerprint still matched the original restore.
With the corresponding app and data copies put back, sign-in, WebDAV and
cron passed again. Production remained on MariaDB 11.8.6 throughout. The
external SSD storage was neither mounted nor tested. Root-only rehearsal
records are in
`/var/lib/autoconfig-migration/nextcloud-mariadb12-20261205.ManFt9`.

### Nextcloud production cutover to MariaDB 12.3.4, 2026-12-07

The first attempt returned to 11.8.6 before permitting writes on 12.3.4: the
targeted Ansible invocation omitted host facts. The original instance
reported healthy afterwards. The corrected run paused writes at 13:53:23 UTC
and took a new logical dump and app/data snapshot. The dump checksum passed;
all 162 table names, engines and the logical row-data hash matched on 12.3.4.

Ansible deployed Nextcloud 35.0.3 against the restored database under a
private container name. Authenticated WebDAV upload, download, update and
deletion passed; an existing permitted user listed `/SSD_1TO`; and Nextcloud
verified the mount. The public route reopened at 13:55:34 UTC. The public
status endpoint reported 35.0.3, the authenticated SSD listing returned
HTTP 207 through the public route, and cron ran after reopening.

The first post-cutover Borg job succeeded. Archive
`serverannah-2026-12-07T14-01-36` excluded both raw MariaDB directories.
Its MariaDB 12.3.4 logical dump restored in isolation, all 162 tables
passed `mariadb-check`, and Nextcloud 35.0.3 started from the archived
application and data.

The original `/opt/nextcloud/db` cluster and `nextcloud-db-mariadb11-retained`
container remain stopped. The final dump, checksum, app/data snapshot and
validation records are under
`/var/lib/autoconfig-migration/nextcloud-production-20261207.XD6rEw`.
Rolling back after writes were reopened requires reconciling later changes.

### AuMenuIlYA 11.4 to 11.8, 2026-11-29

The production upgrade was performed during an agreed maintenance window.
The database contains both InnoDB and MyISAM tables, so the final logical dump
and physical database copy were taken with WordPress stopped; the physical copy
was taken after MariaDB stopped. Before cutover, a copy of the earlier physical
snapshot booted successfully using the exact old image, and the latest Borg SQL
dump restored in isolation. An isolated 11.4-to-11.8 rehearsal completed
`mariadb-upgrade` and served the WordPress homepage.

The final pre-cutover recovery files are on Serverannah under
`/var/lib/autoconfig-migration/aumenuilya-cutover-20261129`, restricted to root.
They include a SQL dump and checksum, a stopped 11.4 data directory, the
WordPress tree, and the old image ID. They are not a verified off-site backup.
Keep them until a suitable retention decision is made. Restoring the old data
would discard any writes made after cutover; preserve or reconcile those writes
before rollback. Never start MariaDB 11.4 on the upgraded 11.8 directory.

The official image's `MARIADB_AUTO_UPGRADE` option is enabled by Ansible.
Production reported MariaDB 11.8.10, a matching upgrade marker and 19 site
tables; the public homepage returned HTTP 200. The Ansible pull succeeded and
the temporarily stopped pull and Borg timers were restarted. This is a basic
smoke test, not a test of every WordPress plugin or editing flow.

### AuMenuIlYA 11.8 to 13.0, 2026-11-30

An isolated copy of the site database upgraded to MariaDB 13.0.2 with
`MARIADB_AUTO_UPGRADE=1`, and an isolated WordPress copy served the homepage.
A pre-cutover physical copy was boot-tested on the original 11.8 image.
WordPress was then stopped for a fresh logical dump and a stopped database
directory copy, preserving the MyISAM tables consistently. These final recovery
files, including the old image ID and dump checksum, are restricted to root at
`/var/lib/autoconfig-migration/aumenuilya-final13-20261130`. They are local,
not a verified off-site backup. Restoring them loses later writes; never start
11.8 on the upgraded data directory.

The targeted Ansible deployment completed on 13.0.2; the upgrade marker matched,
all 19 tables passed `mariadb-check`, and the public homepage returned HTTP
200. These checks do not cover every plugin or editing flow. MariaDB 13.0 is a
rolling-release series, unlike the 11.8 long-term-support series.

## Redis

On 2026-12-04 the Nextcloud Redis instance reported 7.4.9, RDB snapshot
configuration `save 60 1`, AOF disabled, 28 keys and a persistent bind mount at
`/opt/nextcloud/redis`. These are point-in-time observations, not proof that
the current snapshot is complete or that all keys are disposable. Renovate PR
#64 proposes Redis 8. The Redis major-update rule requires manual merge; verify
the PR reflects the rule after Renovate runs. Redis documents
[7.x to 8 as a supported path](https://redis.io/docs/latest/operate/oss_and_stack/install/upgrade/standalone/)
but recommends backup and a controlled rehearsal.

On 2026-12-04 a read-only copy of the live instance's existing `dump.rdb` was
checked and loaded in a disposable, network-disabled Redis 8.12.0 container.
The restored database reported 27 keys at the time of the check. This does
not establish snapshot freshness, key equivalence, Nextcloud compatibility,
locking behavior or rollback safety, and it did not test a live upgrade.

Before Redis 7 to 8, identify whether Nextcloud's Redis contains persistent or
reconstructible state, inspect its actual configuration and persistence, and
check Nextcloud and Redis compatibility and release notes. Rehearse against a
copy; preserve a recoverable snapshot if state matters. Test Nextcloud locking,
sessions and cache after cutover. Do not assume that deleting Redis state or
reverting its image is safe.

No production migration has been performed or validated by this document.

## Dinnizer rehearsal, 2026-11-29

An isolated, network-disabled PostgreSQL 16 container was initialized with a
fresh temporary password and empty data directory. A logical dump streamed from
the running PostgreSQL 11.22 Dinnizer database restored successfully, with
errors configured to stop the restore. Row counts matched for all nine public
tables. The temporary container was removed. This was a live, non-quiesced
source: writes between the dump and the count comparison could have caused a
false mismatch. No production data or configuration was changed.

This is only a database-level feasibility test. It did not restore from Borg,
test the application against the new server, compare every row or extension,
verify cluster-wide roles, or rehearse a final quiesced cutover and rollback.
The Dinnizer Ansible tasks run Rails migrations and can initialize a schema,
so preventing scheduled runs from racing a migration is particularly important.
PostgreSQL 16 here was a rehearsal target, not a selected production target.

A second isolated rehearsal restored another live logical dump into PostgreSQL
16 on an internal-only Docker network and ran the existing Dinnizer Rails image
against it. The Rails database connection succeeded, `User.count` returned
three, and `rails db:abort_if_pending_migrations` succeeded. The containers and
network were removed. It did not exercise the web UI, authentication, writes,
external services, production secrets, Borg recovery, or a cutover.

### Dinnizer production cutover to PostgreSQL 17, 2026-11-30

The application was stopped for a final PostgreSQL 17 `pg_dump` of the
PostgreSQL 11 database. The stopped old cluster was copied before the dump was
restored into a separate PostgreSQL 17 cluster. Exact row counts matched for
all nine public tables. A separate copy of the stopped PostgreSQL 11 snapshot
booted with its original image and returned the expected user count. The latest
pre-cutover Borg dump was also restored in isolation.

Before cutover, the Rails image on an isolated PostgreSQL 17 restore served its
homepage and successfully created and verified the password of a test user
inside a rolled-back transaction. Production uses `postgres:17-alpine` and
`/opt/dinnizer/postgres-17`; Ansible now refuses to initialize a missing
production cluster or users table. The pull completed successfully, the
homepage and sign-in page returned HTTP 200, Rails reported no pending
migrations, and both the pull and backup timers were restarted. This does not
verify every authenticated flow or external integration.

The original `/opt/dinnizer/postgres` cluster is retained. A root-only snapshot,
logical dump, checksum, original image ID, and source/target row counts are in
`/var/lib/autoconfig-migration/dinnizer-pg11-to-17-20261130`. These local
recovery files are not a verified off-site backup. Rolling back requires stopping
application writes, changing the managed image and data path back together, and
reconciling any writes made since cutover; never point PostgreSQL 11 at the
PostgreSQL 17 data directory.

The post-cutover Borg job succeeded and archive
`serverannah-2026-11-30T08-26-16` was restored into a network-disabled
PostgreSQL 17 container. The restored database contained three users and nine
public tables. This confirms that the archived dump loads, not that every row
or the off-site copy has been verified.

### Dinnizer production cutover to PostgreSQL 19, 2026-12-05

Serverannah runs PostgreSQL 19.0 from a pinned Alpine image. Ansible mounts
`/opt/dinnizer/postgres-19` at `/var/lib/postgresql`; the cluster is in
`19/docker` below that mount. With Dinnizer stopped, a fresh PostgreSQL 17
logical dump was checksummed and restored separately into PostgreSQL 17 and
19. Public table row counts and content hashes, sequence state, and database
encoding and locale matched. Before reopening writes, the Ansible guards
passed, the PostgreSQL 19 container restarted successfully and the data still
matched, and Rails had no pending migrations. Both public pages returned
HTTP 200 after reopening. The successful maintenance attempt took about
30 seconds; an earlier attempt returned to PostgreSQL 17 before any target
writes.

The original `/opt/dinnizer/postgres-17` cluster and its stopped container,
`dinnizer-db-pg17-retained`, remain available. The final dump, checksum,
stopped-cluster copy, and comparison results are in the root-only
`/var/lib/autoconfig-migration/dinnizer-pg17-to-19-20261205` directory.
Recovering back to 17 after reopening writes requires reconciling changes
made on 19. End-to-end production account and external integration flows
were not part of the cutover checks.

## Umami 3.5 rehearsal, 2026-11-29

On an internal-only Docker network, a logical dump of the running Umami
PostgreSQL 15 database was restored to a separate PostgreSQL 15 container.
Umami 3.5.0 started against that copy using temporary secrets and disabled
telemetry. Its heartbeat returned HTTP 200 and Prisma reported the
`27_add_error_tracking` migration finished. Temporary containers and network
were removed. This did not test login, tracking, real secrets or two-factor
authentication or rollback. The production service and
database were not switched over.

Separately, the Umami SQL dump from Borg archive
`serverannah-2026-11-29T00-00-17` was streamed directly into an isolated
PostgreSQL 15 container. Restore completed with `ON_ERROR_STOP` enabled; the
restored database had 27 public tables and 26 completed Prisma migrations.
The container was removed. This verifies that this archived dump can be loaded,
not that all data, credentials, other application files, or off-site copies
are recoverable.

### Umami PostgreSQL 19 restore rehearsal, 2026-12-05

The Umami SQL dump in Borg archive `serverannah-2026-12-05T10-18-14`
was restored into isolated PostgreSQL 15.19 and 19.0 containers. All 30
public tables matched by row count and content hash, including the 27
completed Prisma migrations. Encoding and locale also matched. The
PostgreSQL 19 image installed `pgcrypto` 1.4 in place of 1.3 and passed a
SHA-256 digest smoke test.

The app ran the same Umami 3.5.0 image as production, with temporary secrets
and no published port. Heartbeat, sign-in with a temporary account, website
creation and retrieval, and analytics ingestion passed. The test pageview
and all table fingerprints survived recreation of both containers. PostgreSQL
reopened the cluster at `19/docker` under the `/var/lib/postgresql` bind
mount. The root-only verification records are in
`/var/lib/autoconfig-migration/umami-pg15-to-19-20261205/trial.7eAsrG`.

Production stayed on 15.19 during this test. The rehearsal did not exercise
the production proxy, existing credentials, or two-factor authentication.

The subsequent Ansible rehearsal used the same Borg dump on an internal
Docker network. Ansible refused a missing cluster, a bind mount that did
not cover `PGDATA`, and a mismatched `PG_VERSION` before replacing the
running PostgreSQL 15 container. The managed 15 → 19 → 15 cutover and
rollback preserved all 30 table fingerprints. Umami passed its heartbeat
on each side and a repeat deployment on 19 reported zero changes.

For the managed cutover, pause analytics writes and take a fresh logical
dump. Keep `/opt/umami/postgres` and the stopped PostgreSQL 15 container
available for rollback. Restore to `/opt/umami/postgres-19`, mounted at
`/var/lib/postgresql`, and validate the application under a separate
container name before making it reachable through the public proxy.
Once the public app can accept writes, a return to PostgreSQL 15 requires
reconciling new analytics data first.

### Umami production cutover to PostgreSQL 19, 2026-12-05

The cutover paused analytics at 11:16:49 UTC and began reopening public
traffic at 11:17:28 UTC. Before traffic reopened, the final PostgreSQL 15
dump passed its checksum and all 30 table fingerprints matched both the
PostgreSQL 19 restore and the database serving the validation app. The
public tracker, administrator sign-in, and authenticated website listing
returned HTTP 200; Umami's internal heartbeat also passed. Production
uses commit `b7101b8` for the pinned PostgreSQL 19.0 image, bind mount,
and backup exclusion. The pull, Borg backup, and data-backup timers
resumed after that commit was applied. A fresh Umami dump from Borg archive
`serverannah-2026-12-05T11-18-56` restored into isolated PostgreSQL 19.0
with all 30 tables, 27 completed Prisma migrations, and analytics events.

The stopped `umami-db-pg15-retained` container still mounts the original
`/opt/umami/postgres` cluster. The final dump, checksum, and comparisons
are in the root-only
`/var/lib/autoconfig-migration/umami-pg15-to-19-20261205/production.Wiqquu`
directory.

## DocuSeal 3.4 rehearsal, 2026-11-29

A logical dump of DocuSeal's PostgreSQL 18 database and a separate copy of its
persisted application-data directory were used on an internal-only Docker
network. DocuSeal 3.4.0 returned HTTP 200 and
`rails db:abort_if_pending_migrations` succeeded. The temporary containers,
network and copied data volume were removed. An earlier rehearsal with an
empty application-data directory returned HTTP 500; copying persisted state
made the basic readiness test pass. Neither test exercised login, signing,
email, document recovery, Borg restore or rollback. Production was not
switched over.

### DocuSeal PostgreSQL 19 rehearsal and production cutover, 2026-12-05

The pre-cutover Borg archive restored into isolated PostgreSQL 18.7 and 19.0
clusters. All 46 public tables matched by row count and content hash, and
sequence state and locale matched. DocuSeal 3.4.0 verified checksums and readable
pages for all nine archived PDFs using the application-data directory from the
same archive. A temporary administrator signed in; a separate synthetic signer
opened a capability link, uploaded a signature, completed the form, and
downloaded the resulting PDF. Recreating both containers preserved all table
fingerprints and the exact signed PDF. No external email was sent.

Ansible rejected a missing cluster, a mount that did not cover `PGDATA`, and a
wrong `PG_VERSION` before replacing the running database. A managed
18 → 19 → 18 rehearsal preserved all 46 table fingerprints. A repeat deployment
on 19 preserved the database container.

Production paused writes at 12:09:27 UTC. The final dump checksum and all 46
table fingerprints matched the isolated restore and production PostgreSQL 19.0
before reopening traffic. The isolated application also passed its Rails
migration check and verified all nine PDFs. Public health and sign-in returned
HTTP 200 by 12:10:09 UTC. The PostgreSQL 19 cluster is in `19/docker` under
`/opt/docuseal/postgres-19`, mounted at `/var/lib/postgresql`.

The original `/opt/docuseal/postgres` cluster and `docuseal-db-pg18-retained`
container remain stopped. The final dump, checksum and comparisons are under
`/var/lib/autoconfig-migration/docuseal-pg18-to-19-20261205/production.Bp8i76`.
After traffic has reopened, reconcile new database and document writes before
returning to PostgreSQL 18.

Ansible deployed commit `82b6337` and resumed the pull, Borg, and data-backup
timers. The local Borg archive `serverannah-2026-12-05T12-12-10` restored into
isolated PostgreSQL 19.0. All 46 table fingerprints matched the production
cutover and DocuSeal opened all nine archived PDFs. Borg excluded both raw
cluster directories.

The same archive was downloaded from the Google Drive Borg mirror and restored
into a separate PostgreSQL 19.0 instance. All 46 table fingerprints matched
the production cutover and DocuSeal verified all nine PDFs again using the
off-site application data.

### Axelor PostgreSQL 19 rehearsal, 2026-12-05

Borg archive `serverannah-2026-12-05T11-18-56` restored into PostgreSQL
16.16 and 19.0. All 1,175 public tables matched by row count and content
hash, as did sequence state and database locale (`en_US.utf8`, libc 2.41).
Both restores had the `unaccent` extension. The single-transaction logical
restore needed `max_locks_per_transaction=512` on the restore instance;
the running service uses PostgreSQL's default.

On an internal-only Docker network, Axelor AOS CE 9.0 served its frontend
and application-info endpoint. An administrator with an isolated test
password signed in and opened the accounting-move listing before and after
the application and database containers were recreated. Across recreation,
1,172 table fingerprints were unchanged. Axelor rewrote three application
metadata tables (`meta_module`, `meta_select_item`, and `studio_app`) at
startup; validate the application against a separate copy so those writes
do not alter the production restore before it is checked.

The managed 16 → 19 → 16 rehearsal rejected a missing cluster, a mount that
did not cover `PGDATA`, and a mismatched `PG_VERSION` before replacing the
running PostgreSQL 16 container. Axelor served its frontend and
application-info endpoint on both versions. All 1,169 tables outside the
six Axelor startup metadata tables matched across the managed switches.
A repeat deployment on PostgreSQL 19 preserved the database container.

The Serverannah configuration uses the pinned PostgreSQL 19 Trixie image
with `/opt/axelor/postgres-19` mounted at `/var/lib/postgresql`. Ansible
requires an existing cluster with the correct major version and checks
the restored Axelor schema before starting the application. Borg backs up
the logical dump and Axelor application data and excludes both raw cluster
directories. The original PostgreSQL 16 cluster is retained at
`/opt/axelor/postgres`. A return to that cluster after reopening traffic
requires reconciling new database and application-data writes first.

### Axelor production cutover to PostgreSQL 19, 2026-12-05

Two preliminary cutovers returned to PostgreSQL 16 before allowing writes
on PostgreSQL 19: the disposable database mount had incorrect ownership
in the first, and the isolated sign-in ran before Axelor finished rebuilding
its metadata in the second. The successful cutover first completed an
authenticated rehearsal on a fresh PostgreSQL 19 copy while production
was still online.

Writes were paused at 12:33:42 UTC. The final dump checksum passed, and the
restored data, sequence state, locale, and application files matched the
authenticated copy. All 1,175 table fingerprints matched on the production
PostgreSQL 19 cluster before writes reopened. The public frontend and
application-info endpoint returned HTTP 200 by 12:35:11 UTC.

Ansible deployed commit `082f770` and resumed the pull, Borg backup, and
data-backup timers. Local Borg archive `serverannah-2026-12-05T12-35-50`
excluded both raw clusters and restored the PostgreSQL 19.0 dump and
application data. The restored database had all 1,175 public tables, and an
isolated administrator session opened the accounting-move listing.

After refreshing the Google Drive Borg mirror, the same post-cutover archive
was restored from the downloaded off-site repository. All 1,175 table
fingerprints and sequence states matched the local post-cutover restore.
The isolated app served the frontend and application-info endpoint, and an
administrator signed in and opened the accounting-move listing.

The original `/opt/axelor/postgres` cluster and
`axelor-db-pg16-retained` container remain stopped. The final dump,
checksum, and validation records are in the root-only
`/var/lib/autoconfig-migration/axelor-pg16-to-19-20261205/production.RUW84p`.
