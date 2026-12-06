#!/usr/bin/env python3
"""
English for the story's on-screen captions uen/trp_b*.vrm (game 2: who or where, e.g. "暗黒星団帝国地球侵攻軍 /
第二特務艦隊司令 ミヨーズ"). Each file holds one plain 4-bit picture 256 x 128 (232 for trp_b02c), palette 0 =
white ... 13 black, 14 = background. The scenes (dat/b02_00_h, b02_08_h, b08_05_h, ...) draw the caption as
ONE picture 506 px wide at screen x 66-572, y 310-370, cut in two pieces: texels (2,2)-(258,62) on the left
(x 66-322) and (0,66)-(252,126) on the right (x 320-572), plus a shadow copy 2 px up-left. trp_b02c holds a
second, one-line caption: (94,129)-(255,167) at x 164-325 and (1,188)-(170,226) at x 324-493.
The English is drawn on that 506-px canvas (right-aligned like the Japanese, DejaVu Sans Bold Oblique as
game 1's crew captions) and cut back into the pieces; the scenes' packets are not changed.
trp_b02a (Asteroid Belt) already has the game's own English line: kept, as game 1 kept such captions.
  python -X utf8 tools/trpcaps.py [--preview OUT.png]       (Pillow + numpy: no -I)
"""
import os
import sys

import numpy as np
from PIL import Image, ImageDraw, ImageFont

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(HERE, "ps2"))
import vrm  # noqa: E402

TTF = os.path.join(HERE, "from_ps1", "fonts", "DejaVuSans-BoldOblique.ttf")
BG = 14

# caption = (canvas width, canvas rows, [(texel u0, v0, canvas x0, width)] pieces, lines)
# a line = (text, px, baseline row in the canvas)
TWO = (506, 60, [(2, 2, 0, 254), (0, 66, 254, 252)])
TEXT_GAME2 = {
    "uen/trp_b02b.vrm": [TWO + ([("Dark Nebula Empire Earth Invasion Force", 17, 25),
                                 ("Second Special Fleet Commander Miyoz", 22, 54)],)],
    "uen/trp_b02c.vrm": [TWO + ([("Dark Nebula Empire Earth Invasion Force, Second Special Fleet", 15, 25),
                                 ("Pleiades-class command battleship Galiades", 21, 54)],),
                         (329, 38, [(94, 129, 0, 161), (1, 188, 161, 168)],
                          [("Meanwhile, Earth-Mars orbit", 21, 28)])],
    "uen/trp_b02d.vrm": [TWO + ([("Dark Nebula Empire Earth Occupation Forces", 17, 25),
                                 ("Supreme Commander Kazan", 24, 54)],)],
    "uen/trp_b08a.vrm": [TWO + ([("Dark Nebula Empire Earth Invasion Force", 17, 25),
                                 ("Midway Supply Base", 24, 54)],)],
    "uen/trp_b09a.vrm": [TWO + ([("Dark Nebula Empire", 17, 25),
                                 ("Dark Galaxy Defense Force Supreme Commander Grotas", 19, 54)],)],
    "uen/trp_b10a.vrm": [TWO + ([("25 minutes later: inside the prison camp", 22, 40)],)],
    "uen/trp_b12b.vrm": [TWO + ([("Dark Nebula Empire battle fortress", 17, 25),
                                 ("Uralia-type automated subjugation planet Gorba", 21, 54)],)],
}


# Game 3 (story chapters c01-c11; trp_b08a is game 2's caption, the same file, kept in TEXT_GAME2)
TEXT_GAME3 = {
    "uen/trp_c01a.vrm": [TWO + ([("Dark Nebula Empire Imperial Guard", 17, 25),
                                 ("Black Fleet Commander-in-Chief Sargrass", 22, 54)],)],
    "uen/trp_c01b.vrm": [TWO + ([("Dark Nebula Empire, aide to the Holy Leader", 17, 25),
                                 ("Sada", 24, 54)],)],
    # area card: big line left-aligned, underline (canvas rows 38-39, x 6-505), small line right-aligned
    "uen/trp_c02a.vrm": [TWO + ([("Kanto No. 2 Crater Desert", 28, 34, "l", 15),
                                 ("RULE", 6, 38, 505),
                                 ("Impact site of a planet bomb in 2198 / about 46 km across", 15, 55, "r", 497)],)],
    "uen/trp_c09a.vrm": [TWO + ([("Dark Nebula Empire Black Fleet", 17, 25),
                                 ("Infinite Beta Cannon super-dreadnought Grotez", 20, 54)],)],
    "uen/trp_c11a.vrm": [TWO + ([("Dark Nebula Empire home planet", 17, 25),
                                 ("Machine planet Dezarium", 24, 54)],)],
    "uen/trp_c11b.vrm": [TWO + ([("Heart of Dezarium", 17, 25),
                                 ("The Crystal City", 24, 54)],)],
}


