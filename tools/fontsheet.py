#!/usr/bin/env python3
"""Render the game font (vrm/fonto00.fnt: 4-bit, 20x18 glyphs, 180 bytes each) as a sheet.
  fontsheet.py FONT OUT.png [FIRST COUNT] (run without -I: needs Pillow)"""
import sys
from PIL import Image, ImageDraw
W, H, B = 20, 18, 180
f = open(sys.argv[1], "rb").read()
first = int(sys.argv[3]) if len(sys.argv) > 3 else 0
count = int(sys.argv[4]) if len(sys.argv) > 4 else len(f) // B - first
cols = 32
img = Image.new("L", (cols * (W + 4) + 40, ((count + cols - 1) // cols) * (H + 4)), 40)
d = ImageDraw.Draw(img)
for k in range(count):
    g = f[(first + k) * B:(first + k + 1) * B]
    px = bytearray()
    for b in g:
        px += bytes([(b & 15) * 17, (b >> 4) * 17])
    im = Image.frombytes("L", (W, H), bytes(px))
    x, y = 40 + (k % cols) * (W + 4), (k // cols) * (H + 4)
    img.paste(im, (x, y))
    if k % cols == 0:
        d.text((0, y + 4), str(first + k), fill=255)
img.save(sys.argv[2])
