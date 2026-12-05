#!/usr/bin/env python3
"""Check sheet for the glyph table: each glyph (left) beside the character tools/glyphs.tsv gives it,
drawn in MS Gothic (right), with its number. Glyphs ordered by how often the script uses them.
  python -X utf8 tools/glyphcheck.py OUT.png FIRST COUNT [MINGLYPH] [SOURCE]   (no -I: Pillow)
SOURCE (e.g. "auto") keeps only glyphs whose tools/glyphs.tsv source starts with it."""
import collections
import os
import sys
from PIL import Image, ImageDraw, ImageFont

sys.path.insert(0, "tools")
import glyphmap  # noqa: E402

out, first, count = sys.argv[1], int(sys.argv[2]), int(sys.argv[3])
ming = int(sys.argv[4]) if len(sys.argv) > 4 else 297
table = glyphmap.load()
font = open("work/fonto00.fnt", "rb").read()
use = collections.Counter()
inv = {c: i for i, c in enumerate(table)}
for line in open("work/messages.tsv", encoding="utf-8").readlines()[1:]:
    text = line.rstrip("\n").split("\t")[5]
    for ch in text:
        if ch in inv:
            use[inv[ch]] += 1
want = sys.argv[5] if len(sys.argv) > 5 else ""
src = {int(r.split("\t")[0]): r.rstrip("\n").split("\t")[2] for r in open("tools/glyphs.tsv", encoding="utf-8").readlines()[1:]}
order = [g for g, _ in use.most_common() if g >= ming and src.get(g, "").startswith(want)][first:first + count]
BIG = os.environ.get("GC_BIG") == "1"
jp = ImageFont.truetype("C:/Windows/Fonts/msgothic.ttc", 54 if BIG else 36)
lab = ImageFont.load_default()
cols = 12 if BIG else 16
cw, ch_ = (150, 64) if BIG else (130, 50)
img = Image.new("L", (cols * cw, ((len(order) + cols - 1) // cols) * ch_), 30)
d = ImageDraw.Draw(img)
for k, g in enumerate(order):
    b = font[g * 180:(g + 1) * 180]
    px = bytearray()
    for v in b:
        px += bytes([(v & 15) * 17, (v >> 4) * 17])
    gi = Image.frombytes("L", (20, 18), bytes(px)).resize((60, 54) if BIG else (40, 36))
    x, y = (k % cols) * cw, (k // cols) * ch_
    img.paste(gi, (x + 2, y + 2))
    d.text((x + 64 if BIG else x + 46, y), table[g], font=jp, fill=255)
    d.text((x + 122 if BIG else x + 86, y + 18), str(g), font=lab, fill=160)
img.save(out)
print(len(order), "glyphs")
