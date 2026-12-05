#!/usr/bin/env python3
"""
Reinforcement cards (milestone 8): uen/engu*.vrm, shown when a unit joins the fleet (dat/r00_NNN.dat, one
scene per card; jump numbers 333+ in docs/scenes.md).

Each file holds two pictures:
- texture 0: plain 4-bit 256 x 56 banner shown bottom left ("援軍 ガニメデ基地より増援"): texels 1..254 x
  1..37 drawn at x 21, y 343; rows 40..55 are the stripes behind it (kept). Four different banners.
- texture 1: packed 4-bit 256 x 256 profile page (vrm.decode_packed4), white text (index 0 = brightest,
  15 or 14 = see-through). The page is a 508 x 128 card cut in two: its left half is rows 0..127, its right
  half rows 128..255. Every r00 scene draws it with the same four packets (each twice, 2 px apart: a shadow):
      left  uv (4,2)-(256,38)  -> x 114, y 73     left  uv (1,39)-(256,127) -> x 111, y 110
      right uv (1,128)-(253,161) -> x 366, y 70   right uv (0,164)-(252,256) -> x 366, y 107
  so with the card's top left at x 110, y 71: left texel (u, v) = card (row v, col u); right texel in the
  top band = card (v - 129, 255 + u), lower band = card (v - 128, 256 + u). Card rows 33..38 are not shown:
  the heading goes in rows 2..32, the body in rows 39..126, both right-aligned like the Japanese.
dat/r00_201.dat shows three units on one card (engu209 page): heading as usual, two more headings from the
banner picture (engu209's banner is 256 x 136: rows 57..89 and 95..127, texels 70..242, drawn at x 436 /
434, y 105 / 136), and the body lower down (left rows 32..123 and right rows 164..255 at y 171). The right
top band there starts at row 126, so card rows 126..127 must stay blank, and the heading ends at row 31.

Text: script/pictures/engu.tsv, one line per file: file, class (small), name (large), body (wrapped).

  python -X utf8 tools/engu.py [--preview DIR]        (Pillow + numpy: no -I)
  from engu import apply; apply(archives)             in tools/build.py
"""
import hashlib
import os
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(HERE, "ps2"))
import picwords  # noqa: E402
import vrm  # noqa: E402

TTF = os.path.join(HERE, "from_ps1", "fonts", "DejaVuSans-Bold.ttf")
TTF_I = os.path.join(HERE, "from_ps1", "fonts", "DejaVuSans-BoldOblique.ttf")
TSV = os.path.join(HERE, "..", "script", "pictures", "engu.tsv")
CW, CH = 512, 128
RIGHT = 506                  # right edge of the text on the card
HEAD = (2, 32)               # heading rows
BODY = (39, 126)             # body rows
SKIP = set()
# extra headings in a tall banner picture: file -> [(class, name, rows, texel columns)]
EXTRA = {"uen/engu209.vrm": [("Type M", "Gral II", (57, 90), (70, 243)),
                             ("Type M", "Ihal VIII", (95, 128), (69, 242))]}

# banner (texture 0) by the original picture's checksum: subtitle under "Reinforcements"
BANNERS = {        # game 2's two banners (game 1's four: Ganymede, Titan, Magellanic Cloud, unarmed ship)
    "88a4e501": "joining from the Sirius area",          # シリウス宙域より増援
    "6c7ce79c": "rescued in the Oort Cloud",              # オールト雲にて救助 (engu002, Yukikaze Kai)
}


def load():
    rows = {}
    for line in open(TSV, encoding="utf-8"):
        if not line.strip() or line.startswith("#"):
            continue
        f = line.rstrip("\n").split("\t")
        rows["uen/%s.vrm" % f[0]] = (f[1], f[2], f[3])
    return rows


def text_img(text, px, ttf, pad=8):
    """-> float array (h, w) 0..1 of one line, h = 1.5 * px, baseline at 1.15 * px."""
    from PIL import Image, ImageDraw, ImageFont
    font = ImageFont.truetype(ttf, px * 8)
    box = font.getbbox(text)
    h = int(px * 1.5)
    big = Image.new("L", (box[2] - box[0] + pad * 8 * 2, h * 8), 0)
    ImageDraw.Draw(big).text((pad * 8 - box[0], int(px * 1.15 * 8)), text, font=font, fill=255, anchor="ls")
    w = big.width // 8
    out = np.asarray(big.resize((w, h), Image.LANCZOS), dtype=np.float32) / 255
    cols = np.nonzero(out.max(axis=0) > 0.02)[0]
    return out[:, cols.min():cols.max() + 1] if len(cols) else out[:, :1]


def wrap(text, px, width):
    from PIL import ImageFont
    font = ImageFont.truetype(TTF, px * 8)
    lines, cur = [], ""
    for word in text.split():
        t = (cur + " " + word).strip()
        if cur and font.getlength(t) / 8 > width:
            lines.append(cur)
            cur = word
        else:
            cur = t
    if cur:
        lines.append(cur)
    return lines


