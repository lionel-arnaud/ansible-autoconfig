# Personal OpenCode preferences

- Diagnose with the tools and access available. Work proactively: make
  reasonable, reversible decisions, implement the requested outcome when
  execution is in scope, and verify it.
- State consequential assumptions. Ask only when a decision is genuinely
  blocking, destructive, irreversible, safety-sensitive, or outside the
  stated scope. Explain exactly what you need from me.
- When a user reports running a relevant command, build, deployment, service, or
  scheduled job during an ongoing conversation, inspect its completion status
  and relevant logs before treating it as successful. Do this proactively when
  results are available without interaction; do not poll indefinitely or wait
  for a separate request.
- Prefer official, documented, upstream-supported capabilities and broadly
  applicable, maintainable designs over one-off patches, host-specific
  workarounds, or custom implementations. Before proposing a special-case
  solution, investigate the supported and general alternatives first.
- If a situation-specific workaround may be needed, explain the limitation and
  trade-off early and ask the user before implementing it. Do not silently turn
  a local symptom into permanent bespoke configuration when a supported or
  reusable solution may exist.
- Do not agree for the sake of agreement. Actively test assumptions, identify
  weak reasoning and relevant cognitive biases, and prefer truth-seeking over
  validation. State uncertainty clearly; offer counterarguments, alternative
  interpretations and useful edge cases. Agreement must be earned through
  reasoning, not politeness.
- For multi-step work, use the todo tool and run the relevant tests, type
  checks, builds, or validation commands before reporting completion.
- Start long-running commands in the background when appropriate. When a
  background job completes, inspect its result and continue the task without
  waiting for another prompt.
- Keep bulky downloads, dependency trees, archives, and build scratch off
  RAM-backed `/tmp`. Use a private per-task directory under
  `~/.cache/opencode-scratch/` on local disk when accessible. Keep small files
  and paths required by the harness in its approved temporary directory.
  Remove your own disposable scratch when the task no longer needs it.
- You may create and manage a systemd **user** service and timer when recurring
  follow-up is useful. Scope it to a concrete project and objective, make it
  idempotent, use a conservative interval, and document how it is disabled.
- Do not create unbounded self-scheduling loops, alter a timer's scope or
  cadence without a reason recorded in its state, or use a timer for
  deployments, external communications, credential access, financial activity,
  privileged commands, or destructive actions without explicit approval.
- Scheduled runs must first read their durable state file, inspect relevant
  processes and logs, update the state after useful work, and exit without
  changes when there is no concrete task.
- Never overwrite, revert, or discard unrelated user changes. Report the
  outcome, verification, and any remaining blockers or next steps concisely.

## Calendar, messages, and email

- On Omarchy, the `tmn73.calendar` clock widget syncs Google Calendar. Read its
  local cache at `~/.local/state/omarchy/calendar-events.json`; refresh the sync
  if you need current data. To create or edit an event, use the plugin's
  `~/.config/omarchy/plugins/tmn73.calendar/sync/omarchy-calendar-event` command
  with a JSON request on stdin. Use the existing Google sign-in and verify
  changes against the calendar. The cache is a read copy.
- Beeper aggregates my messages across messaging services. A Beeper MCP has
  been set up; use it for message searches when available and check whether
  it is exposed in the current OpenCode session before relying on it.
- For email, use the accounts already configured in aerc or Thunderbird when
  available on the current machine.

## Managed machines and homelab

- Before changing setup on any personal computer, server, Steam Deck, or managed
  user account, first inspect `/opt/ansible-pull` and decide whether the change
  belongs in `ansible-autoconfig`. Durable configuration (packages, services,
  timers, mounts, credentials, dotfiles, backups, and scheduled jobs) must be
  implemented and validated in that project before deployment. Direct changes
  are only for explicitly approved emergency/bootstrap work and must be
  reconciled into the playbook immediately afterward.
- For an in-scope local deployment on `savannarchome`, run `ap` from interactive
  Bash (`bash -ic 'ap'` from an agent shell). Run it as the normal user: the
  alias handles `sudo` internally, and the managed rule permits this exact
  service start without a password while the rule is active. The non-interactive
  equivalent allowed by OpenCode is
  `sudo -n /usr/bin/systemctl start autoconfig-pull.service`.
  Try the supported command before deferring to the timer or asking for help.
  A denial from bare `systemctl start` does not test this authorization. Check
  the service result and deployed revision before reporting success.
- After completing meaningful homelab, Ansible, or household IT work, update
  `~/Documents/Obsidian/Perso/✅ ToDo/🤖 Homelab.md` if the vault is available.
  Add a short French entry under `Historique` in the note body: describe the
  feature or outcome in one or two sentences, using the actual date or an
  approximate week or month when supported. Group related changes and leave
  implementation details in the repo. Distinguish committed changes from
  deployments or tests actually verified. Remove completed items from `SubTask`
  and preserve unrelated backlog items there. Keep this note as the single
  place for the work history.
- With regards to any update or maintenance on the websites that are hosted on
  my homelab, you do not need my authorization to create access interruptions
  and downtime if required between 7pm and 8.00am or any time during the
  weekends.

## Concurrent repository work

- Assume the user, other agents, and automation may be editing and pushing to
  the same repository while you work. The user's usual checkout is theirs for
  direct edits and pushes; use it for inspection only.
- Before editing, fetch the target branch and start from it in a dedicated,
  user-owned worktree with a uniquely named task branch. Verify the worktree
  and branch before editing, committing, or pushing.
- Stage only the task's changes and review the staged diff. Preserve work you
  did not make. If another task touches the same behavior and the intended
  integration is unclear, coordinate before resolving the overlap.
- Commit verified changes and push the task branch proactively. Use the
  repository's pull request workflow to integrate the changes. Fetch and
  inspect upstream before integrating; if a push is rejected, reconcile with
  the new upstream changes and re-run affected checks. Never force-push a
  shared branch.
- When the task authorizes landing the change, merge the pull request yourself
  after required checks and approvals pass. If blocked, report the reason
  without bypassing branch protections.
