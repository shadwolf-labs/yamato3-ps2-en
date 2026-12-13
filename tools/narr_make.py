#!/usr/bin/env python3
"""
Writes script/narration.json (shown by tools/narrsubs.py) from the English below: voice clips game 3 plays with
no text on screen (2026-12-13, game 1's narration fix ported; tools/narr_usage.py lists who plays what):
- F00 (voice file 25) clip 12: the narration over game 3's title screen (dat/title3.dat plays it by number;
  clip 11 is game 2's title narration, dat/title2.dat, also on the disc but not booted by game 3).
- F00 clips 0-10: the cast's messages, Extras > Voices (dat/omake.dat picks the clip from the menu). The
  screen shows only the cast list (names, a picture), so each message gets English at the top.
- N02 (file 94): one clip per short scene (c01_01_s ...). Not speech: music stings (several clips are the
  same sound) and one wordless laugh (c04_46_s): no lines (checked with vocal separation + speech detection,
  work/audio/narr/voc).
Times: segments of the machine transcript (work/audio/narr/v2/*.srt, Whisper large-v2); a segment with several
English lines shares its time out by line length. Japanese names corrected from the cast list on the Extras
screen and the ending credits.

  python -X utf8 -I tools/narr_make.py
"""
import json
import os

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.join(HERE, "..")
OUT = os.path.join(ROOT, "script", "narration.json")
GAP = 0.15          # seconds between two lines of one segment
TAIL = 0.4          # a segment's last line stays this much longer
TOP = 8             # y: the very top of the screen (title screen, Extras)

# F00's clip table (the same in title2/title3/omake): clip -> start sector
F00 = [0, 352, 483, 708, 873, 988, 1200, 1365, 1547, 1863, 2181, 2318, 2795]

