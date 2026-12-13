#!/usr/bin/env python3
"""
English title screens (game 2): dat/title2.dat + vrm/taitoru2.vrm (normal) and dat/title3.dat +
vrm/taitoru3.vrm (after clearing: teases game 3). See NOTES.md, "Title screen".

- Subtitle: vrm entry 15 (true 4-bit 256x166, GS 0x2740) holds the Japanese line as two halves,
  uv (2,2)-(252,80) drawn at x 70-320 and uv (4,86)-(254,164) at x 320-570 (y 158-236, three layers with
  different palettes). We draw the English on a 500x78 canvas (two lines) and cut it the same way.
- Menu words (atlases = vrm entries 0/1/2/4: 32-bit 128x64 entries holding 4-bit 256x256, GS 0x1AC0/0x1B40/
  0x1BC0/0x1CC0): each item = a solid layer + a glow layer, drawn centred on the item's 0. One-piece words are
  redrawn in their own rects; おまけ and 訓練 (pieces) get one rect each in freed space, other pieces zero-width.
- Copyright line (y 395-413): "(c)" + "東北新社" become one piece (original pixels) so the left "(c)" packet
  is free for "Translation by shadwolf-labs" on a new line below; the line moves up 8 px.
- Options header オプション (atlas 4 (110,62)-(202,78)): redrawn as "OPTIONS".
- English series title "SPACE BATTLESHIP YAMATO" above the ヤマト logo (as game 1; 1.1): the right "(c)" and
  "BANDAI" become one piece (original pixels, in the unused バンダイビジュアル spot of atlas 2) so the right
  "(c)" packet is free to draw the line (atlas 4, free band x 84..254 rows 145..161, squeezed to fit).
Packets are matched by (TBP, UV) (and XY where two share a UV), so title2 and title3 (same packets, other
order) take the same edits.

  python -X utf8 tools/title2.py [--preview DIR]      (Pillow + numpy: no -I)
  from title2 import apply; apply(archives)          inside tools/build.py
"""
import os
import struct
import sys

import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import sprites  # noqa: E402
import vrm  # noqa: E402

TTF = os.path.join(HERE, "from_ps1", "fonts", "DejaVuSans-Bold.ttf")
TTF_I = os.path.join(HERE, "from_ps1", "fonts", "DejaVuSans-BoldOblique.ttf")
SCREENS = [("dat/title2.dat", "vrm/taitoru2.vrm", ["Counterattack of the", "Dark Nebula Empire"]),
           ("dat/title3.dat", "vrm/taitoru3.vrm", ["Collapse of the", "Double Galaxies"])]
ATLAS = {0x1AC0: 0, 0x1B40: 1, 0x1BC0: 2, 0x1CC0: 4}   # GS address -> vrm entry (packed 4-bit 256x256)
SUB_TBP = 0x2740
SUB_HALVES = [((2, 2, 252, 80), 70), ((4, 86, 254, 164), 320)]   # (uv rect, screen x0); y 158/160
SUB_W, SUB_H, SUB_CX = 500, 78, 255      # canvas = screen x 70..570; Japanese centred at x ~325 (= 255)
LINE = 31                                # two lines in canvas rows 16..78 (screen 174..236), below 宇宙戦艦
CREDIT = "Translation by shadwolf-labs"
# menu items: English, solid layer (pieces, new rect or None = own first rect), glow layer (pieces, new rect)
#   piece = (tbp, uv x0, uv y0); a new rect = (tbp, x0, y0, x1, y1) in freed space
MENU = [
    ("New Game", [(0x1AC0, 2, 142)], None, [(0x1B40, 130, 130)], None),
    ("Continue", [(0x1AC0, 2, 166)], None, [(0x1B40, 130, 158)], None),
    ("Options", [(0x1AC0, 20, 190)], None, [(0x1B40, 130, 188)], None),
    ("Carry Over", [(0x1B40, 1, 149)], None, [(0x1B40, 1, 175)], None),
    ("Extras", [(0x1AC0, 122, 168), (0x1AC0, 238, 2), (0x1AC0, 122, 144)], (0x1BC0, 2, 174, 98, 198),
     [(0x1B40, 2, 86), (0x1B40, 50, 86), (0x1B40, 28, 86)], (0x1B40, 2, 86, 74, 112)),
    ("Training", [(0x1B40, 112, 84), (0x1B40, 112, 60)], (0x1AC0, 94, 212, 190, 236),
     [(0x1AC0, 196, 206), (0x1AC0, 226, 206)], (0x1AC0, 196, 206, 254, 232)),
]
MENU_PX = 17
GLOW_PAD = 3
# copyright line
COPY_C, TOHOKU = (0x1AC0, 192, 236), (0x1BC0, 94, 236)
MERGED = (0x1BC0, 2, 236)                # new home of "(c) 東北新社" (95 x 18): unused 松本零士／ spot
LEFT_C_X = 161                           # screen x of the left "(c)" (the other is at 279)
COPY_SHIFT = -8
CREDIT_RECT = (0x1CC0, 30, 126)          # free band in atlas 4 (x 29..255, rows 124..152)
CREDIT_Y, CREDIT_H, CREDIT_PX = 408, 14, 12
OPT_HEAD = (0x1CC0, 110, 62, 202, 78)
# English series title (1.1)
SERIES = "SPACE BATTLESHIP YAMATO"
SERIES_PX, SERIES_H, SERIES_W = 12, 16, 170
SERIES_RECT = (0x1CC0, 84, 145)          # free band in atlas 4 (x 84..254, rows 143..170)
SERIES_X, SERIES_Y = 391, 24             # centre x over ヤマト (screen x 260..522, top y 41)
BANDAI = (0x1BC0, 2, 200)                # 98 x 14, drawn at x 301, y 397
RIGHT_C_X = 279
C_BANDAI = (0x1BC0, 2, 216)              # new home of "(c) BANDAI" (120 x 18): unused バンダイビジュアル spot


