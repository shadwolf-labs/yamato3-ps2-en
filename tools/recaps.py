#!/usr/bin/env python3
"""
"Story so far" pages on the load screen (milestone 8): game 2 vrm/arasub00-11, arasuc00-09, arasucxx
(game 1: arasua00-12), one per save point, loaded by
dat/mload.dat. Each page is a full-screen 640 x 448 picture: white text (dark rim) over an anchor emblem.

Layout (dat/mload.dat sprites at +0x4DBC0): six 8-bit tiles, one 256-colour palette (entry 0):
  entry id 0: 256x256 (stored as 32-bit 128x128, see vrm.swz8_index)  texels 2..252 x 2..252  -> x 2, y 2
  id 2: same kind, texels 4..252 x 2..252 -> x 252, y 2      id 4: 144x256 plain, 4..142 x 2..252 -> x 500, y 2
  id 6: 256x200 plain, 2..252 x 4..198 -> x 2, y 252          id 8: 4..252 x 4..198 -> x 252, y 252
  id 10: 144x200 plain, 4..142 x 4..198 -> x 500, y 252
The emblem is the same on every page, so a clean copy is rebuilt from all 13 pages (each pixel averaged
over the pages where no text covers it). The English page gets a new palette (colours 1..255; 0 = see-through).

  python -X utf8 tools/recaps.py [--preview DIR]      (Pillow + numpy: no -I)
  from recaps import apply; apply(archives)          in tools/build.py
"""
import os
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(HERE, "ps2"))
import vrm  # noqa: E402

TTF = os.path.join(HERE, "from_ps1", "fonts", "DejaVuSans-BoldOblique.ttf")
W, H = 640, 448
LAYOUT = [(0, (2, 2, 252, 252), (2, 2)), (2, (4, 2, 252, 252), (252, 2)), (4, (4, 2, 142, 252), (500, 2)),
          (6, (2, 4, 252, 198), (2, 252)), (8, (4, 4, 252, 198), (252, 252)), (10, (4, 4, 142, 198), (500, 252))]
NAMES = None             # game 2: from script/pictures/recaps.json (arasub00-11, arasuc00-09, arasucxx)
PX, LINE, GAP, MAX_W, TOP = 14, 21, 9, 604, 60      # letter size, line step, paragraph gap, width, block top

import json  # noqa: E402
_J = {k: v for k, v in json.load(open(os.path.join(os.path.dirname(HERE), "script", "pictures", "recaps.json"),
                                      encoding="utf-8")).items() if not k.startswith("_")}
NAMES = sorted(_J)
TEXT = [_J[n] for n in NAMES]


def tiles(d):
    tex, pals = vrm.parse(d)
    T = {t["id"]: t for t in tex}
    out = {}
    for i, _, _ in LAYOUT:
        t = T[i]
        if t["psm"] == 0:
            raw = vrm.unswizzle8(d[t["off"]:t["off"] + t["w"] * t["h"] * 4], 256, 256)
            out[i] = (t, np.frombuffer(raw, np.uint8).reshape(256, 256))
        else:
            out[i] = (t, np.frombuffer(d[t["off"]:t["off"] + t["w"] * t["h"]], np.uint8).reshape(t["h"], t["w"]))
    return out, pals[0]


def page(d):
    """-> RGBA array (H, W, 4)."""
    ts, pal = tiles(d)
    colours = np.array(vrm.unswizzle(vrm.colours(d, pal["off"], 256)), dtype=np.uint8)
    img = np.zeros((H, W), np.uint8)
    for i, (u0, v0, u1, v1), (x0, y0) in LAYOUT:
        img[y0:y0 + v1 - v0, x0:x0 + u1 - u0] = ts[i][1][v0:v1, u0:u1]
    return colours[img]


def clean_background(pages):
    """The emblem without text: each pixel averaged over the pages where no text is near it."""
    from PIL import Image, ImageFilter
    st = np.stack(pages).astype(np.float32)
    rgb = st[..., :3]
    white = (rgb.min(-1) > 150) & ((rgb.max(-1) - rgb.min(-1)) < 60) & (st[..., 3] > 0)
    masks = np.stack([np.asarray(Image.fromarray((m * 255).astype(np.uint8)).filter(ImageFilter.MaxFilter(7))) > 0
                      for m in white])
    w = (~masks).astype(np.float32)[..., None]
    cnt = w.sum(0)[..., 0]
    bg = (st * w).sum(0) / np.maximum(cnt, 1)[..., None]
    known = cnt > 0
    for _ in range(200):                    # the few pixels covered on every page: from their neighbours
        if known.all():
            break
        acc, n = np.zeros_like(bg), np.zeros(bg.shape[:2], np.float32)
        for dy, dx in ((1, 0), (-1, 0), (0, 1), (0, -1)):
            k = np.roll(known, (dy, dx), (0, 1))
            acc += np.roll(bg, (dy, dx), (0, 1)) * k[..., None]
            n += k
        new = ~known & (n > 0)
        bg[new] = acc[new] / n[new][..., None]
        known |= new
    bg[..., 3] = np.where(bg[..., 3] > 127, 255, 0)
    return bg


