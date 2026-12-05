# Technical notes - game 3 (SLPS-25164)

Same BEC engine as games 1 and 2: read ../Game 1/NOTES.md for the formats and ../Game 2/NOTES.md for what
changed in game 2. Only what differs in game 3 is here.

## Disc (checked 2026-12-05)
- Our copy: `Uchuu Senkan Yamato - Nijuu Ginga no Houkai [NTSC-J] [SLPS-25164].iso`, 4,698,734,592 bytes
  (2,294,304 sectors), volume PS2_YAMATO_C. CRC 73FB3F79, MD5 0e618e7251940a5ba188fad4d51debf1,
  SHA-1 f573b5bf241c4ff116e7ddfabb0bc3b4aaad207c.
- **Does not match Redump.** Redump has one entry, "Uchuu Senkan Yamato - Nijuu Ginga no Houkai (Japan)"
  SLPS-25164, same size: CRC 9D34D0EF, MD5 3d78f403bdaaea0fc16fbcdfd5670392,
  SHA-1 6fdf46f2b946f215274862a6f512144b387aa8af (libretro copy of the Redump dat, 2026.11.14).
- **Our copy is damaged**, two ways:
  1. KAME.INF (filler, sectors 3400-255699) is all zeros; on a pressed disc it is random filler (game 2's is).
     Harmless for play (the program never reads it) but it changes the checksum.
  2. **Everything from sector 2,097,116 on (36 sectors before the 4 GiB mark) is garbage**: each archive
     there holds one 36-sector block repeated to its end. That is DATAC03 from its sector 2297 (scene
     c03_03_f on) and all of DATAC04-DATAC11 (chapters 4-11). The typical result of copying the image
     through a FAT32 drive or a 32-bit tool. Everything before that mark checks out (movies, voices, other
     archives; the shared archives are byte-identical to game 2's).
  A good image (Redump-matching) is needed for chapters 3-11 and for the release patch.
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
