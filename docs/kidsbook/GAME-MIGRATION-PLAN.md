# Kidsbook game migration and scoreboard plan

Snapshot: 2026-12-04; inspect current state before acting. This is a plan, not
permission to overwrite progress, remove installations or modify the MacBook.

## Capacity and priorities update (2026-12-06)

Update 2026-12-07 evening: With Steam stopped and parent approval, both
Guacamelee! 2 installations, prefixes, shader caches and manifests were copied
to their owners' SSD libraries, and the HDD manifests renamed out of Steam's
scan. HDD game data and backups remain. This works around the open Proton
DriverStore case-collision issue. Both Steam clients subsequently recognized
the game in their SSD libraries; launch and save continuity still need checking
in each child's session. SSD free space was approximately 20 GiB.

Update 2026-12-07: Steam moved Oscar's Overcooked! 2, TOEM, A Short Hike,
Alba, Dicey Dungeons and Boomerang Fu to his SSD library. Approximately 25 GiB
remained free. Game and prefix backups are in each child's
`~/steam-migration-backups/pre-move-20261207-150922/`; game launch and save
continuity still need checking. Steam canceled both children's Guacamelee! 2
moves with a conflicting `igd10iumd64.dll` in the destination Proton prefix.
Both remain registered on HDD; preserve the prefixes and backups while
investigating. The temporary 48-hour sleep inhibitor expires automatically or
on reboot.

The preference is to fit as many games as practical on the SSD and share game
files where safe, while retaining per-user saves and rollback copies. The SSD
had approximately 59 GiB free. Reserve space for system updates and normal
operation rather than filling it completely.

Oscar's Steam SSD library is registered and already contains TUNIC and Sayonara
Wild Hearts; preserve these existing installations. Overcooked! 2 is still in
his HDD Steam library. A separate HDD backup at
`/home/oscar/steam-migration-backups/Overcooked! 2` passed a checksum comparison
on 2026-12-04; recheck it if the source changes before moving. Romy's SSD
library is also registered in her Steam. An empty `/tmp/SteamLibrary` was
removed from Steam on 2026-12-06 and replaced by the permanent directory.
Checksum-verified HDD backups of Romy's Guacamelee! 2, Boomerang Fu, TUNIC,
Sonic Origins and Overcooked! 2 are in `/home/romy/steam-migration-backups/`.
Steam subsequently moved Romy's Overcooked! 2, Sonic Origins, TUNIC,
Boomerang Fu, Dicey Dungeons, Alba, TOEM and A Short Hike to her SSD library.
The last four were included unintentionally in the batch; HDD copies made from
their SSD installations passed checksum comparison. The original five backups
were made before the move. Checksum comparison of the four moved original
backups found only directory timestamp differences, not file differences.
Steam reported TUNIC as busy despite an installed SSD manifest; test its launch
before relying on it. Guacamelee! 2's move failed because
Steam could not overwrite a file in its destination Proton prefix; its manifest
and game directory remain on HDD. Investigate before retrying; do not overwrite
or remove either prefix. Steam moved some per-user Proton prefixes to the SSD
along with their games; they remain separate from Oscar's. Launch and save
continuity remain unverified. SSD free space after the move was about 37 GiB.

The children have matching Steam build IDs for several games including
Overcooked! 2, Guacamelee! 2, Dicey Dungeons, Boomerang Fu, Alba, TOEM and
A Short Hike. Matching build IDs alone do not prove identical files or safe
multi-user operation. Steam-managed games should remain in independently
owned libraries and be moved with Steam's Storage UI; do not replace them with
a shared writable library or unsupported links merely to deduplicate them.
Prioritize games both children play, balancing the benefit of individual SSD
copies against remaining capacity. Existing shared imported game copies are
the safe sharing model, with the original HDD trees retained.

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
  Oscar prefixes and Romy profiles. The approved experimental score-only sync
  combines entries across the populated profiles while leaving other fields
  alone; the initial run merged 39 distinct records. On 2026-12-07 the parent
  reported the shared scoreboard was confirmed in Oscar's session the previous
  day; cloud conflict behavior remains unverified.