def line_img(text, px, width):
    """-> (coverage 0..1 array, width) of TEXT at PX (shrunk until it fits WIDTH - 8)."""
    s = 4
    while True:
        f = ImageFont.truetype(TTF, px * s)
        w = int(f.getlength(text)) + 8 * s
        if w <= (width - 8) * s or px <= 10:
            break
        px -= 1
    img = Image.new("L", (w, 40 * s), 0)
    ImageDraw.Draw(img).text((4 * s, 30 * s), text, font=f, fill=255, anchor="ls")
    img = img.resize((w // s, 40), Image.LANCZOS)
    return np.asarray(img, dtype=np.float32) / 255, px


def canvas(width, rows, lines):
    """A line = (text, px, baseline[, "r"/"l", edge x]): right-aligned at the canvas edge by default, or at
    EDGE ("r": right end, "l": left start). ("RULE", x0, row, x1) = a 2-px underline."""
    c = np.zeros((rows, width), np.float32)
    for line in lines:
        if line[0] == "RULE":
            _, x0, row, x1 = line
            c[row:row + 2, x0:x1 + 1] = 1.0
            continue
        text, px, base = line[:3]
        align = line[3] if len(line) > 3 else "r"
        cov, _ = line_img(text, px, width if len(line) < 5 else (line[4] + 4 if align == "r" else width - line[4] + 4))
        w = cov.shape[1]
        if align == "l":
            x0 = max(0, line[4] - 4)
        else:
            x0 = (line[4] + 4 if len(line) > 4 else width) - w
        x0 = max(0, min(x0, width - w))
        top = base - 30
        src0 = max(0, -top)
        rr = min(40, rows - top)
        c[top + src0:top + rr, x0:x0 + w] = np.maximum(c[top + src0:top + rr, x0:x0 + w], cov[src0:rr])
    return c


def to_index(cov, pal):
    lv = np.array([p[0] for p in pal[:14]], np.float32)
    out = np.full(cov.shape, BG, np.uint8)
    on = cov > 0.08
    out[on] = np.abs((cov[on] * lv.max())[:, None] - lv[None, :]).argmin(axis=1).astype(np.uint8)
    return out


TEXT = dict(TEXT_GAME2)
TEXT.update(TEXT_GAME3)


def apply(a, preview=None):
    shots = []
    names = [n for n in TEXT if n in a.by_name]       # only the captions this disc has
    for name in names:
        caps = TEXT[name]
        d = bytearray(a.read(name))
        tex, pals = vrm.parse(bytes(d))
        t = tex[0]
        assert t["psm"] == 0x14 and t["w"] == 256, name
        W, H = t["w"], t["h"]
        pal = vrm.colours(bytes(d), pals[0]["off"], 16)
        raw = np.frombuffer(bytes(d[t["off"]:t["off"] + W * H // 2]), np.uint8)
        img = np.empty(W * H, np.uint8)
        img[0::2], img[1::2] = raw & 15, raw >> 4
        img = img.reshape(H, W)
        for width, rows, pieces, lines in caps:
            cov = canvas(width, rows, lines)
            idx = to_index(cov, pal)
            for u0, v0, x0, w in pieces:
                img[v0:v0 + rows, u0:u0 + w] = idx[:, x0:x0 + w]
                if u0 + w < W:                      # filtering reads one texel past the piece
                    img[v0:v0 + rows, u0 + w] = idx[:, min(x0 + w, width - 1)]
                if u0 > 0:
                    img[v0:v0 + rows, u0 - 1] = idx[:, max(x0 - 1, 0)]
            shots.append(cov)
        f = img.reshape(-1)
        d[t["off"]:t["off"] + W * H // 2] = (f[0::2] | (f[1::2] << 4)).astype(np.uint8).tobytes()
        a.replace(name, bytes(d))
    if preview:
        wmax = max(s.shape[1] for s in shots)
        Image.fromarray((np.vstack([np.pad(s, ((2, 2), (wmax - s.shape[1], 0))) for s in shots]) * 255)
                        .astype(np.uint8)).save(preview)
    return sum(len(TEXT[n]) for n in names)


def main(argv):
    from archive import Archives
    prev = argv[argv.index("--preview") + 1] if "--preview" in argv else None
    print(apply(Archives(), prev), "story captions")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
