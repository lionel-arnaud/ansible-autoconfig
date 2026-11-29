# Windows migration runbook

`windows_lenovo_migration.yml` runs the preflight and then the selected restore
and application phases. It does nothing beyond preflight unless sources or
packages are explicitly supplied. It is not a complete system-image restore.

Use a private inventory containing exactly one `lenovo_migration` Windows
host, with Windows OpenSSH configured for the `isabel` account. Confirm the
target before running; never use the old HP as the target. The source PC and
backup are not deleted or modified.

Create a **private**, reviewed variables file outside Git. For example, with
synthetic or already-reviewed data and destination paths appropriate to the
actual target:

```yaml
windows_migration_restore:
  - src: /absolute/path/to/reviewed-backup/Documents
    dest: 'C:\Users\isabel\Documents'
  - src: /absolute/path/to/reviewed-backup/Desktop
    dest: 'C:\Users\isabel\Desktop'
windows_migration_packages:
  - VideoLAN.VLC
  - Mozilla.Thunderbird
windows_migration_show_paths: true
```

The actual profile name and Documents/Desktop locations can differ from these
examples, including when OneDrive redirects folders. Confirm them first.
Review each source, scan results, cloud-only files and exclusions; do not map
the whole backup blindly. Select only exact package IDs, publishers and
licenses you have checked. Omit `windows_migration_packages` to skip installs.
Installation uses winget's official source, but availability, installer UI,
permissions, licensing and reboots vary. A failure stops the run; fix the
cause and rerun. No automatic reboots are performed.

```sh
ansible-playbook -i /private/lenovo-inventory.yml windows_lenovo_migration.yml \
  -e @/private/migration-vars.yml
```

The restore hashes selected source files, copies missing files one at a time,
and checks each new file's SHA-256. Existing identical files are skipped;
different existing files are left in place and counted as conflicts. Reruns
retry missing files but do not resume a partially transferred file. It can be
slow for thousands of files and large files may be transferred again after an
interruption. Test with a small selection and ensure sufficient target space.
The backup must remain stable while the run is in progress.

Symbolic links and common executable/script extensions are excluded and
counted. This is not malware scanning; review the scan and exclusions.
With `windows_migration_show_paths: true`, conflict and exclusion paths are
printed and enter the Ansible log: keep both private. This generic data copy
does not preserve Windows ACLs, alternate data streams, cloud placeholders,
empty directories or all Windows metadata.

Do **not** use this generic copy for browser profiles or Thunderbird profile
migration: script exclusions and externally located profiles can make a
profile incomplete, and passwords/cookies can be device-protected. Close
Thunderbird and follow Mozilla's supported profile procedure separately;
verify mail, contacts and calendars. Use supported browser sync/import for
bookmarks and credentials. Office entitlement and activation, OneDrive sign-in,
printers, wallpaper and unsupported or unselected applications still require
manual work. Keep the old PC and an independent backup until Isabel has
verified the result.