def render(text):
    """-> (text, rim) float arrays (H, W) 0..1."""
    from PIL import Image, ImageDraw, ImageFilter, ImageFont
    font = ImageFont.truetype(TTF, PX * 4)
    lines = text.split("\n")
    height = sum(GAP if not l else LINE for l in lines)
    y = max(8, TOP + (H - 2 * TOP - height) // 2)
    out = np.zeros((H, W), np.float32)
    cap = font.getbbox("H")
    for l in lines:
        if not l:
            y += GAP
            continue
        box = font.getbbox(l)
        big = Image.new("L", (box[2] - box[0] + 8, LINE * 4), 0)
        ImageDraw.Draw(big).text((4 - box[0], (LINE * 4 - (cap[3] - cap[1])) // 2 - cap[1]), l, font=font, fill=255)
        w = big.width / 4
        sq = min(1.0, MAX_W / w)
        small = np.asarray(big.resize((max(1, int(w * sq)), LINE), Image.LANCZOS), np.float32) / 255
        x = (W - small.shape[1]) // 2
        out[y:y + LINE, x:x + small.shape[1]] = np.maximum(out[y:y + LINE, x:x + small.shape[1]], small)
        y += LINE
    assert y <= H - 4, "recap text too long: %r" % text[:40]
    rim = np.asarray(Image.fromarray((out * 255).astype(np.uint8)).filter(ImageFilter.MaxFilter(5))
                     .filter(ImageFilter.GaussianBlur(1)), np.float32) / 255
    return out, np.clip(rim * 1.6, 0, 1)


def compose(bg, text):
    t, rim = render(text)
    rgb = bg[..., :3] * (bg[..., 3:] > 0)
    rgb = rgb * (1 - rim[..., None])                        # dark rim
    rgb = rgb * (1 - t[..., None]) + 250 * t[..., None]      # white text
    alpha = np.where((bg[..., 3] > 0) | (rim > 0.3) | (t > 0.1), 255, 0)
    return np.dstack([np.clip(rgb, 0, 255), alpha]).astype(np.uint8)


def quantize(rgba):
    """-> (index image, 256 RGBA colours): index 0 see-through, the rest from the picture."""
    from PIL import Image
    opaque = rgba[..., 3] > 0
    im = Image.fromarray(rgba[..., :3]).quantize(255, method=Image.Quantize.MEDIANCUT, dither=Image.Dither.NONE)
    idx = np.asarray(im, np.uint8).astype(np.uint16) + 1
    idx[~opaque] = 0
    pal = np.array(im.getpalette()[:255 * 3], np.uint8).reshape(-1, 3)
    pal = np.vstack([pal, np.zeros((255 - len(pal), 3), np.uint8)]) if len(pal) < 255 else pal
    colours = [(0, 0, 0, 0)] + [(int(r), int(g), int(b), 255) for r, g, b in pal]
    return idx.astype(np.uint8), colours


def write(d, idx, colours):
    d = bytearray(d)
    ts, pal = tiles(bytes(d))
    for i, (u0, v0, u1, v1), (x0, y0) in LAYOUT:
        t, cur = ts[i]
        h, w = cur.shape
        ys = np.clip(np.arange(h) - v0 + y0, 0, H - 1)      # whole tile, edges repeat the page's neighbours
        xs = np.clip(np.arange(w) - u0 + x0, 0, W - 1)
        tile = idx[ys[:, None], xs[None, :]]
        if t["psm"] == 0:
            raw = vrm.swizzle8(tile.reshape(-1).tolist(), 256, 256)
        else:
            raw = tile.tobytes()
        d[t["off"]:t["off"] + len(raw)] = raw
    clut = vrm.unswizzle(colours)            # the same swap both ways
    for k, (r, g, b, a) in enumerate(clut):
        d[pal["off"] + 4 * k:pal["off"] + 4 * k + 4] = bytes((r, g, b, (a + 1) // 2))
    return bytes(d)


def apply(a, preview=None):
    datas = [a.read(n) for n in NAMES]
    bg = clean_background([page(d) for d in datas])
    for k, (name, d) in enumerate(zip(NAMES, datas)):
        rgba = compose(bg, TEXT[k])
        idx, colours = quantize(rgba)
        new = write(d, idx, colours)
        a.replace(name, new)
        if preview:
            from PIL import Image
            im = Image.new("RGBA", (W, H), (20, 20, 40, 255))
            im.alpha_composite(Image.fromarray(page(new)))
            im.convert("RGB").save(os.path.join(preview, "recap_%02d.png" % k))
    return len(NAMES)


def main(argv):
    from archive import Archives
    prev = argv[argv.index("--preview") + 1] if "--preview" in argv else None
    print(apply(Archives(), prev), "recap pages")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
