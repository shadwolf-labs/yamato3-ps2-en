"""Game 3 ending roll (SCEN_Q, SCEN_R): English lines for the Japanese lines found in the stitched roll
(work/frames/q_lines.txt), from game 2's SCEN_K roll (aligned by order and shape: work/frames/q_align.txt)
with game 3's changes. Writes script/credits.json entries.
  python -X utf8 -I tools/roll_gen.py MOVIE FIRST STOP END [SPEED]"""
import json, sys
FIX = {
 363: "c - Voice Cast -",
 678: "cast Sakezo Sado|Ichiro Nagai",
 1039: "cast Captain Yamanami|Osamu Kobayashi",
 1255: "cast Sada|Yumi Nakatani",
 1363: "cast Akira Shiina|Kotono Mitsuishi",
 1399: "cast Taku Konoma|Akio Otsuka",
 1435: "cast Sargrass|Kosei Tomita",
 1507: "cast Imperial Soldiers, others|Toru Sakura",
 1615: "cast Space Cavalry, others|Toshiaki Doi",
 1652: "cast Munakata, others|Kazuyuki Ishikawa",
 1929: "c PlayStation 2 - Space Battleship Yamato",
 1946: "c Collapse of the Double Galaxies",
 1977: "c - Game Development Staff -",
 2796: "c Script",
 3029: "c Atsushi Mitsugaki",
 3124: "c Ken Kojima (Vortex)",
 3819: "c - Cel Animation Staff -",
 6880: "c Chikara Kojima",
 7430: "pair Michiaki Takahashi|Nozomi Takahashi",
 7457: "pair Morimichi Tomo|Shoichi Kitazono",
 7933: "c Studio Nue Co., Ltd.",
 7958: "c Bandai Visual Co., Ltd.",
 8350: "c Executive Producers",
 8625: "pair (BEC)|(BEC)",
 8746: "pair (BEC)|",
}
movie, first, stop, end = sys.argv[1], int(sys.argv[2]), int(sys.argv[3]), int(sys.argv[4])
speed = float(sys.argv[5]) if len(sys.argv) > 5 else 1.760   # SCEN_R scrolls slower: 1.7562
# q_lines.txt: rows from the first stitch (1.7625 px/frame; FIX and q_align.txt use them); q_lines_new.txt: the
# same 198 lines, in the same order, from the sharper stitch at 1.760 px/frame (the speed used)
J0 = [list(map(int, l.split())) for l in open("work/frames/q_lines.txt").read().split("\n")[1:] if l.strip()]
J = [list(map(int, l.split())) for l in open("work/frames/q_lines_new.txt").read().split("\n")[1:] if l.strip()]
assert len(J) == len(J0)
for a, b in zip(J0, J):          # dim dashes of the ─── headings show in only one stitch: cover the wider extent
    b[2], b[3] = min(a[2], b[2]), max(a[3], b[3])
NEW = {a[0]: b[0] for a, b in zip(J0, J)}
lines = []
for l in open("work/frames/q_align.txt", encoding="utf-8").read().split("\n"):
    a, b, e = [x.strip() for x in l.split("|", 2)]
    t = int(a.split()[0])
    if t in FIX:
        kind, rest = FIX[t].split(" ", 1)
    elif e:
        kind, rest = e.split("|", 1)
    else:
        raise SystemExit("no English for roll row %d" % t)
    lines.append([NEW[t], kind] + rest.split("|"))
d = json.load(open("script/credits.json", encoding="utf-8"))
d[movie] = {"speed": speed, "first_frame": first, "stop": stop, "end": end, "jlines": J, "lines": lines}
d["_note"] += (" Endings SCEN_Q/SCEN_R: the same staff/cast roll (game 2's SCEN_K, with game 3's cast and a few"
               " staff changes; work/roll_gen.py), 1.760 px a frame, rows in work/frames/q_rollimg.npy;"
               " first_frame/stop 3 frames before the decoded movie's (PCSX2 shows the picture 3 frames ahead)."
               " New readings (confirmed by the user 2026-12-06): Yumi Nakatani (Sada), Kosei Tomita (Sargrass), Shoichi Kitazono.") \
    if "SCEN_Q/SCEN_R" not in d["_note"] else ""
json.dump(d, open("script/credits.json", "w", encoding="utf-8"), ensure_ascii=False, indent=1)
print(movie, len(lines), "lines")
