# Kidsbook game migration and scoreboard plan

Snapshot: 2026-12-04; inspect current state before acting. This is a plan, not
permission to overwrite progress, remove installations or modify the MacBook.

## Findings and priorities

- Platypus, LEGO Party!, Nickelodeon All-Star Brawl 2 and Rivals of Aether II
  have shared copies on the SSD. The parent reported fast loading and smooth
  Platypus gameplay at reduced settings, with occasional stutters.
- Romy's Platypus shortcut uses the SSD copy. Oscar's desktop shortcut
  3332188988 was switched to the SSD after a checksum-based dry-run comparison
  found his HDD game tree identical; its ID, Proton Experimental mapping and
  prefix were preserved. A dated shortcut backup and the HDD copy remain.
  Oscar's other Steam userdata account has a separate HDD shortcut. Test Oscar's
  main shortcut and save continuity in his graphical session before cleanup.
- Platypus save JSON stores `HighScores` alongside unlocks in profile files.
  Existing scores were found in all three users' prefixes, including multiple
  Oscar prefixes and Romy profiles. Do not share entire save directories,
  merge files or assume that a Steam account's profile is interchangeable.
  A read-only in-memory JSON round trip recovered 39 distinct score records;
  that does not verify game acceptance, retention rules or cloud behavior.
  First test any score-only approach on backed-up disposable copies, establish
  game and cloud behavior, and handle simultaneous users and rollback. A
  manually maintained scoreboard or built-in multiplayer is safer meanwhile.
- Sonic Origins is installed for daddy and Romy, about 8 GB per manifest;
  Overcooked! 2 is installed for both children, about 8 GB each. Measure load
  times and play frequency before selecting either for an individual SSD move.
  Steam's own Storage move is preferable to a shared writable Steam library.
- Both children have Boomerang Fu, Dicey Dungeons, Guacamelee! 2, TOEM, Alba
  and A Short Hike. Their size alone does not establish an SSD benefit.
  Boomerang Fu supports local multiplayer and Steam Cloud; do not assume its
  persistent scoreboard can be shared without investigation.
- Each child has an HDD copy of Platypus (5.1 GiB), Snufkin (4.3 GiB) and
  Slay the Spire 2 (2.5 GiB). Investigate full copies and per-user progress
  before proposing an SSD transition. Both children's Snufkin and Slay the
  Spire 2 saves were found in separate Proton prefixes. Keep them isolated.
- Mr. Rescue has a local highscores file in daddy's account; investigate whether
  it contains names and whether sharing is safe before proposing changes.

## Execution safeguards

Use Steam's Storage UI for individually owned Steam installs where possible.
For imported games, compare full copies and write requirements, ensure the
shared executable is not user-writable, back up shortcut and save data, and
preserve shortcut IDs and separately owned Proton prefixes. Test each user's
launch and save continuity before considering any cleanup. Steam must be
closed for offline shortcut edits. Verify backups can be restored; never delete
the only copy. Check available SSD space with headroom before any copy.
Shared writable Steam libraries and Proton prefixes are not a supported
multi-user design; see https://github.com/ValveSoftware/steam-runtime/issues/434.

## Performance

Platypus's Unity log identifies the NVIDIA 940MX with 2 GB VRAM. It was plugged
in during the inspection; GameMode was installed but inactive. Measure GPU
usage, clock, temperature, CPU, memory and frame times during a repeatable
stutter before changing system tuning. Compare a repeat run, reduced graphics,
and optionally a 30 FPS cap; an SSD improves I/O latency, not GPU capacity.
There is 8 GB RAM and no swap; observe memory pressure before proposing changes.
Do not assume the `powersave` governor alone proves CPU throttling.
