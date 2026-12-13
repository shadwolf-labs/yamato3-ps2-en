# Review log (game 3)

The user's feedback from each viewing, and what was changed. Newest at the bottom.

## Review 1 (prepared 2026-12-05): chapter 1 opening
Disc: test_j.iso (built with `--jump 362`): the opening movie plays (Start skips it), then scene 362
c01_00_h (Sada reports to the Holy Leader; Sada's English caption). The jump disc replays the scene when it ends (as in games 1/2), so c01_01_s needs its own disc (--jump 363).
Scenes: c01_00_h (seen by the user: plays to the end, then repeats - expected). Also on screen: the opening movie (credits still Japanese: known, to do).
Feedback 1: "The whole intro has tons of untranslated japanese text" -> the opening movie's staff credits.
  Fixed: English credits crawl under the Japanese ones, as in game 2 (script/credits.json, captures/m6).
Feedback on the scene: "All looked great!" (user, 2026-12-05). No changes.

## Review 2 (prepared 2026-12-05): c01_01_s
Disc: test_j.iso built with `--jump 363` (opening movie, then scene c01_01_s, which repeats when it ends).
Not reviewed yet: the user asked to pause reviews (2026-12-05). The disc is ready when wanted.

## Ear review round 2 (2026-12-06): movie SCEN_R lines missed by the first transcript
Page: work/review/index.html (tools/earreview.py, round 2): 4 cards, SCEN_R 2:13-2:23, 5:00-6:08.
Answers: 2:19 "There! Over here!" right. Nothing said 5:09-5:31; Kodai says "Yukikaze wa?" before "What happened
to Sasha?" (heard ~5:30); Sasha says something before Mamoru's "Sasha..." (per-clip transcripts: お父様 "Father...").
Applied (tools/movies_src.py): 10 new subtitles 2:19, 5:30-5:58 incl. "The Yukikaze?", "Father...", and the crew's
"Yeah! It's Sasha!" (heard by both per-clip transcripts). Seen in PCSX2: captures/m10/sheet_a.png, sheet_b.png.

## Review 3 (2026-12-13): v1.4 narration subtitles
Disc: test_j.iso = the 1.4 release disc (title screen narration, Extras > Voices cast messages).
Feedback: "looks great!" (user). No changes; 1.4 stays as published.
