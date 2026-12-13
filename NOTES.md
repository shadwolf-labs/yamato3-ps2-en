# Technical notes - game 3 (SLPS-25164)

Same BEC engine as games 1 and 2: read ../Game 1/NOTES.md for the formats and ../Game 2/NOTES.md for what
changed in game 2. Only what differs in game 3 is here.

## Disc (checked 2026-12-05)
- **Image used (from 2026-12-05): `Uchuu Senkan Yamato - Nijuu Ginga no Houkai (Japan).iso`**, matches Redump
  "Uchuu Senkan Yamato - Nijuu Ginga no Houkai (Japan)" SLPS-25164: 4,698,734,592 bytes (2,294,304 sectors),
  volume PS2_YAMATO_C, CRC 9D34D0EF, MD5 3d78f403bdaaea0fc16fbcdfd5670392, SHA-1
  6fdf46f2b946f215274862a6f512144b387aa8af. The release patch is made against it.
- KAME.INF (filler, sectors 3400-255699, 516 MB) is all zeros on the real disc too (game 2's is random).
- The first copy we had (`... [NTSC-J] [SLPS-25164].iso`, CRC 73FB3F79, since removed by the user) was
  damaged: from sector 2,097,116 (36 sectors before 4 GiB) on, each archive held one 36-sector block repeated
  (DATAC03 from scene c03_03_f, DATAC04-11) - a FAT32 / 32-bit copy. Re-extracting from the good image
  changed exactly those files (DATAC03-11); everything else was identical. Old files: work/disc_damaged.
- 64 files. \MOVIE: SCEN_OPC (opening), SCEN_L-R. \VOICE: A01, E00-E03, F00, R01 (as game 2). \VOICE2:
  C01-C11, N02. \DATA: DATA00/01/02/11/20, DATAA01, DATAR01. \DATAC: DATAC01-11. KAME.INF 516 MB.

## Shared with game 2
- Byte-identical to game 2: DATA01 (battle files), DATA02, DATA11, DATAA01 (training), DATAR01
  (reinforcement cards), voice files A01, E00-E03, F00, R01. The font vrm/fonto00.fnt (DATA00 sector 6) is
  identical too: game 2's glyph table (tools/glyphs.tsv) and English letters (tools/enfont.json) apply.
- DATA00: 219 of 232 sub-files identical; changed: dat/hbattle, hbmedit, mload, msave, omake, sbattle,
  sceed, title3 (.dat), sound/title.*, vrm/arasucxx.vrm, vrm/omake300.vrm. DATA20: 81 of 3,419 changed.
- Both discs hold both title screens (title2.dat = game 2's, title3.dat = game 3's 二重銀河の崩壊); game 3
  boots to title3.dat (seen in PCSX2, captures/boot/c.png). scena.dat (scene player) is the same file and
  already lists the c scenes.

## Program (SLPS_251.64)
- Loads at $100000, file size 0x54FB36, memory size 0x55B800 (ends $65B800).
- File table at file offset 0x513110, 100-byte slots; archive number = slot: 0,1,2,11,20 = DATA00/01/02/11/20;
  75-85 = DATAC01-11 (74, 86, 87 = DATAC00/12/13: not on the disc); 90 = DATAR01; 91 = DATAA01
  (tools/game.py ARCH). It still lists game 2's DATAB/D and VOICE1 files (not on this disc).
- Voice slots: 25 F00, 26-29 E00-E03, 45-55 = VOICE2 C01-C11, 92 A01, 94 N02, 59 R01.

## Battle-menu lines with short tables (2026-12-12)
- The 7 lines games 1/2 never placed (formation lists, 補給 / 撤退と回収, the Wave-Motion Gun warning, unit labels
  3-5) have pointers in 1-6 word tables right before them, relative to the file's known bases: in spc01 +0x3cb3e0
  (fighter, fleet formations), +0x3ccec0, +0x402cc0 (base 0x372150), +0x414508/50c/510 (base 0x40e0a0; units 1-2
  at +0x414500/504, a 6th entry follows). tools/catalog.py lone_relative().
- In battle (stage:22 = spc01) the battle file sits at 0x7F5040; the Formation menu's message object is at
  $21DB50 = [0x1CD3C8 / list node, text address]. The game writes into the letter records while drawing (words 6-7
  = font cache place), so a memory copy of a message no longer matches the file byte for byte.

## Voices with no text on screen: narration subtitles (2026-12-13, game 1's fix ported)
- Voice start $17A300 (a0 file, a1 start sector, a2 sectors; busy -0x5258(gp)); the voice playing now: start
  sector at $64FC3C (gp-0x50B4), file at $64FC40 (watch with run.py watch:64fc3c:S:NAME; clip 0 has sector 0, so
  watch the file word for it).
- Who plays what (tools/narr_usage.py): F00 (file 25) = 13 clips: 0-10 the cast's messages (Extras > Voices,
  dat/omake.dat picks the clip with a variable), 11 game 2's title narration (title2.dat), 12 game 3's title
  narration (title3.dat: `63 00 19 0C`, the clip number in the command). N02 (file 94) = one clip per short scene
  (16: c01_01_s ...): music stings and one wordless laugh, no speech (two transcripts, one with vocal separation).
- tools/narrsubs.py shows English at the top (y 8) while F00 clips play: a text object from the pool ($14C7D0 gives
  a free slot, $19D954 zero-fills to free it), game 1's help-line template. The owner word (+0x130) is read by the
  drawing code ($109754) only for flags 4/8, so ours (flags 3) uses 0x1B87E8. Seen in PCSX2: title screen
  (captures/narr2/sheet.png), Extras voices (captures/narr5/sheet.png); battle radio test line still shown
  (captures/narr9/sheet.png).
- Dialogue logs: tools/logmap.py got game 1's second pass (unmatched runs of log pieces matched against all unused
  scene lines): 918 -> 1,144 of 1,238 pieces placed from the scene English (only additions: c02 2, c04 38, c05 25,
  c09 64, c11 24 rows). The pieces still unmatched are menu items or have their own English: no Japanese log row.
