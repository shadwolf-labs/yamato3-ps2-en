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
