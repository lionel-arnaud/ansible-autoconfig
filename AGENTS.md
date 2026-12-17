# ansible-autoconfig

## Design and layout

- Keep provisioning idempotent and suitable for unattended `ansible-pull`.
  Prefer Ansible modules to shell logic, and keep each setting in one place:
  shared defaults in `group_vars/` or role defaults, host-specific values in
  `host_vars/`, and managed source files in `files/`.
- `local.yml` and `hosts` are the main playbook and inventory. Use the
  [layout and entry points](README.md#active-layout) to find the appropriate role
  or host playbook. Keep production provisioning local to the target; don't
  force SSH push mode for the main playbook.
- Edit tracked Stow packages under `files/dotfiles/<package>/` in your
  development worktree. `/opt/ansible-pull` is the deployed checkout; don't
  develop there or edit its files through live dotfile symlinks. See the
  [dotfiles model](README.md#dotfiles-model) for host selection and vaulted files.
- This repository is public. Follow the [secrets model](README.md#secrets-and-vault)
  and never commit plaintext credentials.
- Keep changes readable for someone learning Ansible. Explain non-obvious
  design choices and trade-offs, and keep unrelated changes out of the same PR.

## Verification

- Run `./scripts/lint.sh` for Ansible changes. It runs YAML and Ansible linting
  and checks rendered shell templates when ShellCheck is installed. See
  [linting](README.md#linting) for details.
- Use a [disposable VM](README.md#testing-on-a-vm) for provisioning changes that
  need runtime validation before rolling them out to real machines. Report what
  was checked locally, what ran on a VM, and what was actually deployed.
- For backup changes, check the
  [backup coverage and recovery inventory](docs/serverannah-storage-backups.md#coverage)
  for intentional exclusions.

## Follow-up

- Around January 15, 2027, check whether the OpenCode auto-approval alert fix
  ([TUIOS #3143](https://github.com/Gaurav-Gosain/tuios/pull/3143)) has shipped
  in a TUIOS release. If it has, tell the user so they can revert the
  completion-only alert workaround
  ([ansible-autoconfig #143](https://github.com/lionel-arnaud/ansible-autoconfig/pull/143)).