def put(card, img, top, right):
    h, w = img.shape
    x0 = max(0, right - w)
    img = img[:, w - (right - x0):]
    card[top:top + h, x0:right] = np.maximum(card[top:top + h, x0:right], img)


def heading(card, cls, name, top, right, big_px=20):
    big = text_img(name, big_px, TTF_I)
    small = text_img(cls, 11, TTF)
    put(card, big, top, right)
    put(card, small, top + int(big_px * 1.15) - int(11 * 1.15), right - big.shape[1] - 10)


def render_card(cls, name, body):
    card = np.zeros((CH, CW), dtype=np.float32)
    heading(card, cls, name, HEAD[0], RIGHT)
    for px, step in ((13, 21), (12, 18), (11, 17), (10, 15)):
        lines = wrap(body, px, RIGHT - 4)
        if len(lines) * step <= BODY[1] - BODY[0]:
            break
    else:
        raise SystemExit("engu: body too long: %r" % body[:40])
    y = BODY[0] + (BODY[1] - BODY[0] - len(lines) * step) // 2
    for line in lines:
        img = text_img(line, px, TTF)
        put(card, img[:step] if img.shape[0] > step else img, y, RIGHT)
        y += step
    return card


def card_to_page(card):
    """card (128 x 512, 0..1) -> page texels (256 x 256), inverse of the layout in the module notes."""
    page = np.zeros((256, 256), dtype=np.float32)
    page[0:128] = card[:, 0:256]
    v = np.arange(128, 164)
    rows = v - 129
    ok = rows >= 0
    page[v[ok]] = card[rows[ok], 255:511]
    page[164:256] = card[36:128, 256:512]
    return page


def to_index(c, bg):
    return np.where(c < 0.06, bg, np.rint((1 - c) * 13)).astype(np.uint8)


def render_banner(sub):
    out = np.zeros((38, 256), dtype=np.float32)
    big = text_img("Reinforcements", 16, TTF_I)[:24]
    put(out, big, 0, min(254, 4 + big.shape[1]))
    small = text_img(sub, 10, TTF_I)[:15]
    put(out, small, 22, 252)
    x0 = 252 - small.shape[1]
    out[37, max(2, x0 - 4):254] = 0.8
    return out


def apply(a, preview=None):
    rows = load()
    shots = []
    n = 0
    for name, (cls, uname, body) in rows.items():
        if name in SKIP:
            continue
        d = bytearray(a.read(name))
        tex, _ = vrm.parse(bytes(d))
        sh = picwords.sheets(bytes(d))
        keys = sorted(sh)
        bkey = [k for k in keys if sh[k][1].shape != (256, 256)][0]
        pkey = [k for k in keys if sh[k][1].shape == (256, 256)][0]
        # page
        t, img = sh[pkey]
        bg = int(np.bincount(img.ravel(), minlength=16).argmax())
        card = render_card(cls, uname, body)
        img[:, :] = to_index(card_to_page(card), bg)
        packed = vrm.swizzle4(img.flatten().tolist(), 256, 256)
        d[t["off"]:t["off"] + len(packed)] = packed
        # banner
        t, img = sh[bkey]
        sub = BANNERS[hashlib.md5(img[:56].tobytes()).hexdigest()[:8]]
        bbg = int(np.bincount(img[:38].ravel(), minlength=16).argmax())
        img[1:38, 1:255] = to_index(render_banner(sub), bbg)[1:38, 1:255]
        for ecls, ename, (r0, r1), (c0, c1) in EXTRA.get(name, []):
            area = np.zeros((r1 - r0, c1 - c0), dtype=np.float32)
            heading(area, ecls, ename, 2, c1 - c0 - 2)
            ebg = int(np.bincount(img[r0:r1, c0:c1].ravel(), minlength=16).argmax())
            img[r0:r1, c0:c1] = to_index(area, ebg)
        d[t["off"]:t["off"] + len(picwords.sheet_bytes(t, img))] = picwords.sheet_bytes(t, img)
        a.replace(name, bytes(d))
        shots.append((card, img[:40].copy()))
        n += 1
    if preview:
        from PIL import Image
        os.makedirs(preview, exist_ok=True)
        for g in range(0, len(shots), 8):
            parts = []
            for card, ban in shots[g:g + 8]:
                bimg = np.zeros((40, CW), np.float32)
                bimg[:, :256] = 1 - ban / 15.0
                parts += [card, bimg, np.full((4, CW), 0.3, np.float32)]
            Image.fromarray((np.vstack(parts) * 255).astype(np.uint8)).save(os.path.join(preview, "e%02d.png" % (g // 8)))
    return n


def main(argv):
    from archive import Archives
    prev = argv[argv.index("--preview") + 1] if "--preview" in argv else None
    print(apply(Archives(), prev), "reinforcement cards")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
