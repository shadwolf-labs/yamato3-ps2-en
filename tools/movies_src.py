# English movie subtitles, game 2 (source for script/movies.json; run from the project folder). Times from the machine transcripts in
# work/audio/v3/*.srt; lines marked ? are uncertain hearings, listed for checking by ear in docs/progress.md.
import json
YUKI = [  # Yuki is shot at the escape ship (REM_08 flashback; the same scene opens SCEN_G, 10.9 s later)
    (0.40, 1.84, "Yuki! Hurry!"), (2.16, 3.10, "Kodai!"), (8.21, 9.0, "Yuki!"),
    (15.69, 19.05, "Yuki! Hang on! Yuki!"), (23.17, 24.2, "Yuki!"),
    (25.55, 26.7, "Kodai, you can't!"), (26.75, 27.8, "Yuki!"),
    (28.51, 33.03, "Kodai... you have to... you have to come back for me..."),
]
M = {
 "REM_08": YUKI,
 "REM_09": [(3.04, 6.0, "Well done.")],
 "REM_10": [(0.56, 3.2, "All ships, prepare to fire!"),
            (3.2, 6.02, "Pour all your anger into it and fire until your energy runs out!")],
 "REM_11": [(7.38, 10.8, "Yamato, if you're alive, listen to me."), (10.8, 13.2, "We have lost."),
            (13.2, 16.4, "But Yamato, you must not die."),
            (16.4, 20.4, "Live... live, and fight to the very end."),
            (20.4, 24.72, "Earth's future rests on your shoulders... Kodai...!")],          # ? last line
 "REM_12": [(3.9, 8.0, "Farewell, Yamato. Good luck."), (9.26, 10.88, "Fire in 10 seconds!"),
            (12.4, 14.28, "Warp in 10 seconds!"), (15.0, 24.6, "9, 8, 7, 6, 5, 4, 3, 2, 1... Fire!"),
            (24.84, 25.84, "Warp!"), (51.17, 52.59, "All right! It worked!"), (52.83, 53.79, "Charge!"),
            (55.67, 61.11, "Impressive, Yamato. But I won't let a single one of you leave here alive.")],
 "REM_15": [(2.74, 8.6, "148,000 light-years from Earth, the war with the mysterious enemy that attacked Iscandar,"),
            (8.6, 15.1, "the Dark Nebula Empire, was brought to an end by the Yamato and Dessler."),
            (16.36, 22.14, "And now, Earth seemed to have regained its peaceful way of life once more.")],
 "SCEN_G": [(11.3, 12.76, "Yuki! Hurry!"), (13.14, 13.92, "Kodai!"), (19.0, 19.8, "Yuki!"),
            (28.04, 31.46, "Yuki! Hang on! Yuki!"), (35.44, 36.4, "Yuki!"),
            (37.98, 39.1, "Kodai, you can't!"), (39.14, 40.2, "Yuki!"),
            (40.94, 43.16, "Kodai, you have to..."), (43.36, 45.48, "Kodai, you have to come back for me..."),
            (53.08, 54.36, "Chief of Staff!"),                                                   # ?
            (56.7, 61.18, "Commander, never mind me... Yuki..."),                                  # ?
            (64.14, 70.48, "So there is still hope left after all."),
            (72.4, 74.46, "We're counting on you, Kodai!")],
 "SCEN_H": [(0.76, 4.78, "Attention all hands! The Yamato will now set out for the enemy's home planet!"),
            (5.04, 6.86, "All hands, launch stations!"), (7.12, 9.88, "Roger! Starting the Wave-Motion Engine!"),
            (10.38, 13.22, "Opening the shutoff valve to the Wave-Motion Engine!"),
            (13.7, 16.22, "Pressure rising in the Wave-Motion Engine!"), (16.56, 17.7, "Pressure rising!"),
            (17.9, 19.34, "Start the flywheel!"), (19.82, 21.12, "Blast the camouflage rock!"),
            (36.97, 38.97, "Wave-Motion Engine ignition in 5 seconds!"), (38.97, 42.95, "4... 3... 2... 1..."),
            (42.95, 44.89, "Connect the flywheel!"), (45.01, 46.45, "Wave-Motion Engine, ignition!"),
            (49.51, 51.0, "Yamato, launch!")],
 "SCEN_I": [(1.12, 2.24, "There it is."),
            (8.4, 11.02, "Shiina, you back up Sakamoto!"), (11.56, 12.4, "Roger!"),
            (13.7, 16.92, "Everyone, we're cutting straight through! Follow Sakamoto and Shiina!"),
            (41.42, 44.22, "Shiina, you back up Sakamoto!"),                                     # ? repeat
            (49.59, 50.57, "We did it!")],
 "SCEN_J": [(0.82, 4.0, "Enemy shells have pierced the power reactor! The explosions are spreading!"),
            (6.16, 10.66, "Wh-why...? How could this Gorba lose to Earth's...")],                  # ?
 "SCEN_K": [(2.0, 4.52, "Visibility's clearing! It's the exit!"),                                   # ?
            (5.4, 7.48, "All right, we'll break through in one go!"),
            (20.74, 27.88, "Beyond the dark nebula... I can't believe it... such a sight..."),
            (28.5, 29.66, "It's so beautiful."),
            (30.06, 33.2, "So this is the mystery of the creation of the universe."),
            (34.24, 36.8, "Darkness and light: two galaxies side by side."),
            (36.8, 39.42, "A double galaxy, truly."),
            (41.22, 43.78, "Still, Sasha, you saved us."),
            (44.42, 49.32, "I'm glad I could help, Navigator. I mean... Uncle Shima."),
            (51.54, 56.32, "Hey, Kodai or Mr. Sanada, fine, but surely I'm not an \"uncle\" too."),
            (56.6, 63.68, "Oh yes. I'm only a child of just over a year, so everyone here could be my uncle."),
            (64.04, 64.96, "You've got me there."), (66.2, 67.42, "By the way, Sasha..."),
            (67.42, 69.66, "Sasha, how are you feeling?"),
            (70.52, 74.1, "I'm fine. Well, I did get a little tired."),
            (75.56, 77.24, "Now, don't push yourself."),
            (78.62, 81.44, "My, you sound just like a real father."),
            (82.32, 85.02, "Sanada's right, Sasha."), (85.16, 86.2, "Okay."),
            (92.24, 93.5, "It's truly beautiful."),
            (95.0, 100.2, "Yuki, I wish I could have shown you this sight too."),
            (100.2, 104.0, "Yuki, stay alive. And wait for me."),
            (104.0, 109.7, "I swear the Yamato will make it back to Earth."),
            (111.48, 115.4, "Kodai, you'll stay alive, won't you?"),
            (115.4, 119.52, "You'll come back to me, I know you will.")],
 "SCEN_Y02": [(3.6, 14.0, "Space Battleship Yamato: Grand Preview", {"top": 1}),   # burned-in 宇宙戦艦ヤマト 大予告
              (17.08, 21.6, "Searching for the enemy's home planet, the Space Battleship Yamato wanders the White Galaxy."),
              (21.6, 26.4, "And closing in on it, the fierce attacks of the Dark Nebula Empire."),
              (27.2, 34.58, "Meanwhile, on Earth, partisans gathered from all over were about to rise up to free mankind."),
              (38.62, 41.06, "What awaits them at the enemy's home planet?"),
              (42.16, 48.7, "And can the Yamato and the partisans stop the heavy nucleon bomb and free the Earth?"),
              (51.04, 54.32, "Next time: the final chapter of the Dark Nebula Empire saga."),
              (55.7, 57.2, "Don't miss it!")],
}
out = {"_note": "Movie subtitles, game 2 (tools/moviesubs.py): [start s, end s, English]. Made from machine "
        "transcripts (work/audio/v3); see work/movies_src.py for the uncertain lines. SCEN_OPB is the theme "
        "song: not subtitled (game 1 rule)."}
for k, v in M.items():
    v = sorted(v)
    fixed = []
    for i, (s, e, t, *opt) in enumerate(v):
        e = max(e, s + 1.0)                                  # at least a second on screen
        if i + 1 < len(v):
            e = min(e, v[i + 1][0] - 0.05)                   # never overlapping the next
        fixed.append([round(s, 2), round(e, 2), t] + list(opt))
    out[k] = fixed
json.dump(out, open("script/movies.json", "w", encoding="utf-8"), ensure_ascii=False, indent=1)
print(sum(len(v) for k, v in out.items() if not k.startswith("_")), "subtitles")
