# Fleet dependency updates

Serverannah runs the official Renovate container daily via
`autoconfig-renovate.timer`. The service skips until
`/etc/ansible/secrets/renovate.env` exists. Its dependency dashboard and pull
requests propose changes. Renovate can merge dependency updates, including major
updates and trading libraries, after seven days and passing checks. Database
images, Nextcloud major updates, and the currently incompatible pytest and
pytest-asyncio upgrades remain manual.
Renovate performs the merge on a subsequent scheduled run, not immediately.
A merged change is deployed by each host's normal Ansible pull schedule,
subject to that run succeeding.

You can work directly on `main` in your user-owned Git checkout. Pull before
working and before pushing, since Renovate may have merged in the meantime:

```sh
git pull --rebase
# Edit files in files/dotfiles/, then commit your changes.
git push
apull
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
checkout that `apull` resets. Editing such a live file does not change your
user-owned working checkout, and an `apull` can discard that edit. Make
repository changes in the working checkout, commit and push them, then run
`apull`; don't edit or commit from `/opt/ansible-pull`.

Renovate manages its own branches and
pull requests; you need only inspect proposals that are not eligible for
automerge or that fail checks. Automatic merges can deploy incompatible
updates, cause outages or affect trading behavior. The release-pin check does
not test dependency installation, the fleet or application behavior. The
seven-day delay also applies to security updates; manually review and merge
urgent fixes sooner. Set the broad package rule's `automerge` to `false` to
disable automatic merging.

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

The custom managers cover numeric Docker image tags in role defaults and the
lazydocker release pin. Renovate's other built-in managers may cover additional
repository dependencies. Moving tags such as `latest`, `stable`, and `alpine`
are not version proposals: whether they update depends on the relevant pull
and container recreation tasks.

For manual updates, check release notes, compatibility, tests, backup and
recovery, and whether the relevant Ansible tasks actually pull the new image.
Database major upgrades require an explicit migration plan; changing the image
tag is not a migration. Nextcloud major releases can require sequential
upgrades. Desktop package holds in host vars are excluded because
they address a specific regression and must not be lifted merely because a
newer version exists.

Coverage is deliberately incomplete: ScreenGuard and server tuios use
separately pinned checksums. They must be updated together with their versions
and are not covered by these custom managers. ScreenGuard's agent and server
versions must also remain coordinated. Do not merge a version-only update for
these components. Add and test coordinated version-and-digest support before
enabling Renovate for them. Other package-manager and host update mechanisms
are outside this configuration.

## Release pin verification

The `Verify release pins` GitHub Actions workflow checks the pinned TUIOS and
ScreenGuard releases on pull requests and pushes. It requires the server and
agent ScreenGuard versions to match, checks the exact asset names and GitHub's
release metadata, and downloads and hashes each asset independently. Missing
assets, missing metadata, network failures, and mismatches fail the check.
Run it locally with `python3 scripts/verify_release_pins.py`; optionally set
`GITHUB_TOKEN` to avoid anonymous API rate limits.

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
