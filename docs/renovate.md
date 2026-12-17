# Fleet dependency updates

For the difference between a merged PR, an OS package upgrade and a verified
deployment, start with [Updates and upgrades](updates.md).

Serverannah runs the official Renovate container daily via
`autoconfig-renovate.timer`. The service skips until
`/etc/ansible/secrets/renovate.env` exists. Its dependency dashboard and pull
requests propose changes. Renovate is configured to merge supported dependency
updates automatically, except PostgreSQL and MariaDB Docker images and Redis
major Docker image upgrades, which require manual review and merge. Other updates, including Nextcloud major
versions, test dependencies and trading libraries, remain automatic. There is no locally
configured seven-day release-age hold. Checks and Renovate's own merge
conditions still apply; automatic merging has not yet been verified end to end.
Renovate performs the merge on a subsequent scheduled run, not immediately.
A merged change is deployed by each host's normal Ansible pull schedule,
subject to that run succeeding.

You can work directly on `main` in your user-owned Git checkout. Pull before
working and before pushing, since Renovate may have merged in the meantime:

```sh
git pull --rebase
# Edit files in files/dotfiles/, then commit your changes.
git push
ap
```

If Git reports a conflict or rejects a push because `main` moved, resolve the
conflict or pull and rebase before retrying; do not force-push. Your account can
bypass the required release-pin check for direct pushes, so a change can deploy
before the check finishes. The check still runs on pushes and pull requests.
The separate protections against deleting or force-pushing `main` remain active.
The Renovate token acts as the same GitHub account and may also have this bypass;
do not assume GitHub independently enforces the check for Renovate. Confirm
that an eligible Renovate update waits for the check before trusting automerge.

The live stowed dotfiles may link into `/opt/ansible-pull`, a separate managed
checkout that `ap` resets. Editing such a live file does not change your
user-owned working checkout, and `ap` can discard that edit. Make
repository changes in the working checkout, commit and push them, then run
`ap`; don't edit or commit from `/opt/ansible-pull`.

Renovate manages its own branches and pull requests; inspect proposals that
remain blocked or fail checks. Automatic updates can cause outages, affect
trading, or damage or make data inaccessible: database and Nextcloud major
upgrades may require migration steps not handled by a version bump. Review
each database and its migration separately; a grouped PR is not a migration
plan. The
release-pin check does not test dependency installation, the fleet or
application behavior. Set `automerge` to `false` to disable automatic merging.
Pull, backup and Renovate services have failure notifications, but not every broken
application or incomplete migration is necessarily detected or reported.

## Create and install a token

Create a fine-grained personal access token at
<https://github.com/settings/personal-access-tokens/new>. Select the
`lionel-arnaud` resource owner, choose **Only select repositories**, and select
`ansible-autoconfig`. Grant repository permissions **Contents: Read and write**,
**Issues: Read and write**, and **Pull requests: Read and write**; Metadata read
is automatic. Set an expiration and record it in a password manager. A dedicated
bot account is preferable to a personal account, if available.

On Serverannah, enter the token at the silent prompt (not on the command line):

```sh
ssh -t serverannah 'sudo sh -c '"'"'umask 077; printf "GitHub token: " >&2; stty -echo; IFS= read -r token; stty echo; printf "\n" >&2; test -n "$token" || exit 1; printf "RENOVATE_TOKEN=%s\n" "$token" > /etc/ansible/secrets/renovate.env'"'"''
```

Do not share the token or put it in Git. Then run
`ssh serverannah 'sudo systemctl start autoconfig-renovate.service'` and inspect
`ssh serverannah 'sudo journalctl -u autoconfig-renovate.service -n 100 --no-pager'`.
If permissions are insufficient, inspect the log and adjust the token; fine-grained
token permission requirements can vary with enabled managers. Replace the file
when the token expires. To stop scheduled checks, disable the timer and set
`server_renovate_enabled: false` in the playbook.