- Sonic Origins is installed for daddy and Romy, about 8 GB per manifest;
  Overcooked! 2 is installed for both children, about 8 GB each. Measure load
  times and play frequency before selecting either for an individual SSD move.
  Steam's own Storage move is preferable to a shared writable Steam library.
  Steam manifest last-played timestamps identify Romy's Sonic Origins and
  Oscar's Overcooked! 2 as stronger candidates than the other accounts' copies.
  Separate private, user-owned SSD directories have been prepared at
  `/opt/kidsbook-games/steam-libraries/oscar` and
  `/opt/kidsbook-games/steam-libraries/romy` using the opt-in
  `steam_ssd_libraries` HP tag. Both are registered in their owners' Steam.
- Both children have Boomerang Fu, Dicey Dungeons, Guacamelee! 2, TOEM, Alba
  and A Short Hike. Their size alone does not establish an SSD benefit.
  Boomerang Fu supports local multiplayer and Steam Cloud; do not assume its
  persistent scoreboard can be shared without investigation.
  Oscar's Steam Cloud cache includes a JSON `save.data` containing character
  and hat unlocks and match totals, but no obvious persistent scoreboard.
  No equivalent cached save was found in Romy's Steam userdata.
- Each child has an HDD copy of Platypus (5.1 GiB), Snufkin (4.3 GiB) and
  Slay the Spire 2 (2.5 GiB). Investigate full copies and per-user progress
  before proposing an SSD transition. Both children's Snufkin and Slay the
  Spire 2 saves were found in separate Proton prefixes. Keep them isolated.
  Separate checksum-based dry runs found the children's Snufkin trees identical
  and their Slay the Spire 2 trees identical. This does not test either game
  after relocation or establish the performance benefit.
- Both games were copied to `/opt/kidsbook-games/snufkin` and
  `/opt/kidsbook-games/slaythespire` using the opt-in `story_games_ssd` HP tag.
  Oscar's and Romy's existing shortcuts now target those root-owned SSD copies;
  their IDs, Proton 8 mappings and individual prefixes remain in place. Dated
  shortcut backups and all HDD copies remain. Test each child's game and saves
  before considering cleanup. Re-running the opt-in tag copies from Oscar's HDD
  trees, so do not run it after updating the SSD copies independently.
- Mr. Rescue has separate `~/.local/share/love/mrrescue/highscores` files for
  all three users. They contain Lua tables of names and scores by level, not
  whole-game progress: Oscar has 14 level-one entries, Romy four, daddy none.
  The installed game's code displays the first ten scores per level and inserts
  new scores by rank. A family merge would need sorted, indexed lists, a safe
  parser and concurrent-write handling; no sync has been installed.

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

## Platypus scoreboard operation

The opt-in `platypus_scores` HP task installs a per-user service and a ten-minute
timer enabled for daddy, Oscar and Romy. User timers run only when the user
manager is running; score snapshots are exchanged through separately owned
directories under `/opt/kidsbook-games/scoreboards`. Each user edits only their
own profiles. The initial merge ran as each user and subsequent runs were
idempotent. Scores are additive: removing a score from one save alone will not
remove it from the shared snapshots. A game process check avoids ordinary
in-game updates, but cannot eliminate every start/sync race. Steam Cloud or
the game itself could overwrite or truncate merged scores.

Original profile backups are in each user's
`~/.local/state/kidsbook-platypus-sync/`; later backup names include prefix and
store IDs. To stop the timer for the current user, run
`systemctl --user disable --now platypus-score-sync.timer`; repeat for each
account. Re-running the opt-in Ansible tag enables it again. For diagnostics,
use `systemctl --user status platypus-score-sync.timer` and
`journalctl --user -u platypus-score-sync.service`.

## Performance

Platypus's Unity log identifies the NVIDIA 940MX with 2 GB VRAM. It was plugged
in during the inspection; GameMode was installed but inactive. Measure GPU
usage, clock, temperature, CPU, memory and frame times during a repeatable
stutter before changing system tuning. Compare a repeat run, reduced graphics,
and optionally a 30 FPS cap; an SSD improves I/O latency, not GPU capacity.
There is 8 GB RAM and no swap; observe memory pressure before proposing changes.
Do not assume the `powersave` governor alone proves CPU throttling.
