#!/usr/bin/env python3
"""
The game font's character table (vrm/fonto00.fnt in DATA00 sector 6: 1,729 glyphs of 20x18 pixels, 4-bit).
Game 2: glyphs 0-293 as in game 1; 294-304 = 〈 〉 α β Ⅷ Ⅸ Ⅰ Ⅱ Ⅲ Ⅳ Ⅶ; kanji from 305. Kanji whose picture
matches game 1's font (score >= 0.97, work/glyph_nn.tsv) take game 1's checked character.
Text records name a glyph by its byte offset in the font (glyph number x 180).

Glyphs 0-296 (digits, kana, letters, symbols, button icons) were read off the font sheet by hand
(2026-12-03). The kanji (297 on) come from tools/fontmatch.py + tools/fontorder.py
(work/glyphs_ordered.tsv; the kanji are stored in runs sorted by Shift-JIS code), with corrections
in tools/glyph_fixes.tsv. Icons and pictures are written as {name}.

  import glyphmap; table = glyphmap.load()   -> list: glyph number -> text
  python -X utf8 -I tools/glyphmap.py         -> writes tools/glyphs.tsv (the table, kept in git)
"""
import os

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)

HAND = (
    " ０１２３４５６７８９％－＋「」『』＿‼⁉あいうえおかきくけこさ"          # 0-31
    "しすせそたちつてと、なにぬねのはひふへほまみむめもやゆよ…。！ら"          # 32-63
    "りるれろわをんがぎぐげござじずぜぞゃゅょだぢづでどばびぶべぼぱぴ"          # 64-95
    "ぷぺぽぁぃぅぇぉっアイウエオカキクケコサシスセソタチツテト？ナニ"          # 96-127
    "ヌネノハヒフヘホマミムメモヤユヨヴ（）ラリルレロワヲンガギグゲゴ"          # 128-159
    "ザジズゼゾャュョダヂヅデドバビブベボパピプペポァィゥェォッＡＢＣ"          # 160-191
    "ＤＥＦＧＨＩＪＫＬＭＮＯＰＱＲＳＴＵＶＷＸＹＺａｂｃｄｅｆｇｈｉ"          # 192-223
    "ｊｋｌｍｎｏｐｑｒｓｔｕｖｗｘｙｚ・／ー〜”’，♪＆★☆：；"                   # 224-253
)
ICONS = {254: "{Circle}", 255: "{Triangle}", 256: "{Square}", 257: "{Cross}",
         258: "{i258}", 259: "{i259}", 260: "{i260}", 261: "{i261}", 262: "{i262}", 263: "{i263}",
         264: "{i264}", 265: "{i265}", 266: "{i266}", 267: "▶", 268: "{1}", 269: "{2}", 270: "{i270}",
         271: "↓", 272: "{i272}", 273: "{L}", 274: "{R}", 275: "↕", 276: "↔", 277: "{i277}",
         278: "．", 279: "×", 280: "{SE}", 281: "{LE}", 282: "{CT}", 283: "{i283}", 284: "{i284}",
         294: "〈", 295: "〉", 296: "α", 297: "β", 298: "Ⅷ", 299: "Ⅸ", 300: "Ⅰ", 301: "Ⅱ", 302: "Ⅲ",
         303: "Ⅳ", 304: "Ⅶ"}
for _i in list(range(285, 294)):
    ICONS[_i] = "{box}"


def load(root=ROOT):
    """Glyph number -> text, from tools/glyphs.tsv (written by this tool)."""
    table = {}
    with open(os.path.join(HERE, "glyphs.tsv"), encoding="utf-8") as f:
        next(f)
        for line in f:
            k, ch = line.rstrip("\n").split("\t")[:2]
            table[int(k)] = ch
    return [table.get(i, "{?%d}" % i) for i in range(max(table) + 1)]


def build():
    assert len(HAND) == 254, len(HAND)
    rows = {}
    for line in open(os.path.join(ROOT, "work", "glyphs_ordered.tsv"), encoding="utf-8").readlines()[1:]:
        k, ch, score, how = line.rstrip("\n").split("\t")
        rows[int(k)] = (ch, "auto:%s:%s" % (how, score))
    nn = os.path.join(ROOT, "work", "glyph_nn.tsv")
    if os.path.exists(nn):
        for line in open(nn, encoding="utf-8").readlines()[1:]:
            k, ch, g1, score, margin = line.rstrip("\n").split("\t")
            if int(k) >= 305 and int(g1) >= 297 and float(score) >= 0.97:
                rows[int(k)] = (ch, "game1:%s:%s" % (g1, score))
    for i, ch in enumerate(HAND):
        rows[i] = (ch, "hand")
    for i, ch in ICONS.items():
        rows[i] = (ch, "hand")
    fixes = os.path.join(HERE, "glyph_fixes.tsv")
    if os.path.exists(fixes):
        for line in open(fixes, encoding="utf-8"):
            if line.strip() and not line.startswith("#"):
                k, ch = line.rstrip("\n").split("\t")[:2]
                rows[int(k)] = (ch, "fixed")
    # empty placeholder cells at the end of the font
    with open(os.path.join(HERE, "glyphs.tsv"), "w", encoding="utf-8") as f:
        f.write("glyph\tchar\tsource\n")
        for k in sorted(rows):
            ch, src = rows[k]
            f.write("%d\t%s\t%s\n" % (k, ch, src))
    print("tools/glyphs.tsv:", len(rows), "glyphs")


if __name__ == "__main__":
    build()
