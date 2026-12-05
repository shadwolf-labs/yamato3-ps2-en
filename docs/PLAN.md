# Plan (game 3) - same milestones as games 1 and 2

| # | Milestone | State |
|---|---|---|
| 0 | **A good disc image** (ours is damaged past the 4 GiB mark: NOTES.md "Disc") | needed from the user |
| 1 | Tools set up, disc read, font table, English letters in the font | done (font = game 2's) |
| 2 | First English scene on screen (proof) | to do |
| 3 | Whole script translated (story c01-c11, game 3's menus; shared text from game 2) | started (c01, c02) |
| 4 | Check scenes, menus, save list, log rows in PCSX2 | to do |
| 5 | Title screen: English subtitle + "Translation by shadwolf-labs" (title3.dat) | to do |
| 6 | Picture words: game 3's new captions, cards, recaps, extras | to do |
| 7 | Movie subtitles (8 movies: SCEN_OPC opening credits, SCEN_L-R) | transcripts started |
| 8 | Battle radio subtitles (program addresses to re-find) | to do |
| 9 | Voice check (VOICE2 C01-C11, N02), memory check | to do |
| 10 | User reviews (two scenes per viewing), fixes | to do |
| 11 | xdelta patch v1.0, GitHub release (ask first) | to do |

## Decisions needed from the user
1. **Disc image (blocker for chapters 3-11 and the release).** Our copy differs from Redump: the filler file
   is zeroed and everything after the first 4 GiB is junk (chapters 3-11's data). Needed: a copy matching
   Redump "Uchuu Senkan Yamato - Nijuu Ginga no Houkai (Japan)", 4,698,734,592 bytes, CRC32 9D34D0EF,
   MD5 3d78f403bdaaea0fc16fbcdfd5670392. If it comes from the same source, re-download it and copy it
   with a tool/drive that handles files over 4 GB (NTFS or exFAT, not FAT32). Put it in this folder; the
   old one stays untouched until you say otherwise.
2. **English title.** Recommend "Collapse of the Double Galaxy" (二重銀河の崩壊): already used for game 3's
   name in game 2's after-clearing title screen. Alternative: "The Double Galaxy's Collapse".
3. **KAME.INF filler space** for grown files, as approved for game 2. Assumed yes (same disc layout).
4. **Names new in game 3**: listed in docs/GLOSSARY.md as they are met (game 2's names carry over).
5. **Repo**: shadwolf-labs/yamato3-ps2-en (as games 1/2 naming); push only when you say so.
