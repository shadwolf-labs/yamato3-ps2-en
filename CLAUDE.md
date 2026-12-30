# Yamato PS2 (game 3) translation - project guide

English fan translation of the Japanese PS2 game *Uchuu Senkan Yamato: Nijuu Ginga no Houkai* (Bandai/BEC 2005,
SLPS-25164), third of the PS2 trilogy (an original story ending the Dark Nebula Empire arc of game 2: the double galaxy, the Holy Leader, Sada). Translation only, not a port: it stays a PS2
game, released as an xdelta patch. Done exactly the way games 1 and 2 were (../Game 1, ../Game 2: read their
CLAUDE.md, NOTES.md and docs/ for every rule and method; don't edit those folders). Game 2 is the closest model:
its tools were copied here and its NOTES.md lists what changed from game 1.

## The user
- Not a programmer. Plain English, explain any jargon. Short reports; say clearly what you need from them.
- Decisions: the options, what each means for the game, and a recommendation with reasons.
- When they must do something: one step at a time, wait for them to confirm.
- Never claim something works without proof (screenshots, test runs, memory checks); say what is a guess.
- Ask before anything that can't be undone (deleting, pushing to GitHub, publishing).

## Ground rules
- Never modify, move or rename the .iso. Work on copies; every test disc is a new file (reuse test_j.iso).
- Only translation-related changes. Must work on a real PS2 (burned disc and usual loaders): no
  emulator-only tricks; respect PS2 memory, timing and disc-reading limits.
- Wording: Star Blazers dub where a scene matches; Dessler; "Cosmo DNA"; "Only N days remain"; names and terms
  from docs/GLOSSARY.md (start: game 2's glossary). Subtitle all speech, not songs; no theme-song title card.
  Don't move subtitles; black box behind ours if they overlap the game's captions.
- "Translation by shadwolf-labs" on the title screen. Reviews: at most two scenes per viewing, a group's pending
  fixes reviewed together, jumps/states for each scene, feedback in REVIEW_LOG.md.
- PCSX2 automation stays invisible: hidden desktop "yamato3_capture", screenshots of the emulator window only,
  never take focus. Use only the private copy in captures\pcsx2 (PINE port 28127). Never touch
  D:\pcsx2-v2.0.2-windows-x64-Qt, the user's PCSX2 settings in Documents, games 1/2's PCSX2 copies, nor the
  Headhunter or PS1 project folders (copy, don't edit).
- Git: user shadwolf-labs, 344594856+shadwolf-labs@users.noreply.github.com. Commit after each working step.
  Never commit game data or anything extracted from it (work/, extracted/, captures/, out/, test discs, xlsx).
- Release: xdelta patch against the Redump image, repo name to confirm with the user
  (proposed shadwolf-labs/yamato3-ps2-en), v1.0.

## Every task
- At the end of every task, update docs/progress.md (finished, learned, didn't work, next step) without being asked.
- Working unattended: don't stop to ask. Take the option most consistent with docs/PLAN.md, the user's
  decisions (games 1 and 2's carry over unless they say otherwise) and their DECISIONS.md, log it in
  docs/DECISIONS.md with how to reverse it, note anything only the user can decide in docs/progress.md,
  and move on (work around a blocker or switch to another task rather than halting).

## Folder layout
- `NOTES.md` technical findings (formats, addresses: game 3's differ from games 1/2). Read first.
  `docs/PLAN.md` milestones + open decisions; `docs/progress.md`; `docs/DECISIONS.md`; `docs/GLOSSARY.md`;
  `REVIEW_LOG.md`.
- `tools/` our tools (Python 3), copied from game 2. `tools/game.py` names this game's disc, archive numbers
  and folders (story archives are in \DATAC). `tools/ps2/` game-independent PS2 tools, `tools/capture/` hidden
  desktop, `tools/re/` Ghidra scripts, `tools/from_ps1/` PS1 tools kept for reference/reuse.
  Key: `tools/run.py` scripted invisible PCSX2 runs; `tools/textscan.py` all messages; `tools/glyphmap.py` font table.
- Not in git: `work/` (disc files, audio, memory dumps), `captures/` (PCSX2 copy, screenshots, states), `out/`
  (Ghidra), `devtools/` (use game 1's copy: ../Game 1/devtools), test discs.
- Python: `python -X utf8 -I tools/X.py`; tools that need Pillow or numpy run without `-I`.

## Release patches: keep the game's own data out (rule from the user, 2026-12-24)
**Why:** the old `tools/vcdiff.py` / `tools/release.py` only recognised unchanged data at the same offset or in whole
2048-byte sectors. When a file inside a packed archive changes size, everything after it shifts by a few bytes, nothing
lines up any more, and the patch carries the rest of the archive. Battle Orchestra's patch was 212 MB for 4.6 MB of
real changes. That hands out the game's original data, so it must not be released.

- **Make every release patch with `tools/smallpatch.py`** (Python 3 + numpy; its header explains it), not with the old
  matching in vcdiff.py / release.py. If release.py is used for the README and checksums, make it call smallpatch.py.
  `python -X utf8 tools/smallpatch.py make ORIGINAL TRANSLATED PATCH`
- **It needs the xdelta3 program to make the smallest patch** (on the PATH, or `xdelta3.exe` next to smallpatch.py). Without
  it the built-in search is used: also correct, but on some discs far bigger (Yamato PS2 game 1: one file 53 MB instead
  of 4 MB). Version 3.0.11 (github.com/jmacd/xdelta-gpl) was put in tools/ on 2026-12-24 with the user's OK. Never commit
  xdelta3.exe to the repo (it is listed in .git/info/exclude).
- It rebuilds the disc from the patch, compares it, and lists which disc files the new bytes are in. **Read that list.**
  Release only if it says YES, there is no WARNING, and the size makes sense for what was translated.
- **Never re-encode a movie** or put movie data in a patch. English over a movie is drawn by the game while the original
  movie plays; the movie files stay byte-identical. If that isn't possible, stop and ask the user.
- If a patch is much bigger than the text and pictures that changed, find out why before releasing. (Repacking an
  archive: keep every unchanged file's packed bytes exactly as they were.)
- Also apply the finished patch once with Delta Patcher to a copy of the original image and compare the checksum.
- If this game's patch is in `Downloads\claude\Small patches\` (`plan.json` or `plan2.json`): the file on GitHub was replaced on 2026-12-24 with
  a small one of the same name and version (the translated disc and its checksums did not change). The bigger patch
  in this game's own release folder is out of date: don't upload it.
- READMEs on GitHub were edited directly on 2026-12-24 (an "Also known as" line): `git pull` before the next push.
