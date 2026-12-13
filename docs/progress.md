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
- Rescan with the good image: 2,388 new story messages (c03-c11). English font cells re-chosen from cells
  no game 3 text uses (41 of game 2's cells are real kanji in chapters 4-11); tools/enfont_check.py: 0.
- Whole story translated by six helpers (c03-c11), fit 0 problems, todo 0 (4,641 English messages on disc).
  Reused game 2 lines that didn't suit game 3 (Sada saying "sir") overridden in script/en/zz_game3_fixes.json.
- Story captions for game 3 (trp_c01a/b, c02a crater card with underline, c09a, c11a/b) in tools/trpcaps.py;
  picture sweep (tools/sweep.py, work/sweep3) found no other Japanese in game 3's own pictures (logo,
  credit labels and copyright kept as in game 2).
- Proof: captures/m3 (Sada's caption and dialogue in English), captures/m4/t_04.png (title screen
  "Collapse of the Double Galaxies", "Translation by shadwolf-labs").

**Next**: movie subtitles on disc (SCEN_L-R) and the opening's staff credits (SCEN_OPC, game 2's credits
method); battle voice tables; then the first review (two scenes) for the user.
- Movie subtitles on (build step moviesubs): 285 subtitles for SCEN_L-R; seen in PCSX2 on SCEN_L
  (captures/m5/sheet.png, test disc with YM_MOVIESWAP=SCEN_L YM_SUBTEST=SCEN_L=SCEN_OPC; the swap now
  replaces game 3's opening, movie 13). Three over-long lines split.
  Next: the opening's burned-in staff credits (SCEN_OPC; game 2's script/credits.json method), check the
  other movies' subtitles the same way, battle voice tables, first user review.
- Review 1 launched for the user in the private PCSX2 copy, visible, sound ON (inis/PCSX2.ini OutputMuted = false):
  set it back to true before the next automated run.
