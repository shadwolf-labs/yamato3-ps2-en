#!/usr/bin/env python3
"""
Story narration cards (milestone 8): uen/story20-26.vrm (game 2; game 1: story00-19), white text on black, shown full page in the story.

Each card is two "32-bit 128x64" entries that hold 4-bit 256x256 pictures (vrm.decode_packed4); the scene
files draw them side by side, texels 1..255 of each (e.g. dat/d01_00_s.dat: x 65-319 and 319-573, y 109-363),
so a card is 508 x 254 on screen. story04b holds two cards (entries 0+1, 2+3). Palette: index 0 = brightest
(247), 14 = black (the background), 15 see-through (unused).

  python -X utf8 tools/cards.py [--preview OUT.png]       (Pillow + numpy: no -I)
  from cards import apply; apply(archives)                in tools/build.py
"""
import os
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(HERE, "ps2"))
import picwords  # noqa: E402
import vrm  # noqa: E402

TTF = os.path.join(HERE, "from_ps1", "fonts", "DejaVuSans-BoldOblique.ttf")
CARD_W, CARD_H = 508, 254
PX = 15                 # letter size
LINE = 23               # line spacing
GAP = 12                # extra space for a blank line (paragraph)
MAX_W = 496

# one entry per card, in the order of the file's picture pairs; lines as on the card ("" = paragraph break).
# game 2: the text is in script/pictures/story.json (game 1's cards were story00-19, kept in its own copy)
import json  # noqa: E402
TEXT = {k: v for k, v in json.load(open(os.path.join(os.path.dirname(HERE), "script", "pictures", "story.json"),
                                        encoding="utf-8")).items() if not k.startswith("_")}


def render_card(text):
    """-> float array (CARD_H, CARD_W) 0..1: the lines centred, the block centred top to bottom."""
    from PIL import Image, ImageDraw, ImageFont
    font = ImageFont.truetype(TTF, PX * 8)
    lines = text.split("\n")
    height = sum(GAP if not l else LINE for l in lines)
    y = (CARD_H - height) // 2
    out = np.zeros((CARD_H, CARD_W), dtype=np.float32)
    cap = font.getbbox("H")
    for l in lines:
        if not l:
            y += GAP
            continue
        box = font.getbbox(l)
        big = Image.new("L", (box[2] - box[0] + 16, LINE * 8), 0)
        ImageDraw.Draw(big).text((8 - box[0], (LINE * 8 - (cap[3] - cap[1])) // 2 - cap[1]), l, font=font, fill=255)
        w = big.width / 8
        sq = min(1.0, MAX_W / w)
        small = np.asarray(big.resize((max(1, int(w * sq)), LINE), Image.LANCZOS), dtype=np.float32) / 255
        x = (CARD_W - small.shape[1]) // 2
        out[y:y + LINE, x:x + small.shape[1]] = np.maximum(out[y:y + LINE, x:x + small.shape[1]], small)
        y += LINE
    return out


def apply(a, preview=None):
    shots = []
    for name, pages in TEXT.items():
        d = bytearray(a.read(name))
        tex, pals = vrm.parse(bytes(d))
        pal = [p for p in pals if p["w"] * p["h"] == 16][0]
        bright = np.array([c[0] for c in vrm.colours(bytes(d), pal["off"], 16)[:15]], dtype=np.float32)
        sh = picwords.sheets(bytes(d))
        halves = sorted(sh)
        assert len(halves) == 2 * len(pages), name
        for k, text in enumerate(pages):
            card = render_card(text)
            idx = np.abs(card[..., None] * 247 - bright[None, None, :]).argmin(axis=2).astype(np.uint8)
            # each half shows texels 1..255; the game's filtering also reads the border texels, so they
            # repeat the neighbouring card column / row (a dotted seam otherwise: captures/m8/ssheet.png)
            pad = np.pad(idx, 1, mode="edge")                       # (256, 510)
            for h in range(2):
                img = sh[halves[2 * k + h]][1]
                img[:, :] = pad[:, h * 254:h * 254 + 256]
            shots.append(idx)
        for tbp, (t, img) in sh.items():
            packed = vrm.swizzle4(img.flatten().tolist(), 256, 256)
            d[t["off"]:t["off"] + len(packed)] = packed
        a.replace(name, bytes(d))
    if preview:
        from PIL import Image
        lv = np.array([247, 243, 238, 229, 220, 207, 194, 174, 157, 137, 114, 84, 58, 30, 0, 0], dtype=np.uint8)
        Image.fromarray(np.vstack([lv[s] for s in shots])).save(preview)
    return sum(len(p) for p in TEXT.values())


def main(argv):
    from archive import Archives
    prev = argv[argv.index("--preview") + 1] if "--preview" in argv else None
    print(apply(Archives(), prev), "story cards")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
