# Database upgrade planning for Serverannah

Renovate image-tag PRs are proposals, not migration procedures. Merging to
`main` can trigger Ansible deployment, so do not merge a database version
change until its migration has been rehearsed and its cutover is ready.

## Inventory and prerequisites

As of 2026-11-29, the deployed PostgreSQL containers are Umami 15, DocuSeal 18,
Axelor 16 and Dinnizer 11; MariaDB is Nextcloud 11 and Aumenuilya 11.4.
Nextcloud also uses Redis 7. Inspect the actual server versions and deployed
image digests again before planning: tags such as `mariadb:11` can move.
PostgreSQL 11 is unsupported upstream, making Dinnizer a priority for a
separately tested migration, not a reason to jump blindly to 19.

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

Treat 11.4 to 11.8 as a version-series upgrade requiring compatibility review,
not as an ordinary patch. Check the application's supported versions and the
[MariaDB upgrade paths](https://mariadb.com/docs/server/server-management/install-and-upgrade-mariadb/upgrading/mariadb-community-server-upgrade-paths).
Rehearse the documented upgrade and `mariadb-upgrade` where required on a
restored copy. Take a verified fresh logical backup and a recoverable copy of
the original data before cutover; stop writes and preserve the old instance.
Do not assume a downgrade can use upgraded data files. The dashboard's
MariaDB 13 proposal must not be merged without a separately validated
supported path and application compatibility.

## Redis

Before Redis 7 to 8, identify whether Nextcloud's Redis contains persistent or
reconstructible state, inspect its actual configuration and persistence, and
check Nextcloud and Redis compatibility and release notes. Rehearse against a
copy; preserve a recoverable snapshot if state matters. Test Nextcloud locking,
sessions and cache after cutover. Do not assume that deleting Redis state or
reverting its image is safe.

No production migration has been performed or validated by this document.