- User review 1: "The whole intro has tons of untranslated japanese text" = the opening's burned-in staff
  crawl. Done: script/credits.json SCEN_OPC (game 2's English blocks; game 3's crawl measured: 3.828 px a
  frame, 22 px later than game 2's in the stitched crawl, same staff, title "Collapse of the Double
  Galaxies"); moviesubs credit_items uses OPENING. Seen in PCSX2: captures/m6/sheet.png.
- User asked for controller play: Pad1 now has SDL-0 bindings next to the keyboard ones, SDL input on, sound on
  (backup without them: captures/pcsx2/inis/PCSX2.ini.keyboard_only). Before the next automated run: restore
  that backup (muted, keyboard only) so a connected pad cannot interfere.
- Review 1 (c01_00_h + opening credits): "All looked great!". test_j.iso now jumps to 363 (c01_01_s) for a
  later review; the user paused reviews for now.
- Known-left items 3-5 (user: "do please"):
  - 126 unplaced messages = the same 7 battle-menu lines in each of the 18 battle files that games 1/2 could
    not place either (formation names, supply/retreat, "can't use the Wave-Motion Gun", unit 3-5 labels);
    probably never shown: watch for them in the playthrough.
  - Ending rolls: SCEN_Q and SCEN_R end with the full Japanese cast/staff roll (game 2's SCEN_K with game 3's
    cast). Done like game 2: tools/roll_gen.py -> script/credits.json SCEN_Q/SCEN_R (198 lines each; Q 1.760
    px/frame, R 1.7562; stops measured from the motion). Checked offline (work/frames/roll_check.png) and in
    PCSX2 (captures/m7/sheet.png: English only). Readings to confirm: Yumi Nakatani (Sada), Kosei Tomita
    (Sargrass), Shoichi Kitazono (special thanks).
  - Subtitle block now 157 KB (memory check still to do).
  - Battle radio subtitles (item 3): game 3's battle voice files E00-E03 and dat/sbattle.dat (voice tables)
    are byte-identical to game 2's, so all 930 rows of script/battlevoices.tsv apply unchanged. Checked in
    PCSX2 on a stage:22 jump disc (captures/m9): hooks patched at $17A464/$17A54C/$173B00, a voice clip
    starts at the first comm report, the test line shows in the help line and the help text comes back.
    (As in game 2, a real order/chatter clip with its own subtitle not yet seen: needs a played battle.)
  - Battle jump recipe (jump.py stage:N): Start, Start (movie), Start, Start (skip-all menu), Circle x3
    (Organize Fleet, proposal), Cross (leave save), Circle x2 -> battle; comm reports close with Cross.
  - All battle menus/help lines/comm reports seen were in English.
- Next: watch chapters 2-11 in the emulator (review discs), dialogue-log rows, memory check, uncertain
  movie lines for the user's ear, then the release patch (repo name to confirm with the user).

## 2026-12-06
User: "attack 3-5. Also scan all graphics in the game looking for any additional japanese text". Read as: the
remaining items I can do alone (memory check, uncertain movie lines, dialogue-log rows, release patch prepared
locally) plus a full picture and movie scan (docs/DECISIONS.md 9-10).
- **Picture scan, whole game**: the first sweep (work/sweep3) had missed 273 game-3-only files (13 changed
  uen/ pictures and ~260 scene .pac). Swept now (work/sweep3b). Every picture file game 2's tools translate
  was checked against game 3's build output: 6 came out unchanged. Found and fixed:
  - "To be continued" (tuzuku00), ATTACK/DEFENSE (doiefe): entries named game 2 scenes -> game 3 entries.
  - Game Over glow line, ground-combat Game Over line, ground-combat HUD (OPTIONS/Covering/NEXT): game 2
    fixed these after game 3's tools were copied -> ported (goglow.py, hgameove.tsv, hmenu_go.tsv).
  - Two new ground-combat floor maps (hmm06_0 EDF Headquarters, hmm04_1 weapons factory): English drawn
    (preview work/hmm3_prev_maps.png).
  - Left as decided in game 2: sound-effect lettering, the logo, area cards already bilingual; 空 in a face
    animation sheet (c01_03_h.pac) looks like an empty-cell marker (guess).
  - Seen in PCSX2: not yet. The map scenes (jump 375, 500) show black when jumped to (as in game 2) and the
    chapter-3 end (402) loops before "To be continued" shows: to watch in a normal playthrough.
- **Movie scan**: a frame every 3 s of all 8 movies (work/msheets): no burned-in Japanese besides the opening
  and ending credits (covered) and the logo.
- **Memory check: passes.** Start-up code (SetupThread a2 = 1 MB stack at the top, SetupHeap size -1): limit
  $1F00000. The game's heap end (sbrk pointer $64428C) reads $1E26000 at boot, during the opening movie, a
  battle (stage:22) and a ground-combat scene (jump 500): allocated once, never grows. 872 KB free (original
  game: ~$1E00000, as game 2). Our block $65B840-$681C00 (157 KB).
- **Dialogue history**: 3 blocks ran past the right edge (c07 Kazan's sentence, c09 the bomb, c11 Sasha's
  plan): those 10 lines shortened (also the dialogue box text; fit 0 problems). Now 0 past the edge, 41 rows
  squeezed to 75-80% width (game 2 accepted 25). Seen in PCSX2: the history screen in English (captures/log2).
- **By-ear pack** for the user: work/listen/ (14 clips + README.md), the movie lines marked "# ?".
- **Release**: not prepared yet (after the user's review; games 1/2 have no PS2 patch tool yet; the PS1
  tools/release.py + vcdiff.py in ../../Yamato PSX/Game 2 are the model, to be adapted for 2048-byte ISO
  sectors and a 4.7 GB image).

**Next**: review discs for chapters 2-11 (two scenes at a time); in a playthrough watch for "To be
continued", the two ground-combat maps and the 7 unplaced battle-menu lines; user's by-ear answers; release.

## 2026-12-06 (later)
- User asked for the by-ear movie lines "the same way as game 1": tools/earreview.py (game 1's page maker)
  now lists game 3's 14 doubtful movie lines with plain-English questions; run it to make work/review/
  (index.html + the 7 movies as .mp4 with sound; each card plays just its moment with our English subtitles,
  can switch to the computer's Japanese, answers + "Copy my answers"). Battle clips: none (game 3's battle
  voices are byte-identical to game 2's). Page built, 14 cards; mp4 picture and sound lengths match.
- Spotted while writing the questions: SCEN_L 1:26 our "400,000 light-years" vs the computer's 400万 (4 million);
  SCEN_P 2:49 the computer heard お母さん where we wrote "one man". Both are now questions on the page.
- **Next**: the user's answers from the page -> fix tools/movies_src.py, rebuild; then reviews / release.
- **User's ear answers (2026-12-06)**: 11 of 14 right as written (incl. "400,000 light-years", "one man").
  Changed in tools/movies_src.py -> script/movies.json (283 subtitles): SCEN_M 0:37 second "It can't be...
  the Earth!?" removed (not said); SCEN_Q 6:01 "Sasha..." -> "Sasha... look." (Sanada, 見よ); SCEN_R 4:00
  "Wh-what is happening?" removed (not said); SCEN_R 3:30-3:33 only sound effects (no subtitle needed).
  All "# ?" marks cleared. test_j.iso rebuilt (--jump 363, build OK); new subtitles not yet seen on screen.
  work/listen/ (the old by-ear pack) is superseded by work/review/.
- Cast readings Yumi Nakatani (Sada), Kosei Tomita (Sargrass), Shoichi Kitazono confirmed by the user (no change on disc).
- **Next**: story reviews chapters 2-11 (Review 2 disc ready: test_j.iso, scene 363), then the release patch.

## 2026-12-06 (second-opinion picture scan, countdowns)
- **Full picture sweep** (user: "as thorough as possible"): tools/sweep.py over EVERY picture file after our
  build (work/sweep_full: 1,894 textures from 1,165 files, 40 pages; the earlier game 3 sweeps only drew
  files that differ from game 2) + the 26 movie still sheets, checked by five fresh helpers (2x zoom tiles).
  Results: no new Japanese to translate. Found and already known/kept (game 2 decision 20): 3D scenery
  (大酒 sake, 第一 安全 / 南部重工業 signs, Okita's 沖田十三 plaque), ヤマト logos, title screen's unused 総設定 /
  原作 and the copyright line, drawn sound effects (doiefe0h), area cards with the game's own English, 空 in a
  face sheet. Checked by me: the tutorial pages' leftover ます。/（混在） pieces lie outside the areas the scenes
  draw (tutopages preview: English only; same files as game 2); the carry-over sheet's 12開始 / 終了白兵戦
  pieces are not drawn by mload/msave/prevdata (sprite lists: only Start/End/Melee/Title/Place areas).
  Movies: only the credits (covered) and the logo.
  Not readable on the sheets (~80 textures shown as noise: wrong-format readings; mostly 3D scenery, menus
  and engu cards identical to game 2's, where a second 8-bit pass was done): the in-game playthrough remains
  the final check.
- **Countdowns** (user rule, DECISIONS 11): the 3 movie countdowns now one number per subtitle (297
  subtitles); checked with the subtitle renderer (each number alone, Warp! after). test_j.iso rebuilt
  (--jump 363). Not yet seen in PCSX2.
  Story dialogue c09_26_s (Shear lock released... 10... 9... 8... 7... / 6... 5... 4... / 3... 2...): the
  Japanese boxes hold the numbers together and the box types letter by letter, so numbers pile up in the box.
  User: keep as is (DECISIONS 12). Games 1 and 2 have grouped countdowns too (game 1 SCEN_A, a13_04_h
  boxes; game 2 REM_12, SCEN_H): not edited here (their folders).

## 2026-12-06 (release v1.0)
- User: "make the release patch and commit to github" (README must not say the playthrough review is
  unfinished). tools/release.py (PS2 version of the PS1 tool, tools/vcdiff.py copied): release disc built into
  test_j.iso (no jump), patch work/release/"... [English v1.0].xdelta" 99.5 MB (143,394 windows, 47,780 changed,
  45,130 from moved places). Checks: our applier reproduces the disc; Delta Patcher (real GUI, copy on D:)
  gives the identical image (MD5 5c594b90ef197ed5f66a9e704a5c62f5); isocheck OK; PCSX2 boots it: opening with
  English credits, English title, New Game -> SCEN_L with English subtitles (captures/rel).
- Patched image: CRC32 DEED9C1E, SHA-1 fae0518ceff333e4cd1d273d1995ea7348857490.
- test_j.iso is now the release disc (Review 2's jump disc: rebuild with --jump 363 when wanted).
- PCSX2 settings: muted keyboard-only for the run, then the user's controller + sound settings restored.
- **Published** (user's request): github.com/shadwolf-labs/yamato3-ps2-en, branch main (local master pushes there), release v1.0 with the patch (GitHub file name Uchuu.Senkan.Yamato.-.Nijuu.Ginga.no.Houkai.Japan.English.v1.0.xdelta, download checked identical) + README.txt.

## 2026-12-06 (speech coverage check, cleanup)
- User asked whether a check that all movie speech is subtitled was ever recorded: it was not (the subtitles
  came from one Whisper large-v3 pass + the user's ear review of 14 doubtful lines). Done now:
  tools/speechcheck.py compares two independent transcripts (work/audio/v3 large-v3; work/audio/v2check
  large-v2 + Silero VAD, new) with script/movies.json and lists speech not under a subtitle.
- **Found a real gap in SCEN_R**: 5:20-6:00 the first transcript broke down (it printed counting numbers), so
  6 lines were never subtitled: 331.9 サーシアはどうなったんだ? / 338.6 ワープアウト反応! / 340.4 あれは...あれは... /
  347.0 ゆきかぜ... / 349.2 ゆきかぜだ! / 354.4 サーシア... ; also 139.2 いたぞ! こっちだ! (both transcripts hear it).
  Drafts: "What happened to Sasha?" / "Warp-out reading!" / "That's... that's..." / "The Yukikaze..." /
  "It's the Yukikaze!" / "Sasha..." / "There! Over here!". NOT yet in tools/movies_src.py (waiting for the user:
  adding them means a rebuild and a v1.1 patch). 5:08-5:31 may hold speech neither model caught: listen.
- Everything else flagged was checked by reading: the first transcript's inventions over music/credits ("ご視聴
  ありがとうございました" etc.), screams/laughs with no words, the opening's theme song (not subtitled, rule), the
  two lines the user already said are not spoken (SCEN_M 0:37, SCEN_R 4:00), and partly covered segments
  whose words are in a neighbouring subtitle. Other movies (L, M, N, O, P, Q): nothing missing found.
- Not done: a per-clip re-transcription of the flagged moments (stopped: the PC ran low on memory while a
  game 1 session was using the graphics card at the same time; one of my stop commands also cut short a
  run, redone).
- Cleanup (user approved): deleted work/disc_damaged, the large work/frames intermediates (.m2v, .raw,
  opc_band.npy; the roll measurement results kept), work/sweep3, sweep3b, sweep_all, listen, msubprev, one-off
  scripts and __pycache__. work 14 GB -> 6.5 GB. work/codematch.py moved to tools/re (cited in comments).
- **Next**: user decides on the 7 SCEN_R lines (ear check of 2:19 and 5:08-6:00 recommended), then
  movies_src.py -> rebuild -> PCSX2 check -> v1.1 patch (ask before publishing).
- Ear review round 2 page made (user: "yes"): tools/earreview.py now builds round 2 (4 cards, SCEN_R 2:13-2:23,
  5:00-5:33, 5:29-5:46, 5:44-6:08) with the 7 draft lines shown as "(draft)" subtitles and the second transcript
  as the computer's Japanese; round 1's list kept as MOVIES_ROUND1. Waiting for the user's answers.
- **Ear round 2 answered and applied**: SCEN_R gets 10 subtitles (307 in all): 2:19 "There! Over here!";
  5:30 "The Yukikaze?" / "What happened to Sasha?"; "Warp-out reading!"; "That's... that's..."; "The Yukikaze...";
  "It's the Yukikaze!"; Sasha "Father..." (お父様, the user heard a line there); Mamoru "Sasha..."; crew "Yeah!
  It's Sasha!". Words and times from per-clip transcripts of 5:25-5:36 and 5:46-5:58 (both models agree).
  tools/speechcheck.py now: nothing missing in SCEN_R. Seen in PCSX2 (test disc with YM_MOVIESWAP=SCEN_R
  YM_SUBTEST=SCEN_R=SCEN_OPC): every new line on screen at its moment, on the speaker (captures/m10).
  Note: run.py names shots NAME_00..NAME_99 then NAME_100: sort with `sort -V` before making a sheet.
- **v1.1 built locally** (not published): tools/release.py v1.1 -> work/release/"... [English v1.1].xdelta" 99.5 MB,
  checked by applying it to the Redump image; patched disc CRC32 B06E4955, MD5 6f47153d84805e32f2539f09bc935884,
  SHA-1 d4e87938167972bb96ef2405a30325718b8dfe4c (built twice, identical). PCSX2 boot: English credits, title
  screen (captures/rel11). test_j.iso is now the v1.1 release disc. README.md says 1.1 with a history line.
  Next: the user's OK to push to GitHub and publish release v1.1 (patch + README.txt), as v1.0 was.
- **v1.1 published** (user: "go ahead and push it in as v1.1"): master pushed to main; GitHub release v1.1 (Latest)
  with Uchuu.Senkan.Yamato.-.Nijuu.Ginga.no.Houkai.Japan.English.v1.1.xdelta + README.txt; download checked identical
  (MD5 of the patch b5f7eba91372abe5022080662907c992). v1.0 stays listed as the older release.
  Still open (unchanged): story reviews of chapters 2-11 in a playthrough; "To be continued", the two
  ground-combat maps and the 7 unplaced battle-menu lines to watch for in play.
- Cleanup 2 (user: "clean up and delete anything that's unneeded"): deleted the v1.0 patch copy (on GitHub),
  work/review (earreview.py remakes it), work/build (remade by every build), scan outputs work/msheets,
  sweep_full, sweep_fix, trp (sweep.py remakes them; findings are in this file), map previews, leftover frame
  pictures (kept q_align/q_lines/q_lines_new/q_rollimg that roll_gen.py reads), one-off lists, Whisper logs,
  __pycache__, temporary files. work 6.6 GB -> 4.9 GB (mostly work/disc, needed). Kept: test_j.iso (v1.1 disc,
  the reusable test disc), captures (proof screenshots + PCSX2 copy). Build (--files-only), todo.py and
  speechcheck.py run fine afterwards. Committed locally; not pushed (GitHub has the release state).

## 2026-12-10 (cleanup 3)
- User: "delete any and all wip files that are no longer needed". Deleted: work/audio/movies (the 8 movies'
  extracted sound, 397 MB; tools/movie_audio.py remakes it, earreview.py needs it), work/release (v1.1 patch +
  README.txt, on GitHub and checked identical; tools/release.py remakes it), the 221 single frames in
  captures/m10 (sheet_a/sheet_b kept), single frames in captures/g375, g402, g500 (sheet.png kept), and three
  loose preview pictures in captures/ (kuria_sub, omake300_diff, prevdata). work + captures 5.3 GB -> 4.7 GB.
- Kept on purpose: work/disc (needed by every build), work/audio/v3 + v2check (speechcheck.py), work/frames
  (roll_gen.py), work's catalog/message tables, test_j.iso (the reusable test disc, v1.1), the proof
  screenshots the docs cite, captures/pcsx2 (the private emulator copy), the Redump .iso.

## 2026-12-12 (fighter formation menu, issue/ screenshot)
- User's screenshot (issue/): battle Formation list ウィング隊形... still Japanese = one of the 7 "unplaced"
  battle-menu lines. First fix (English over the Japanese, same size) worked on screen, but the user asked for real
  solutions for all of them: memory dump with the menu open -> the pointers are in tiny tables before the messages
  (NOTES.md "Battle-menu lines with short tables"). tools/catalog.py lone_relative(); catalogue regenerated (43 min):
  0 messages without a pointer, only those 7 lines x 18 battle files changed. All get full English now.
- Seen in PCSX2 (test_j.iso --jump stage:22, captures/fm2/g_sheet.png): Formation list Wing / Multi / Tandem / Solid;
  the menu's text pointer reads the appended English (0x10F7540), not the old place.
- Not yet seen on screen: fleet formations (Wedge/Wall/Line/Hexagon), Resupply / Recover, the Wave-Motion Gun
  warning, Unit 3-5 (need other battle situations).
- test_j.iso is now a battle jump disc (stage:22), not the v1.1 release disc.
- **Next**: these are fixes since v1.1: a v1.2 patch when the user wants (ask before publishing). Games 1/2 have the
  same 7 lines untranslated; the same catalog.py change would fix them (their folders: only if the user asks).
- Alignment with games 1-3 (user's list): "Resupply / Retreat & Recall"; "The Wave-Motion Gun can't be used / in
  the current formation."; game 1's short-label spaces (HARD_SHORT, {_}, "{_}Flagship{_}") ported, for all 18
  battle files (spa/spb/spc/spd). Seen in PCSX2 (test_j.iso --jump stage:22): Comm Report From line
  'Unit 1 Flagship "Yamato"' with spaces (captures/fm3/r_24.png); Formation menu Wing / Multi / Tandem / Solid,
  help lines in English (captures/fm3/i_sheet.png).
- Watch: "Retreat & Recall" is wider than 撤退と回収 (147 vs 90 px; build report "menu text wider"); its menu
  (probably a carrier-plane command) isn't reachable in stage 22: not yet seen whether it fits its box.
  The Wave-Motion Gun warning not seen either. Not published (user: wait).
- User: "Retreat & Recall" -> "Recall" (overflow risk). 55 px, inside the Japanese line's 90 px; the build's
  "menu text wider" count is back to its earlier 12,758 (no battle-menu line on that list). test_j.iso rebuilt
  (--jump stage:22). Its menu still not seen on screen.

## 2026-12-12 (release v1.2)
- User: "publish the version revision to github". tools/release.py v1.2: patch 100.5 MB, checked by applying it to
  the Redump image; patched disc CRC32 9023EA4B, MD5 7904cd7bbbe7601f54d066c93aaf7059, SHA-1
  f237e47445b8e1321f794e6eba641fd167037d29. PCSX2 boot: English credits, title screen, menu (captures/rel12).
  README.md 1.2 + history line. test_j.iso is now the v1.2 release disc.
- **Published**: master pushed to main; GitHub release v1.2 (Latest) with the .xdelta (MD5 34a82f0d7fb21724e25ce2262470494c, download checked identical) + README.txt. v1.0/v1.1 stay listed.

## 2026-12-12 (cleanup 4)
- User: "clean up any old unused files". Deleted: work/build (remade by every build), work/release (v1.2 patch +
  README.txt, on GitHub and checked identical; tools/release.py remakes it), captures/fm (the first in-place trial
  and its 32 MB memory dump, superseded), single frames in captures/fm2, fm3, rel12 (the sheets and r_24.png the docs
  cite kept), save states 05-09 (made on discs since rebuilt), __pycache__. work + captures 6.3 GB -> 4.6 GB.
  todo.py runs (0 untranslated). Kept: work/disc, catalog/message tables, audio, frames, test_j.iso (v1.2 disc),
  the PCSX2 copy, issue/ (the user's screenshot, not in git).

## 2026-12-12 (series title on the title screen)
- User asked why game 3's title screen lacks the English "SPACE BATTLESHIP YAMATO" games 1/2 have: game 2 added it
  on 12-08 (its 1.1), after game 3's tools were copied (12-05), so it never came across. Ported game 2's SERIES
  block to tools/title2.py (DECISIONS 15). Seen in PCSX2 (test_j.iso, normal build): line above the ヤマト logo,
  copyright line unchanged (captures/t13/d.png).
- Learned: check game 2's later changes (after 12-05) for anything else not carried over.
- Next: a v1.3 patch when the user wants (ask before publishing). test_j.iso is a normal (no jump) build with this.
- Checked game 2's other changes since 12-05: the battle-menu work is already here; its 7 battle radio lines of
  12-07 were not -> ported (DECISIONS 16; battlesubs 904 -> 911 lines, build OK). Not seen on screen (need those
  battle moments: a mine hit, a fighter launch). Nothing else outstanding.

## 2026-12-12 (release v1.3)
- User: "Yes 1.3, push to github". tools/release.py 1.3: patch 100.5 MB, checked by applying it to the Redump image;
  patched disc CRC32 5E3C8574, MD5 bebfabd49efedfe8b19c613311130be0, SHA-1 e9164e5ac902639b0e62a8ff963f9e15cd698697.
  PCSX2 boot: English credits, title screen with the series title (captures/rel13/sheet.png). README 1.3 + history
  line, title screenshot replaced. test_j.iso is now the v1.3 release disc.
- **Published**: master pushed to main; GitHub release 1.3 (tag v1.3, Latest) with the .xdelta (MD5
  88794a4b4395dfa6f68b0ad874f666f7, download checked identical) + README.txt. 1.0-1.2 stay listed.

## 2026-12-13 (game 1's narration and dialogue-log fixes ported)
User: read ../Game 1/docs/prompt_for_game2_3_narration.md and address the same issues here.
**Finished**
- Scan (tools/narr_usage.py, ported; voice start $17A300 has only the two hooked callers, checked): voices with no
  text on screen are F00 (file 25: clip 12 = game 3's title-screen narration, clips 0-10 = the cast's messages in
  Extras > Voices, clip 11 = game 2's title narration on the disc) and N02 (file 94: one clip per short scene).
- Transcribed (Whisper large-v2, work/audio/narr/v2; N02 again with vocal separation, voc): N02 has no words
  (music stings, several identical; one laugh) -> nothing to add. F00: 13 clips translated (tools/narr_make.py ->
  script/narration.json, 64 lines; names from the Extras cast list and the credits).
- tools/narrsubs.py ported (game 3 addresses, NOTES.md) and linked through battlesubs/moviesubs (name-clash check
  included). **Seen in PCSX2**: title screen narration in English at the top, line by line
  (captures/narr2/sheet.png); Extras > Voices, Shima's and Sakamoto's messages (captures/narr5/sheet.png); a story
  scene's voiced dialogue unchanged (captures/narr7); battle radio test line still shows (captures/narr9).
- Dialogue logs: game 1's second matching pass in tools/logmap.py: 918 -> 1,144 of 1,238 log pieces now take the
  scene English (only additions, checked against the old map). Untranslated log rows: 0 (before and after). Build
  report: 46 squeezed log rows (was 41; the 5 new: two at 99-100%, three in c11 at 75-80%).
- test_j.iso: normal build with all of this (no jump).

**Learned**
- Game 3 shows no system help line object in story scenes (game 1's template source); the drawing code reads an
  object's owner only for attached objects, so a fixed .data address does.
- The title screen's play command carries the clip number itself (63 00 19 0C), not a variable: game 1's scan
  pattern misses it.

**Not done / for the user**
- By ear (optional): the title narration's distance, "some 400,000 light-years" (the transcript hears 400万 = 4
  million, as it did for SCEN_L where the user confirmed 400,000); the cast messages come from one machine
  transcript.
- Not seen on screen: the other 9 cast messages (same code path as the two seen).
- Release: these are changes since v1.3 -> a v1.4 patch when the user wants (ask before publishing).

## 2026-12-13 (release v1.4)
- User: "Yes 1.4, push to github. launch a disc for me to review". tools/release.py 1.4: patch 100.5 MB, checked by
  applying it to the Redump image; patched disc CRC32 B9840F62, MD5 019923c6f3edc33fb211dad3fa3f7ff3, SHA-1
  8193e3c0d0d95c8427e0ec9bf48caf6858854e99. PCSX2 boot: title narration in English (captures/rel14/title.png).
- **Published**: master pushed to main; GitHub release 1.4 (tag v1.4) with the .xdelta (MD5
  6d703d1f3f75ee4bc169df9c1edea0fc, download checked identical) + README.txt. README 1.4 + history line.
- Review launched for the user: test_j.iso (the 1.4 release disc) in the private PCSX2 copy, visible, with the
  controller + sound settings (inis/PCSX2.ini = PCSX2.ini.controller). Before the next automated run: copy
  PCSX2.ini.keyboard_only back (muted, keyboard only).
