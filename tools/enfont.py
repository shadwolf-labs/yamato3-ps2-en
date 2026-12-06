#!/usr/bin/env python3
"""
English letters for the game font (vrm/fonto00.fnt: 20x18 cells, 4-bit, levels 0-5, 5 = white).

Each printable ASCII character (! to ~) is drawn proportionally from DejaVu Sans Bold (free licence,
tools/from_ps1/fonts) into one of the font's unused placeholder cells (SLOTS), starting at pixel column 1
(the column the glyph cache's sprites start from), baseline on row BASE. A record for a letter then uses
w4 (texture width) = x1 - x0 (screen width) = the letter's width, so letters sit at their own spacing
(checked 2026-12-04: w4 picks the texture width, x0..x1 the screen width; see NOTES.md).

  python -X utf8 tools/enfont.py [preview.png]    (Pillow: no -I) -> tools/enfont.json, work/fonto00_en.fnt
"""
import json
import os
import sys

from PIL import Image, ImageDraw, ImageFont

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
TTF = os.path.join(HERE, "from_ps1", "fonts", "DejaVuSans-Bold.ttf")
SIZE = 14          # pixel size of the font
BASE = 13          # baseline row in the 18-row cell
SCALE = 4          # render at 4x then reduce, for clean anti-aliasing
LEVELS = 5         # brightest level used by the game's glyphs
SPACE = 5          # width of a space (pixels)
TRACK = 1          # extra pixel between letters
# Game 2: cells no message uses (tools/textscan over every archive and the program): the 55 empty
# placeholders first, then unused kanji from the end of the font (work/unused_cells.txt)
# Game 3: minus the 6 kanji cells game 3's readable chapters use (1460 1463 1487 1511 1546 1604 1653); recheck
# with tools/enfont_check.py when chapters 4-11 can be read (good disc image)
SLOTS = [870, 872, 875, 876, 877, 878, 879, 880, 881, 1674, 1675, 1677, 1678, 1679, 1680, 1681, 1682, 1683, 1684, 1685, 1688, 1689, 1690, 1691, 1692, 1693, 1694, 1695, 1698, 1699, 1700, 1701, 1702, 1703, 1704, 1705, 1706, 1708, 1709, 1710, 1713, 1714, 1715, 1716, 1717, 1718, 1719, 1721, 1722, 1723, 1724, 1725, 1726, 1727, 1728, 1386, 1409, 1411, 1418, 1425, 1429, 1432, 1456, 1461, 1465, 1469, 1474, 1476, 1486, 1489, 1502, 1508, 1509, 1510, 1512, 1513, 1531, 1539, 1548, 1561, 1570, 1575, 1576, 1581, 1586, 1614, 1615, 1635, 1638, 1652, 1673, 1676, 1686, 1687, 1696, 1697, 1707, 1711, 1712, 1720]
CHARS = [chr(c) for c in range(0x21, 0x7F)]


def render(ch, font):
    big = Image.new("L", (20 * SCALE, 18 * SCALE), 0)
    d = ImageDraw.Draw(big)
    left, top, right, bottom = d.textbbox((0, 0), ch, font=font, anchor="ls")
    d.text((SCALE * 1 - left, BASE * SCALE), ch, font=font, fill=255, anchor="ls")
    small = big.resize((20, 18), Image.BOX)
    adv = font.getlength(ch) / SCALE
    ink = right - left
    width = max(1, round(max(adv, ink / SCALE))) + TRACK
    px = [min(LEVELS, round(v * LEVELS / 255 * 1.15)) for v in small.getdata()]
    return px, min(width, 18)


def pack(px):
    out = bytearray(180)
    for i in range(0, 360, 2):
        out[i // 2] = (px[i] & 15) | ((px[i + 1] & 15) << 4)
    return bytes(out)


def build():
    font = ImageFont.truetype(TTF, SIZE * SCALE)
    src = bytearray(open(os.path.join(ROOT, "work", "fonto00.fnt"), "rb").read())
    table = {" ": {"glyph": None, "width": SPACE}}
    assert len(SLOTS) >= len(CHARS)
    for ch, slot in zip(CHARS, SLOTS):
        px, w = render(ch, font)
        src[slot * 180:(slot + 1) * 180] = pack(px)
        table[ch] = {"glyph": slot, "width": w}
    with open(os.path.join(HERE, "enfont.json"), "w", encoding="utf-8") as f:
        json.dump(table, f, indent=0, ensure_ascii=False)
    with open(os.path.join(ROOT, "work", "fonto00_en.fnt"), "wb") as f:
        f.write(src)
    return table, src


def preview(path, text, table, src):
    """Draw TEXT as the game would (white = level 5), 3x size."""
    x = 0
    img = Image.new("L", (sum(table.get(c, table["?"])["width"] for c in text) + 2, 18), 20)
    for c in text:
        t = table.get(c, table["?"])
        if t["glyph"] is not None:
            g = src[t["glyph"] * 180:(t["glyph"] + 1) * 180]
            for y in range(18):
                for i in range(t["width"]):
                    v = g[(y * 20 + 1 + i) // 2]
                    v = (v >> 4) if (1 + i) & 1 else (v & 15)
                    if v:
                        img.putpixel((x + i, y), 20 + v * 47)
        x += t["width"]
    img.resize((img.width * 3, img.height * 3), Image.NEAREST).save(path)


if __name__ == "__main__":
    table, src = build()
    print(len(CHARS), "letters ->", "tools/enfont.json, work/fonto00_en.fnt")
    if len(sys.argv) > 1:
        preview(sys.argv[1], "Gentlemen... It has been more than two years since we left Gamilas.", table, src)
