# Kidsbook HP cutover status

Cutover completed on 2026-12-16. The HP is the only active Kidsbook and uses
`kidsbook` for its hostname, Ansible inventory name and ScreenGuard display
name. The MacBook is retired; its offline ScreenGuard record was kept for
history. See [the replacement runbook](REPLACEMENT.md) for the current setup.

Serverannah's playbook authorizes the HP's backup key for `kidsbook-hp/`.
The retired MacBook's key was revoked and its original `kidsbook/` inbox was
deleted after the first HP backup was verified.

## Pre-cutover checklist (snapshot from 2026-12-03)

The checklist below records what was open during the trial.

- [ ] Test the Space Mission GUI in a graphical session. The source copy was
  checksum-verified and separate fresh Oscar and Romy test profiles are in
  `/home/daddy/Mission-Espace-tests`; the children's saves were not copied.
- [ ] If useful for migration, investigate the direct Ethernet connection:
  the MacBook profile was inactive and the link previously negotiated at
  100 Mbit/s.
- [ ] Before cutover, verify backups and restoreability, children's data,
  accounts, game progress, applications, ScreenGuard and parental controls on
  the HP. Keep the original MacBook intact until the cutover decision.
- [ ] After cutover, review and integrate the HP into the normal Ansible pull,
  including whether and for which accounts to install terminal tools such as
  Starship. Avoid running replacement-specific configuration on the MacBook.
- [ ] Test LEGO Party, Nickelodeon All-Star Brawl 2 and Rivals of Aether II
  on each child account and verify separate saves. The shared SSD copies were
  checksum-verified; each account has shortcuts, Proton Experimental mappings,
  and Steam artwork. Proton prefixes have not yet been created by launching.
  The source copies are third-party repackaged releases of unverified integrity;
  no parent Proton prefix was copied. The LEGO source includes an uninstaller;
  do not execute it.
- [ ] Test the parent account's desktop and Steam shortcuts for the three
  imported games and shared SSD Platypus. They use parent-specific Proton
  prefixes; gameplay and the third-party builds' save isolation remain unverified.
- [ ] Investigate shared SSD installations for Platypus, Snufkin and Slay the
  Spire 2 only after checking full game copies, write requirements, shortcut
  identities and each child's save locations. Keep existing copies until
  saves and launches are verified.
- [ ] Clarify whether unapproved Steam games are merely visible or actually
  playable, then inspect each child's Steam Family role and parental controls.
- [ ] Ask for visual confirmation that the restored XFCE Whisker menu and
  terminal work in Romy's session.
- [ ] Confirm Num Lock is active at the Slick Greeter after a restart.
- [ ] Test individual games after removing old Intel-specific WineD3D overrides.
  Platypus, TUNIC and Guacamelee! have already played smoothly on the HP.

## Current decisions and observations

- The HP defaults to NVIDIA; its 128 GB system SSD and 500 GB HDD are separate.
- Romy's Platypus shortcut currently points to the SSD copy; the HDD original
  remains. A single timing run was approximately 70 seconds from SSD versus
  96 seconds from HDD, with substantial variation between startup stages.
- An SSD hardware swap and a RAM upgrade are optional, not currently urgent.
  The MacBook's SSD contains the original system and data; do not format or
  move it without a verified backup and a migration plan.
- Steam must be fully closed in the relevant account before editing its
  shortcut configuration. Preserve existing shortcut IDs and Proton prefixes
  when changing game paths, and verify progress rather than assuming it.
- Steam, Proton, runtimes, and compatibility data currently live per user on
  the HDD. Do not merge writable Steam libraries or prefixes: Wine prefix
  ownership and cross-account executable modification are security and
  reliability concerns. Valve's Linux runtime maintainers have described
  shared multi-user installations as unsupported:
  <https://github.com/ValveSoftware/steam-runtime/issues/434>.
