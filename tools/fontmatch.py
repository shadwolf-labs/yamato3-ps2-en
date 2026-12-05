#!/usr/bin/env python3
"""
Work out which character each glyph of the game font is (vrm/fonto00.fnt: 4-bit, 20x18 pixels,
180 bytes per glyph), by comparing every glyph with every JIS X 0208 character drawn in Windows'
Japanese fonts. Writes work/glyphs.tsv: index, best character, score, runner-up, score.
The result is a first guess: low scores and look-alikes (ー/一/－, ロ/口, カ/力, ニ/二, へ/ヘ, エ/工)
are fixed by hand in tools/glyph_fixes.tsv and by checking text on screen.

  python -X utf8 tools/fontmatch.py work/fonto00.fnt work/glyphs.tsv   (needs numpy + Pillow: no -I)
"""
import sys
import numpy as np
from PIL import Image, ImageDraw, ImageFont

W, H, B = 20, 18, 180
N = 24  # normalised size
FONTS = ["C:/Windows/Fonts/msgothic.ttc", "C:/Windows/Fonts/YuGothM.ttc", "C:/Windows/Fonts/YuGothB.ttc"]


def glyphs(path):
    f = open(path, "rb").read()
    out = []
    for k in range(len(f) // B):
        g = np.frombuffer(f[k * B:(k + 1) * B], np.uint8)
        px = np.empty(W * H, np.float32)
        px[0::2] = g & 15
        px[1::2] = g >> 4
        out.append(px.reshape(H, W) / 15.0)
    return out


def features(img):
    """(bbox-normalised NxN picture, aspect, centre) of a greyscale picture, or None if empty."""
    ys, xs = np.nonzero(img > 0.25)
    if len(xs) == 0:
        return None
    x0, x1, y0, y1 = xs.min(), xs.max() + 1, ys.min(), ys.max() + 1
    crop = img[y0:y1, x0:x1]
    side = max(x1 - x0, y1 - y0)
    sq = np.zeros((side, side), np.float32)
    oy, ox = (side - (y1 - y0)) // 2, (side - (x1 - x0)) // 2
    sq[oy:oy + y1 - y0, ox:ox + x1 - x0] = crop
    im = Image.fromarray((sq * 255).astype(np.uint8)).resize((N, N), Image.BILINEAR)
    v = np.asarray(im, np.float32).ravel()
    v = v - v.mean()
    n = np.linalg.norm(v)
    h, w = img.shape
    return (v / n if n else v, (x1 - x0) / w, (y1 - y0) / h, ((x0 + x1) / 2) / w, ((y0 + y1) / 2) / h)


def candidates():
    chars = []
    for hi in list(range(0x81, 0xA0)) + list(range(0xE0, 0xEB)):
        for lo in range(0x40, 0xFD):
            if lo == 0x7F:
                continue
            try:
                c = bytes([hi, lo]).decode("shift_jis")
            except UnicodeDecodeError:
                continue
            chars.append(c)
    chars += [chr(c) for c in range(0x21, 0x7F)]
    return chars


def render(ch, font):
    im = Image.new("L", (40, 36), 0)
    ImageDraw.Draw(im).text((2, 0), ch, font=font, fill=255)
    return np.asarray(im, np.float32) / 255.0


def main(src, out):
    gl = glyphs(src)
    chars = candidates()
    cand = []  # (char, feature)
    for path in FONTS:
        font = ImageFont.truetype(path, 32)
        for c in chars:
            ft = features(render(c, font))
            if ft:
                cand.append((c, ft))
    M = np.stack([f[0] for _, f in cand])
    geo = np.array([f[1:] for _, f in cand], np.float32)
    rows = []
    tops = []
    for k, g in enumerate(gl):
        ft = features(g)
        if ft is None:
            rows.append((k, " ", 1.0, "", 0.0))
            tops.append([(" ", 1.0)])
            continue
        sc = M @ ft[0]
        # rendered at 40x36 vs glyph cell 20x18: same proportions, so geometry compares directly
        sc = sc - 0.8 * np.abs(geo[:, 0] - ft[1]) - 0.8 * np.abs(geo[:, 1] - ft[2]) \
            - 0.4 * np.abs(geo[:, 3] - ft[4])
        best = {}
        for i in np.argsort(-sc)[:120]:
            c = cand[i][0]
            if c not in best:
                best[c] = float(sc[i])
        top = sorted(best.items(), key=lambda t: -t[1])
        rows.append((k, top[0][0], top[0][1], top[1][0] if len(top) > 1 else "", top[1][1] if len(top) > 1 else 0))
        tops.append(top[:25])
    with open(out, "w", encoding="utf-8") as f:
        f.write("index\tchar\tscore\tsecond\tscore2\n")
        for r in rows:
            f.write("%d\t%s\t%.3f\t%s\t%.3f\n" % r)
    with open(out + ".top", "w", encoding="utf-8") as f:
        for k, top in enumerate(tops):
            f.write("%d\t%s\n" % (k, " ".join("%s:%.3f" % t for t in top)))
    print(len(rows), "glyphs ->", out)


if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2])