Workflow-file updates additionally require repository **Workflows: write**
on the Renovate token. GitHub rejected Renovate's checkout update, consistent
with the token lacking that permission; updates can instead be proposed manually using a separately
authorized credential. Granting this permission lets the token propose changes
to workflow files, increasing its security impact; do not replace or broaden a
token without considering that trade-off. See the
[Renovate GitHub permission documentation](https://docs.renovatebot.com/modules/platform/github/#permissions).

The custom managers cover numeric Docker image tags in role defaults,
PostgreSQL, MariaDB, Odoo and WordPress image overrides in extensionless
`host_vars` files, and the lazydocker release pin. Host overrides get separate
branches from role defaults. On Serverannah, Renovate can automerge digest
updates for production Odoo `19.0` and AuMenuIlYA WordPress `php8.2-apache`
without changing either tag.
Renovate's other built-in managers may cover additional
repository dependencies. Moving tags such as `latest`, `stable`, and `alpine`
are not version proposals: whether they update depends on the relevant pull
and container recreation tasks.

Check whether the relevant Ansible tasks actually pull new images. Changing a
database image tag is not a migration; Nextcloud major releases can require
sequential upgrades. Automated major updates accept this risk and may require
manual recovery. Desktop package holds in host vars are excluded because
they address a specific regression and must not be lifted merely because a
newer version exists.

Other package-manager and host update mechanisms are outside this configuration.

## TUIOS updates

The configured Serverannah `autoconfig-tuios-update.timer` checks daily for a
stable release once deployed. Its first end-to-end run is not yet verified.
Like the ScreenGuard updater, it independently verifies the exact
archive and its digest, proposes a PR, and sends an ntfy notification. GitHub
Actions merges eligible updater PRs after `release-pins` passes on their exact
head commit, as described below.
Failures use the existing systemd failure notifier. It shares the Renovate
token and ScreenGuard updater directory. Normal Ansible pulls deploy the merged
update. A stranded branch requires manual inspection. Stop the timer with
`sudo systemctl disable --now autoconfig-tuios-update.timer`; Ansible will
re-enable it while `server_renovate_enabled` is true.

## ScreenGuard updates

On Serverannah, `autoconfig-screenguard-update.timer` checks daily for the
latest stable GitHub release. The updater uses the existing Renovate token,
updates server and agent versions and all three asset checksums together, and
independently verifies downloaded assets before creating a PR. It sends an ntfy
notification for a new PR; service failures use the existing failure notifier.
Notifications depend on the configured ntfy topic and delivery service.
The v0.10.22 update was proposed, notified, manually merged and deployed.

An existing PR is not overwritten; a stranded branch causes a failure
notification and requires manual inspection.
If the notifier or its network fails, consult the journal. Disable this check
with `sudo systemctl disable --now autoconfig-screenguard-update.timer`; set
`server_renovate_enabled: false` to prevent Ansible re-enabling it (this also
disables management of Renovate's timer). To run it manually, use
`sudo systemctl start autoconfig-screenguard-update.service` on Serverannah and
inspect its journal. As with other pins, deployment follows normal pulls.

## Release pin verification

The `Verify release pins` GitHub Actions workflow checks the pinned TUIOS and
ScreenGuard releases on pull requests and pushes. It requires the server and
agent ScreenGuard versions to match, checks the exact asset names and GitHub's
release metadata, and downloads and hashes each asset independently. Missing
assets, missing metadata, network failures, and mismatches fail the check.
Run it locally with `python3 scripts/verify_release_pins.py`; optionally set
`GITHUB_TOKEN` to avoid anonymous API rate limits.

For the dedicated ScreenGuard and TUIOS updater branches, `release-pins`
checks out the exact PR head. A separate workflow on `main` runs after that
check succeeds. It accepts only the owner's same-repository updater PRs
targeting `main` and touching the expected files. It asks GitHub to squash
merge with the verified SHA, so a newer head must pass its own check. It uses
the GitHub Actions token, which is subject to the repository ruleset.
Open the **Automerge verified release updates** workflow in GitHub Actions if
a verified updater PR stays open.

GitHub requires this check for non-bypass actors; the owner account can bypass
it to support direct pushes, including through tokens acting as that account.
The check does not replace release review or fix incorrect Renovate-generated
digests.

In an isolated Renovate 45.4.0 PR-generation test,
`github-release-attachments` updated the ScreenGuard server and agent pins to
hashes of their `.sha256` sidecar files rather than the binaries. Grouping the
updates did not correct them. Renovate also retained an invalid old digest
when it could not identify an asset. Do not enable these managers without
testing generated PRs against the validator.
