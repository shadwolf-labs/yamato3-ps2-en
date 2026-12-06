# Progress (game 3)

## 2026-12-05
**Finished**
- Project set up from game 2's tools; game 3's disc, archives (story in \DATAC) and program addresses found.
- Everything game 3 shares with game 2 (menus, battles, memory missions, pictures, title screen) gets game
  2's English automatically (1,575 messages) + 11 leftovers (script/en/menus3.json).
- Story chapters 1, 2 and the readable start of 3 translated (258 messages): nothing readable is left in
  Japanese (tools/todo.py: 0).
- Movie subtitles written for the 7 story movies (283 subtitles, script/movies.json) - not yet put on a disc.
- Test disc proof: test_j.iso jumping to chapter 1's first scene shows English dialogue
  (captures/m2/s_12.png: "Holy Leader: I am aware... So Grotas failed, the fool...").

**Learned**
- Our disc image is damaged: everything after the first 4 GiB is junk and the filler file is zeroed. Only
  29 of 255 story scenes are readable (docs/scenes.md); chapters 3 (most of it) to 11 can't be translated
  or tested, and the release patch must be made against the correct (Redump) image.
- KAME.INF is only 516 MB here; isopatch now reuses the space moved archives leave.
- 7 kanji cells game 2 used for English letters are real kanji in game 3 (dropped).

**Didn't work** - nothing outstanding.

**Next**
- Character name cards in scenes (e.g. 暗黒星団帝国・聖総統側近 サーダ, a picture) - game 2's "cards" method.
- Enable the movie-subtitle step for SCEN_L..R and test; opening staff credits; ending roll.
- Check game 3's battle voice tables against script/battlevoices.tsv.

**Only the user can decide / do**
- Review the movie lines marked "# ?" in tools/movies_src.py.
- GitHub repo name (proposed shadwolf-labs/yamato3-ps2-en), only at release.

## 2026-12-05 (later)
- The user supplied a good image (Redump match, CRC32 9D34D0EF); tools point at it, work/disc re-extracted
  (only DATAC03-11 changed). Rescan + catalogue of all 11 chapters running.
- Title chosen by the user: "Collapse of the Double Galaxies" (title screen + save-data message).
