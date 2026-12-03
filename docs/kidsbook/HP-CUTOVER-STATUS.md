# Kidsbook HP cutover status

Snapshot: 2026-12-03. Check current state before acting; this is a working
checklist, not authorization to modify the original MacBook before cutover.
See `REPLACEMENT.md` for the general replacement runbook.

## Remaining work

- [ ] Complete and verify the Space Mission transfer from the original
  `kidsbook:/opt/mission-espace`. The attempted copy at
  `/tmp/opencode/mission-espace-source` is incomplete. Prepare separate Oscar
  and Romy test copies for `daddy` without changing the children's saves.
- [ ] If useful for migration, investigate the direct Ethernet connection:
  the MacBook profile was inactive and the link previously negotiated at
  100 Mbit/s.
- [ ] Before cutover, verify backups and restoreability, children's data,
  accounts, game progress, applications, ScreenGuard and parental controls on
  the HP. Keep the original MacBook intact until the cutover decision.
- [ ] After cutover, review and integrate the HP into the normal Ansible pull,
  including whether and for which accounts to install terminal tools such as
  Starship. Avoid running replacement-specific configuration on the MacBook.
- [ ] Complete the in-progress transfer of LEGO Party, Nickelodeon All-Star
  Brawl 2 and Rivals of Aether II into shared SSD folders, verify copies, then
  configure and test separate child Steam shortcuts and Proton data. The
  source copies are third-party repackaged releases of unverified integrity;
  do not copy the parent's personal Proton prefix or installer extras.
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
