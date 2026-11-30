# Windows migration runbook

`windows_lenovo_migration.yml` runs the preflight and then the selected restore
and application phases. It does nothing beyond preflight unless sources or
packages are explicitly supplied. It is not a complete system-image restore.

Use a private inventory containing exactly one `lenovo_migration` Windows
host, with Windows OpenSSH configured for the `isabel` account. Confirm the
target before running; never use the old HP as the target. The source PC and
backup are not deleted or modified.

For a new OpenSSH setup whose default shell is still `cmd.exe`, first verify
the server host key out of band and install a dedicated SSH public key. Supply
`ansible_host`, `ansible_user`, `ansible_ssh_private_key_file`, and
`windows_ssh_known_hosts` (a private known-hosts file containing the verified
key) in the inventory, then run `windows_ssh_bootstrap.yml`. It configures
PowerShell as the SSH default shell and refuses to replace a different
explicitly configured shell. The account must have permission to change the
OpenSSH registry setting. This does not install OpenSSH or configure firewall
rules. Run the read-only preflight afterward.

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
bookmarks and credentials. Office entitlement and activation,
printers, wallpaper and unsupported or unselected applications still require
manual work. Keep the old PC and an independent backup until Isabel has
verified the result.

## Optional profile, appearance and printer phases

Add the following only after reviewing each source; paths are controller paths:

```yaml
windows_migration_thunderbird_src: /absolute/path/to/Thunderbird
windows_migration_chrome_bookmarks_src: /absolute/path/to/Bookmarks
windows_migration_wallpaper_src: /absolute/path/to/wallpaper.jpg
windows_migration_inspect_office_printers: true
windows_migration_printers:
  - name: Example printer
    driver: Installed driver name
    port: Existing port name
```

With Thunderbird closed, its phase stages and SHA-256 verifies the complete
backup under `%APPDATA%\Thunderbird.migration-staging`. It does not activate
or replace a profile: follow Mozilla's supported profile procedure separately.
External profiles require separate handling. The backup may contain private
credentials and executable extensions. Chrome must also be closed; its phase
copies bookmarks only if no bookmarks file exists in the default profile.
It does not migrate passwords, cookies, other browser state or Firefox.

The wallpaper phase saves an image and registry path; sign out and back in or
select the copied image in Settings to refresh the interactive desktop. Office
inventory does not prove license status; activation requires the entitlement
owner to sign in interactively. Printer queues require an already installed
driver and port; conflicting existing queues are not changed. Verify the
driver, printer, scanner and a test page manually. OneDrive is not configured
or migrated.