# ---------------------------------------------------------------- pictures
def atlas_get(vr, tex, k):
    t = tex[k]
    return np.array(vrm.unswizzle4(vr[t["off"]:t["off"] + t["w"] * t["h"] * 4], 256, 256),
                    dtype=np.uint8).reshape(256, 256)


def atlas_put(vr, tex, k, a):
    t = tex[k]
    vr[t["off"]:t["off"] + t["w"] * t["h"] * 4] = vrm.swizzle4([int(v) for v in a.ravel()], 256, 256)


def sub_get(vr, t):
    raw = np.frombuffer(bytes(vr[t["off"]:t["off"] + t["w"] * t["h"] // 2]), np.uint8)
    idx = np.empty(t["w"] * t["h"], np.uint8)
    idx[0::2], idx[1::2] = raw & 15, raw >> 4
    return idx.reshape(t["h"], t["w"])


def sub_put(vr, t, idx):
    f = idx.ravel()
    vr[t["off"]:t["off"] + t["w"] * t["h"] // 2] = (f[0::2] | (f[1::2] << 4)).astype(np.uint8).tobytes()


def text_mask(text, px, height, ttf=TTF, width=None):
    """-> float (height, w) 0..1, white text, capitals centred vertically (drawn 8x, scaled down)."""
    font = ImageFont.truetype(ttf, px * 8)
    box = font.getbbox(text)
    cap = font.getbbox("H")
    big = Image.new("L", (box[2] - box[0] + 32, height * 8), 0)
    ImageDraw.Draw(big).text((16 - box[0], (height * 8 - (cap[3] - cap[1])) // 2 - cap[1]), text,
                             font=font, fill=255)
    w = big.width // 8
    if width and w > width:
        w = width                                       # squeeze to fit
    small = big.resize((w, height), Image.LANCZOS)
    m = np.asarray(small, dtype=np.float32) / 255
    cols = np.where(m.max(0) > 0.02)[0]
    return m[:, max(0, cols[0] - 1):cols[-1] + 2]


def glow_of(m, pad, strength=1.0):
    h, w = m.shape
    c = np.zeros((h + 2 * pad, w + 2 * pad), np.float32)
    c[pad:pad + h, pad:pad + w] = m
    im = Image.fromarray((c * 255).astype(np.uint8)).filter(ImageFilter.MaxFilter(3)).filter(
        ImageFilter.GaussianBlur(1.6))
    g = np.asarray(im, dtype=np.float32) / 255
    return np.clip(g / max(g.max(), 1e-6) * strength, 0, 1)


def levels(m, top):
    return np.clip(np.round(m * top), 0, top).astype(np.uint8)


def subtitle_canvas(lines):
    """500 x 78 index picture of the two-line subtitle, centred on SUB_CX."""
    px = 25
    while True:
        ms = [text_mask(t, px, LINE) for t in lines]
        if max(m.shape[1] for m in ms) <= SUB_W - 20:
            break
        px -= 1
    canvas = np.zeros((SUB_H, SUB_W), np.float32)
    for i, m in enumerate(ms):
        x0 = max(0, min(SUB_W - m.shape[1], SUB_CX - m.shape[1] // 2))
        y0 = 16 + i * LINE
        canvas[y0:y0 + LINE, x0:x0 + m.shape[1]] = np.maximum(canvas[y0:y0 + LINE, x0:x0 + m.shape[1]], m)
    return levels(canvas, 15)


# ---------------------------------------------------------------- packets
def set_packet(d, off, tbp=None, uv=None, xy=None):
    lo = struct.unpack_from("<I", d, off)[0]
    if tbp is not None:
        struct.pack_into("<I", d, off, (lo & ~0x3FFF) | tbp)
    q = off + 0x20
    verts = [list(struct.unpack_from("<4I4i", d, q + 32 * k)) for k in range(4)]
    us, vs = sorted({v[0] for v in verts}), sorted({v[1] for v in verts})
    xs, ys = sorted({v[4] for v in verts}), sorted({v[5] for v in verts})
    for k, v in enumerate(verts):
        if uv is not None:
            v[0] = int(uv[0] * 16) if v[0] == us[0] else int(uv[2] * 16)
            v[1] = int(uv[1] * 16) if v[1] == vs[0] else int(uv[3] * 16)
        if xy is not None:
            v[4] = int(xy[0] * 16) if v[4] == xs[0] else int(xy[2] * 16)
            v[5] = int(xy[1] * 16) if v[5] == ys[0] else int(xy[3] * 16)
        struct.pack_into("<4I4i", d, q + 32 * k, *v)


def find(packets, tbp, u, v, x=None):
    return [p for p in packets if p["tbp"] == tbp and p["psm"] == 20 and abs(p["uv"][0] - u) < 1
            and abs(p["uv"][1] - v) < 1 and (x is None or abs(p["xy"][0] - x) < 1)]


def apply_screen(a, dat, vname, lines, preview=None):
    d = bytearray(a.read(dat))
    vr = bytearray(a.read(vname))
    tex, _ = vrm.parse(bytes(vr))
    packets = sprites.sprites(bytes(d))
    atl = {tbp: atlas_get(vr, tex, k) for tbp, k in ATLAS.items()}
    orig = {tbp: v.copy() for tbp, v in atl.items()}
    changed = 0

    # subtitle
    t = tex[15]
    sub = np.zeros_like(sub_get(vr, t))     # only the subtitle lives in this picture
    canvas = subtitle_canvas(lines)
    for (u0, v0, u1, v1), sx in SUB_HALVES:
        sub[v0:v1, u0:u1] = canvas[:v1 - v0, sx - 70:sx - 70 + (u1 - u0)]
    sub_put(vr, t, sub)

    # menu words
    for text, solid, solid_new, glow, glow_new in MENU:
        for pieces, new, is_glow in ((solid, solid_new, False), (glow, glow_new, True)):
            found = [find(packets, tbp, u, v) for tbp, u, v in pieces]
            assert all(found), (dat, text, pieces, [len(f) for f in found])
            first = found[0][0]
            if new is None:
                tbp = pieces[0][0]
                u0, v0, u1, v1 = (int(c) for c in first["uv"])
            else:
                tbp, u0, v0, u1, v1 = new
            top = int(orig[pieces[0][0]][int(first["uv"][1]):int(first["uv"][3]),
                                         int(first["uv"][0]):int(first["uv"][2])].max())
            h = v1 - v0
            if is_glow:
                m = text_mask(text, MENU_PX, h - 2 * GLOW_PAD, width=u1 - u0 - 2 * GLOW_PAD)
                pic = levels(glow_of(m, GLOW_PAD), top)
            else:
                m = text_mask(text, MENU_PX, h, width=u1 - u0)
                pic = levels(m, top)
            w = pic.shape[1]
            for (ptbp, pu, pv), f in zip(pieces, found):      # free the Japanese pieces
                uv = f[0]["uv"]
                atl[ptbp][int(uv[1]):int(uv[3]), int(uv[0]):int(uv[2])] = 0
            atl[tbp][v0:v1, u0:u1] = 0
            atl[tbp][v0:v0 + pic.shape[0], u0:u0 + w] = pic
            # where the Japanese item was centred vertically: keep its y; centre the English on x 0
            for k, f in enumerate(found):
                for p in f:
                    y0 = (p["xy"][1] + p["xy"][3]) / 2 - h / 2 if new is not None else p["xy"][1]
                    if k == 0:
                        set_packet(d, p["off"], tbp=tbp, uv=(u0, v0, u0 + w, v0 + pic.shape[0]),
                                   xy=(-(w // 2), y0, w - w // 2, y0 + pic.shape[0]))
                    else:
                        set_packet(d, p["off"], xy=(0, 0, 0, 0))
                    changed += 1

    # copyright line: merge "(c) 東北新社", the left "(c)" packet shows our credit
    ct, cu, cv = COPY_C
    tt, tu, tv = TOHOKU
    mt, mu, mv = MERGED
    c_pix = orig[ct][cv:cv + 18, cu:cu + 18]
    t_pix = orig[tt][tv:tv + 18, tu:tu + 72]
    atl[mt][mv:mv + 18, mu:mu + 18] = c_pix
    atl[mt][mv:mv + 18, mu + 23:mu + 95] = t_pix
    tohoku = find(packets, tt, tu, tv)
    assert tohoku, dat
    for p in tohoku:
        x0, y0 = p["xy"][0] - 23, p["xy"][1]
        set_packet(d, p["off"], tbp=mt, uv=(mu, mv, mu + 95, mv + 18), xy=(x0, y0 + COPY_SHIFT, x0 + 95, y0 + 18 + COPY_SHIFT))
    for p in [p for p in packets if p["psm"] == 20 and 390 <= p["xy"][1] <= 400 and p not in tohoku]:
        if abs(p["xy"][0] - LEFT_C_X) < 1 and p["tbp"] == ct:
            continue
        x0, y0, x1, y1 = p["xy"]
        set_packet(d, p["off"], xy=(x0, y0 + COPY_SHIFT, x1, y1 + COPY_SHIFT))
    # "(c) BANDAI" as one piece: the right "(c)" packet draws the English series title above the logo
    bt, bu, bv = BANDAI
    nt, nu, nv = C_BANDAI
    band = find(packets, bt, bu, bv)
    right = find(packets, ct, cu, cv, RIGHT_C_X)
    assert len(band) == 1 and len(right) == 1, (dat, band, right)
    bx0, by0 = int(band[0]["xy"][0]), int(band[0]["xy"][1])
    strip = np.zeros((18, bx0 + 98 - RIGHT_C_X), np.uint8)
    strip[:, :18] = c_pix
    strip[by0 - 395:by0 - 395 + 14, bx0 - RIGHT_C_X:] = orig[bt][bv:bv + 14, bu:bu + 98]
    atl[nt][nv:nv + 18, 0:168] = 0                     # clear the unused バンダイビジュアル
    atl[nt][nv:nv + 18, nu:nu + strip.shape[1]] = strip
    set_packet(d, band[0]["off"], tbp=nt, uv=(nu, nv, nu + strip.shape[1], nv + 18),
               xy=(RIGHT_C_X, 395 + COPY_SHIFT, RIGHT_C_X + strip.shape[1], 413 + COPY_SHIFT))
    m = text_mask(SERIES, SERIES_PX, SERIES_H, width=SERIES_W)
    pic = levels(m, int(c_pix.max()))
    st, su, sv = SERIES_RECT
    assert not atl[st][sv - 2:sv + SERIES_H + 2, su - 2:su + pic.shape[1] + 2].any(), "series spot not free"
    atl[st][sv:sv + SERIES_H, su:su + pic.shape[1]] = pic
    x0 = SERIES_X - pic.shape[1] // 2
    set_packet(d, right[0]["off"], tbp=st, uv=(su, sv, su + pic.shape[1], sv + SERIES_H),
               xy=(x0, SERIES_Y, x0 + pic.shape[1], SERIES_Y + SERIES_H))

    left = find(packets, ct, cu, cv, LEFT_C_X)
    assert len(left) == 1, (dat, left)
    top = int(c_pix.max())
    m = text_mask(CREDIT, CREDIT_PX, CREDIT_H)
    pic = levels(m, top)
    rt, ru, rv = CREDIT_RECT
    atl[rt][rv:rv + CREDIT_H, ru:ru + pic.shape[1]] = pic
    x0 = 320 - pic.shape[1] // 2
    set_packet(d, left[0]["off"], tbp=rt, uv=(ru, rv, ru + pic.shape[1], rv + CREDIT_H),
               xy=(x0, CREDIT_Y, x0 + pic.shape[1], CREDIT_Y + CREDIT_H))

    # options header
    ot, u0, v0, u1, v1 = OPT_HEAD
    top = int(orig[ot][v0:v1, u0:u1].max())
    m = text_mask("OPTIONS", 14, v1 - v0, ttf=TTF_I, width=u1 - u0)
    atl[ot][v0:v1, u0:u1] = 0
    atl[ot][v0:v1, u0:u0 + m.shape[1]] = levels(m, top)

    for tbp, k in ATLAS.items():
        atlas_put(vr, tex, k, atl[tbp])
    if preview:
        os.makedirs(preview, exist_ok=True)
        tag = os.path.basename(dat)[:-4]
        for tbp, k in ATLAS.items():
            Image.fromarray(atl[tbp] * 17).resize((512, 512), Image.NEAREST).save(
                os.path.join(preview, "%s_atlas%d.png" % (tag, k)))
        Image.fromarray(sub_get(vr, t) * 17).save(os.path.join(preview, "%s_sub.png" % tag))
    a.replace(dat, bytes(d))
    a.replace(vname, bytes(vr))
    return changed


def apply(a, preview=None):
    return sum(apply_screen(a, dat, vname, lines, preview) for dat, vname, lines in SCREENS)


def main(argv):
    from archive import Archives
    a = Archives()
    pv = argv[argv.index("--preview") + 1] if "--preview" in argv else None
    print(apply(a, pv), "title packets changed")


if __name__ == "__main__":
    main(sys.argv[1:])
