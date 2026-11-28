# Fleet dependency updates

Install the [Mend Renovate GitHub App](https://github.com/apps/renovate) for
this repository to activate `renovate.json`. The configuration alone does not
run Renovate. Its dependency dashboard and pull requests propose changes;
they are not merged automatically. A merged change is deployed by each host's
normal Ansible pull schedule, subject to that run succeeding.

The custom managers cover numeric Docker image tags in role defaults and the
lazydocker release pin. Renovate's other built-in managers may cover additional
repository dependencies. Moving tags such as `latest`, `stable`, and `alpine`
are not version proposals: whether they update depends on the relevant pull
and container recreation tasks.

Before merging, check release notes, compatibility, tests, backup and recovery,
and whether the relevant Ansible tasks actually pull the new image. In
particular, database major upgrades require an explicit migration plan; changing
the image tag is not a migration. Nextcloud major releases can require
sequential upgrades. Desktop package holds in host vars are excluded because
they address a specific regression and must not be lifted merely because a
newer version exists.

Coverage is deliberately incomplete: ScreenGuard and server tuios use
separately pinned checksums. They must be updated together with their versions
and are not covered by these custom managers. ScreenGuard's agent and server
versions must also remain coordinated. Do not merge a version-only update for
these components. Add and test coordinated version-and-digest support before
enabling Renovate for them. Other package-manager and host update mechanisms
are outside this configuration.
