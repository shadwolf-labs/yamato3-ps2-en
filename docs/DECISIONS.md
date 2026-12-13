# Decisions taken while working unattended (game 3)

Games 1 and 2's decisions (../Game 1/docs/DECISIONS.md, ../Game 2/docs/DECISIONS.md) carry over unless listed
here. Each says how to reverse it.

1. **Game 2's English reused** for every message game 3 shares with game 2 (same sub-file and offset, or the
   same Japanese anywhere in game 2; then game 1): tools/reuse_prev.py -> script/en/game2.json (1,569) and
   game1.json (6). Reverse: delete those files and translate fresh.
2. **Story chapters translated by helper agents** following docs/translation_brief.md (c01+c03, c02), checked
   with fit.py and todo.py. Reverse: retranslate script/en/cNN.json.
3. **Title "Collapse of the Double Galaxies"** for 二重銀河の崩壊 - chosen by the user 2026-12-05 (title screen
   subtitle in tools/title2.py; save-data message in script/en/menus3.json, overriding game 2's wording).
4. **KAME.INF filler space used** for grown archives, as in game 2 (approved there). Our copy's KAME.INF is
   all zeros and only 516 MB, so tools/ps2/isopatch.py now also reuses the space a moved archive leaves
   behind. Reverse: none needed (only where files sit on the test disc changes).
5. **English font cells**: game 2's list minus 7 kanji game 3 uses (1460 1463 1487 1511 1546 1604 1653).
   Must be rechecked (tools/enfont_check.py) once all chapters can be read. Reverse: SLOTS in tools/enfont.py.
6. **Forms of address chosen by the helpers**: サーグラス様 / サーダ様 = "Lord Sargrass" / "Lady Sada" (as game
   2's "Lord Miyoz"); アルフォン様 = "Lieutenant Alphon"; 北野隊長 = "Chief Kitano"; partisan call signs
   "Spade 1", "Heart 1", "Club 1/2/4". Reverse: search-replace in script/en.
7. **Movie subtitles written from speech recognition** (Whisper large-v3) of the movies, checked by ear-less
   reading only; doubtful lines marked "# ?" in tools/movies_src.py for the user's review. The theme song
   movie (SCEN_OPC) is not subtitled (songs aren't). Reverse: edit tools/movies_src.py.
8. **"Yamato, launch! Course for Earth!"** for ヤマト、地球に向けて発進 (game 2 style "launch").
9. **Game 2's last picture fixes ported** (2026-12-06, unattended): game 3's tools were copied before game 2
   added the Game Over glow line (tools/goglow.py), the ground-combat Game Over line (picwords hgameove) and
   the ground-combat HUD words OPTIONS / Covering / NEXT (hmenu_go); all three now in game 3's build.
   "To be continued..." (uen/tuzuku00.vrm) and the ATTACK/DEFENSE labels (uen/doiefe.vrm) were skipped because
   their entries named game 2 scenes: picwords now has game 3 entries (tuzuku3, doiefe3) using the same specs.
   Reverse: remove those entries / the goglow step in tools/build.py.
10. **Game 3's two ground-combat floor maps in English** (tools/hmmpages.py MAPS): uen/hmm06_0 "EDF
   Headquarters" + "You are here"; uen/hmm04_1 "Enemy Weapons Factory / (formerly the EDF Crater Resource
   Mining Base)", "North Wing (Weapons Factory)", "South Wing (Energy Plant)" (story wording: "EDF
   Headquarters", "the weapons factory", "the south wing"). Kept as in game 2: drawn sound effects (doiefe0h),
   area cards that already carry the game's own English line (area_a07 "Orion 'Betelgeuse' area"), the 宇宙戦艦
   ヤマト logo. Reverse: delete the two MAPS entries and "hmmpages" from STEPS.
11. **Countdowns: one number per subtitle** (user, 2026-12-06: "Anytime numbers are said they should be displayed
   individually"). Movie countdowns split and timed to each spoken number: SCEN_Q 9..1 (0:21-0:34) and 4..1
   (2:20-2:23), SCEN_R 4..1 (5:04-5:07); onsets from the speech-band loudness matched to per-word speech
   recognition (Faster-Whisper word timestamps). "Warp!" in SCEN_Q moved to 143.5 s (where it is said).
   Reverse: tools/movies_src.py, rerun, rebuild.
12. **Story dialogue countdown kept as the Japanese has it** (user, 2026-12-06: "keep rest as is"): c09_26_s's
   three boxes (10... 9... 8... 7... / 6... 5... 4... / 3... 2...) type out number by number in one box, as
   in the original. Games 1 and 2's grouped countdowns left unchanged too. Reverse: research clearing the box
   mid-message (program), then split the lines.
13. **The 7 "pointerless" battle-menu lines translated in full** (2026-12-12, user reported the fighter formation
   menu still Japanese in battle). Their pointers were found (memory dump with the Formation menu open): 1-6 word
   tables just before the messages, relative to bases the catalogue already used (+0x3cb3e0 formations, +0x3ccec0
   補給/撤退と回収, +0x402cc0 Wave-Motion Gun warning, +0x414508 units 3-5). tools/catalog.py lone_relative() now
   finds them: 0 messages without a pointer in the whole game. English as written for game 2 (Wing/Multi/Tandem/
   Solid, Wedge/Wall/Line/Hexagon, "The Wave-Motion Gun can't be fired / in the current formation.", Unit 3-5)
   and game 3 (Resupply / Recover). tools/build.py in_place() stays as a fallback for any line still without a
   pointer (English over the Japanese, same size), unused now. Reverse: remove lone_relative() and rerun catalog.py.
14. **Battle-menu wording and short-label spaces aligned with games 1-3** (user, 2026-12-12). 補給 / 撤退と回収 =
   "Resupply / Recall" (menus3.json; user changed "Retreat & Recall" to "Recall": 147 px vs the Japanese 90 px); the Wave-Motion Gun warning = "The Wave-Motion Gun can't be used /
   in the current formation." (zz_game3_fixes.json; "used" = 使用, as the help line). Game 1's HARD_SHORT ported:
   in battle containers (game 3: dat/sp[a-d]NN.dat, game 1 had only spa/spd) labels of up to 24 characters get
   their spaces as blank glyph-0 records, {_} = a hard space anywhere (tools/entext.py), and the Comm Report
   piece "Flagship" is "{_}Flagship{_}" as in game 1. Reverse: HARD_SHORT = 0, drop the two zz entries.
15. **English series title on the title screen** (2026-12-12, user noticed it missing; games 1/2 have it): game 2's
   1.1 change ported to tools/title2.py (it was added to game 2 on 12-08, after game 3's tools were copied).
   "SPACE BATTLESHIP YAMATO" centred above the ヤマト logo (x 391, y 24), DejaVu Sans Bold 12 px squeezed into
   170 px; the right "(c)" + "BANDAI" become one piece so the freed "(c)" packet draws the line. Both title screens.
   Reverse/move: SERIES block in tools/title2.py (SERIES_X/SERIES_Y; drop the block to remove it).
16. **Game 2's 7 extra battle radio lines ported** (2026-12-12, unattended, found while checking game 2's changes
   since 12-05): E00_228 "Begin flight!", E00_253 "Stop!", E03_274/278/287/293 "We've touched a mine!", E03_289
   "Mine spotted!" (game 2, 12-07: two speech models agree). Same voice files on both discs, so game 2's
   script/battlevoices.tsv is copied unchanged (911 battle subtitles, was 904). Reverse: delete those 7 rows.
17. **Narration subtitles for voices with no text** (2026-12-13, user: "address them too", game 1's prompt
   docs/prompt_for_game2_3_narration.md). Game 3's title-screen narration (F00 clip 12) and the 11 cast messages of
   Extras > Voices (F00 0-10) get English at the top of the screen (y 8, as game 1), timed from machine-transcript
   segments; F00 clip 11 (game 2's title narration, not booted here) included too. The N02 short-scene clips have no
   words: nothing added. Names from the Extras cast list and the credits. The title line's "400,000 light-years"
   follows the user's ear check of SCEN_L (the transcript hears 400万 = 4 million). Reverse: YM_NARRSUBS=0, or
   empty script/narration.json (tools/narr_make.py).
18. **Dialogue-log second matching pass** (game 1's logmap fix): 226 more log pieces take the scene line's English
   instead of their own piece-by-piece English (same meaning; the log now matches the scene). 5 more log rows are
   squeezed (two at 99-100%, three in c11 at 75-80%: 46 in all, was 41). Reverse: drop far_match from tools/logmap.py
   and rerun it.