# clip: (where, [(start, end, [English lines])])
EN = {
    "F00_012": ("title screen (game 3)", [
        (0.0, 7.6, ["The vast universe, stretching on forever...",
                    "Amid the glitter of its countless stars, all manner of life goes on."]),
        (8.8, 18.4, ["And at times, the breath of that life",
                     "disturbs the peace of the universe.",
                     "Now, some 400,000 light-years from Earth,"]),
        (18.4, 28.2, ["the Yamato was advancing on the White Galaxy,",
                      "hidden behind the dark nebula,",
                      "to find the home world of its enemy, the Dark Nebula Empire."])]),
    "F00_011": ("title screen (game 2's, dat/title2.dat: not booted by game 3)", [
        (0.0, 7.9, ["The vast universe, stretching on forever...",
                    "Amid the glitter of its countless stars, all manner of life goes on."]),
        (9.8, 19.0, ["And at times, the breath of that life",
                     "disturbs the peace of the universe.",
                     "148,000 light-years from Earth,",
                     "a mysterious enemy attacked Iscandar."]),
        (19.0, 27.4, ["The war with the Dark Nebula Empire",
                      "was ended by the efforts of the Yamato and Dessler."]),
        (28.4, 33.8, ["And now, Earth seemed to have regained its peaceful way of life."])]),
    "F00_000": ("Extras > Voices: Nachi Nozawa (Alphon)", [
        (0.0, 2.1, ["This is Nachi Nozawa, Lieutenant Alphon."]),
        (2.8, 5.6, ["Well, I played this dashing lead a very long time ago,"]),
        (6.6, 10.7, ["a man tossed about by a sad destiny, by fate,", "who goes to his death."]),
        (11.1, 17.9, ["He isn't on screen all that much, but back then I worked hard,",
                      "hoping that just one thing, how heavy it all is,", "would reach the audience."]),
        (18.5, 22.5, ["Doing the same thing again now, over 20 years later, is really hard."]),
        (23.2, 24.8, ["But please look forward to it."])]),
    "F00_001": ("Extras > Voices: Kazuo Hayashi (Nambu)", [
        (0.0, 4.9, ["I'm Kazuo Hayashi, and I played Yasuo Nambu.",
                    "I put everything I had into Nambu's voice."]),
        (5.9, 8.3, ["Everyone, come aboard the Yamato and fight with us!"])]),
    "F00_002": ("Extras > Voices: Keiko Han (Sasha / Mio Sanada)", [
        (0.0, 11.9, ["I'm Keiko Han, Mio Sanada and Sasha.",
                     "It was only a small part, a brief moment in the Yamato's long history,",
                     "but I was truly happy to play Mio Sanada."]),
        (12.3, 15.4, ["Somehow, to me it feels like it was a very long time."])]),
    "F00_003": ("Extras > Voices: Toshio Furukawa (Sakamoto)", [
        (0.0, 10.5, ["Hello, Yamato fans! I'm Toshio Furukawa, Shigeru Sakamoto.",
                     "It's been ages since his last appearance, so it's very nostalgic,",
                     "but Sakamoto does great things in the game too. Please enjoy it!"])]),
    "F00_004": ("Extras > Voices: Hideyuki Tanaka (Shima)", [
        (0.0, 2.7, ["I'm Hideyuki Tanaka, Daisuke Shima."]),
        (3.5, 6.9, ["Everyone, have a great time in the world of the Yamato!"])]),
    "F00_005": ("Extras > Voices: Yoko Asagami (Yuki)", [
        (0.5, 3.7, ["Hello, I'm Yoko Asagami, Yuki Mori."]),
        (4.4, 10.2, ["It's the first Space Battleship Yamato game on the PS2,",
                     "and Yuki has lots of new lines too."]),
        (10.8, 14.5, ["I'll be giving it a try myself, so everyone, keep at it to the very end!"])]),
    "F00_006": ("Extras > Voices: Yumi Nakatani (Sada)", [
        (0.0, 10.9, ["Hello, I'm Yumi Nakatani, the voice of Sada.",
                     "For some reason I often play wicked women,",
                     "but really I'm a very kind-hearted big sister... well, auntie.",
                     "Enjoy!"])]),
    "F00_007": ("Extras > Voices: Banjo Ginga (Grotas, Scaldart)", [
        (0.0, 12.1, ["I'm Banjo Ginga. I played Grotas and Scaldart.",
                     "I never dreamed I'd meet the Yamato in a form like this.",
                     "Did you enjoy it? The Earth of 200 years from now is in your hands.",
                     "Thank you."])]),
    "F00_008": ("Extras > Voices: Koichi Yamadera (Kodai, Oyama, Mii-kun)", [
        (0.0, 5.1, ["I'm Koichi Yamadera: Susumu Kodai, Toshiro Oyama and Mii-kun."]),
        (6.3, 10.2, ["I love Space Battleship Yamato too, and I'm truly glad I got to do this."]),
        (10.7, 17.9, ["I'm sure many of you would rather hear the original, Kei Tomiyama,",
                      "but I did my best as a Yamato fan myself. How was it?"]),
        (18.2, 22.5, ["I hope you played the game with warm feelings.",
                      "Thank you, and please stay with us."])]),
    "F00_009": ("Extras > Voices: Takeshi Aono (Sanada)", [
        (0.0, 3.4, ["I'm Takeshi Aono, the voice of Shiro Sanada."]),
        (4.1, 6.9, ["How about it, everyone? Did you enjoy Space Battleship Yamato?"]),
        (7.9, 14.2, ["Young people won't know this, but we made Space Battleship Yamato",
                     "about 25 years ago."]),
        (15.4, 22.0, ["So if you're under 25, you weren't even born yet. Funny, isn't it?"])]),
    "F00_010": ("Extras > Voices: Kentaro Ito (Yamamoto)", [
        (0.0, 4.7, ["Hi, I'm Kentaro Ito, Akira Yamamoto.",
                    "I'm very happy to be in Space Battleship Yamato."]),
        (5.1, 9.0, ["It looks like a tough game, but everyone, don't give up until the end!"])]),
}


def main():
    out = {"_note": ("Narration subtitles (tools/narrsubs.py), written by tools/narr_make.py (edit there): "
                     "voice clips the game plays with no text on screen. clip -> {where, keys: [[voice file, "
                     "start sector]], y, cues: [[start s, end s, English (one line)]]}, times from the clip's start.")}
    for clip, (where, segs) in EN.items():
        assert clip.startswith("F00_")
        cues = []
        for s0, s1, lines in segs:
            total = sum(len(l) for l in lines)
            span = s1 + TAIL - s0 - GAP * (len(lines) - 1)
            t = s0
            for line in lines:
                d = span * len(line) / total
                cues.append([round(t, 2), round(t + d, 2), line])
                t += d + GAP
        out[clip] = {"where": where, "keys": [[25, F00[int(clip[4:])]]], "y": TOP, "cues": cues}
    json.dump(out, open(OUT, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    print(len(out) - 1, "clips,", sum(len(v["cues"]) for k, v in out.items() if k != "_note"), "lines")


if __name__ == "__main__":
    main()
