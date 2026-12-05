#!/usr/bin/env python3
"""
English subtitle for the title screen (milestone 6).

The title screen (dat/title.dat, pictures vrm/taitoru.vrm) builds the subtitle イスカンダルへの追憶 from ten
letter pieces in three layers (see NOTES.md, "Title screen"):
  A  solid letters, 3 drawing packets each (two still copies, one moved by the fly-in animation),
  B  outlined letters, 1 packet each,
  G  two soft "glow" strips behind the whole line.
The pictures are 4-bit, stored as 32-bit textures (tools/vrm.py decode_packed4); entry 0 (GS address 0x1AC0)
and entry 1 (0x1B40) hold the letters. The packets (tools/sprites.py) give each piece's place in the picture
(UV) and on screen (XY, 640 wide).

This tool draws the English line (DejaVu Sans Bold) as one picture, cuts it into ten pieces that keep the
Japanese pieces' screen columns (so the fly-in still reads left to right), finds room for the pieces in the
freed picture space, and rewrites the packets' UV and XY; the glow strips are redrawn in place.

  python -X utf8 tools/title.py [--preview OUT.png]      (Pillow + numpy: no -I)
  from title import apply; apply(archives)              inside tools/build.py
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

TEXT = "Reminiscences of Iscandar"
TTF = os.path.join(HERE, "from_ps1", "fonts", "DejaVuSans-Bold.ttf")
TBP = {0x1AC0: 0, 0x1B40: 1, 0x1BC0: 2, 0x1CC0: 3, 0x37C0: 14}   # GS address -> vrm entry (4-bit atlases)
SPARE = 0x37C0      # entry 14: one ring picture in rows 162..244; rows 0..161 empty (tried last)
# Japanese pieces, left to right: (GS address, UV rect) of set A (solid) and set B (outline)
SET_A = [(0x1AC0, (118, 142)), (0x1AC0, (50, 178)), (0x1AC0, (122, 176)), (0x1AC0, (226, 206)),
         (0x1AC0, (82, 142)), (0x1AC0, (84, 178)), (0x1AC0, (212, 234)), (0x1AC0, (190, 206)),
         (0x1AC0, (2, 142)), (0x1AC0, (42, 142))]
SET_B = [(0x1AC0, (70, 208)), (0x1B40, (138, 118)), (0x1B40, (2, 60)), (0x1B40, (2, 94)),
         (0x1AC0, (30, 208)), (0x1B40, (176, 118)), (0x1AC0, (2, 180)), (0x1B40, (216, 118)),
         (0x1AC0, (102, 208)), (0x1AC0, (146, 208))]
GLOW = [(0x1B40, (2, 2)), (0x1B40, (126, 60))]
# title menu words: (English, [pieces drawn with the English], [pieces hidden]); the pieces are drawn centred
# on the menu line by the game, so the English is centred on 0
MENU = [("Options", [(0x1B40, (14, 150))], []),
        ("New Game", [(0x1B40, (136, 150))], []),
        ("Continue", [(0x1B40, (66, 128))], [(0x1B40, (212, 150))])]     # つづき + から (shared with はじめから)
MENU_H = 20
MENU_PX = 17                            # font size of the menu words
# copyright line "(c) 東北新社 (c) BANDAI 2004" (y 395..413): "BANDAI" and "2004" become one piece (the
# original pixels, copied), the freed "2004" packet shows our credit on a new line below; the line moves up
CREDIT = "Translation by shadwolf-labs"
BANDAI, YEAR = (0x1BC0, (2, 200)), (0x1BC0, (102, 200))
# English series title above the logo: "(c)" + "東北新社" become one piece (original pixels), and the left
# "(c)" packet (x 161) draws the English line instead
SERIES = "SPACE BATTLESHIP YAMATO"
TOHOKU, COPY_C = (0x1BC0, (94, 236)), (0x1AC0, (192, 236))
SERIES_Y, SERIES_H, SERIES_PX, SERIES_X = 30, 16, 13, 400     # centre x over ヤマト (x ~265-520)
COPYRIGHT_SHIFT = -8                     # copyright line moves up (old y 395..413)
CREDIT_Y, CREDIT_H, CREDIT_PX = 408, 14, 12
REF_HI = 0x20070CC6                     # the packets of the finished title (still)
COLS = [137, 168, 203, 236, 267, 302, 338, 381, 420, 460, 501]   # screen columns of the ten pieces
LINE_H = 28                             # piece height (pixels)
LINE_MID = 197                          # screen y of the line's middle (Japanese line 178..217)


def _near(uv, at):
    return abs(uv[0] - at[0]) <= 2 and abs(uv[1] - at[1]) <= 2


def render(width, height):
    """-> (fill, outline, glow-source) float arrays (height, width) 0..1 of the English line."""
    font = ImageFont.truetype(TTF, 200)
    box = font.getbbox(TEXT)
    big = Image.new("L", (box[2] - box[0] + 32, box[3] - box[1] + 32), 0)
    ImageDraw.Draw(big).text((16 - box[0], 16 - box[1]), TEXT, font=font, fill=255)
    ink_h = height - 8                  # room for the outline
    scale = ink_h / (box[3] - box[1])
    w = int((box[2] - box[0]) * scale)
    squeeze = min(1.0, (width - 6) / w)
    small = big.resize((int(big.width * scale * squeeze), int(big.height * scale)), Image.LANCZOS)
    fill = Image.new("L", (width, height), 0)
    fill.paste(small, ((width - small.width) // 2, (height - small.height) // 2))
    f = np.asarray(fill, dtype=np.float32) / 255
    grown = np.asarray(fill.filter(ImageFilter.MaxFilter(5)), dtype=np.float32) / 255
    soft = np.asarray(Image.fromarray((grown * 255).astype(np.uint8)).filter(ImageFilter.GaussianBlur(0.7)),
                      dtype=np.float32) / 255
    outline = np.clip(soft - f * 0.85, 0, 1)
    return f, outline, squeeze


def render_label(text, height, px=MENU_PX):
    """-> float array (height, width) 0..1: one menu word, white, anti-aliased."""
    font = ImageFont.truetype(TTF, px * 8)
    box = font.getbbox(text)
    big = Image.new("L", (box[2] - box[0] + 32, height * 8), 0)
    cap = font.getbbox("H")
    ImageDraw.Draw(big).text((16 - box[0], (height * 8 - (cap[3] - cap[1])) // 2 - cap[1]), text, font=font, fill=255)
    small = big.resize((big.width // 8, height), Image.LANCZOS)
    return np.asarray(small, dtype=np.float32) / 255


def apply(a, preview=None):
    title = bytearray(a.read("dat/title.dat"))
    vr = bytearray(a.read("vrm/taitoru.vrm"))
    tex, _ = vrm.parse(bytes(vr))
    atl = {}
    for tbp, ti in TBP.items():
        t = tex[ti]
        vals = vrm.unswizzle4(bytes(vr[t["off"]:t["off"] + t["w"] * t["h"] * 4]), t["w"] * 2, t["h"] * 4)
        atl[tbp] = np.array(vals, dtype=np.uint8).reshape(t["h"] * 4, t["w"] * 2)
    S = sprites.sprites(bytes(title))

    def packets(tbp, at):
        return [s for s in S if s["tbp"] == tbp and _near(s["uv"], at)]

    # pixel levels of the originals (palette index 15 is see-through in some palettes)
    def top(sets):
        m = 0
        for tbp, at in sets:
            for s in packets(tbp, at):
                u0, v0, u1, v1 = map(int, s["uv"])
                m = max(m, int(atl[tbp][v0:v1, u0:u1].max()))
        return m
    top_a, top_b, top_g = top(SET_A), top(SET_B), top(GLOW)
    menu_sets = [p for _, draw, hide in MENU for p in draw + hide]
    # copyright: copy "BANDAI" .. "2004" as they appear on screen, before the old pixels are freed
    (bp,), (yp,) = packets(*BANDAI), packets(*YEAR)
    tp = packets(*TOHOKU)[0]
    cp = min(packets(*COPY_C), key=lambda s_: s_["xy"][0])     # the "(c)" before 東北新社
    tx0, ty0, tx1, ty1 = map(int, tp["xy"])
    cx0 = int(cp["xy"][0])
    tstrip = np.zeros((ty1 - ty0, tx1 - cx0), dtype=np.uint8)
    for s_ in (cp, tp):
        u0, v0, u1, v1 = map(int, s_["uv"])
        x0_, y0_ = int(s_["xy"][0]) - cx0, int(s_["xy"][1]) - ty0
        tstrip[y0_:y0_ + v1 - v0, x0_:x0_ + u1 - u0] = atl[s_["tbp"]][v0:v1, u0:u1]
    bx0, by0, bx1, by1 = map(int, bp["xy"])
    yx1 = int(yp["xy"][2])
    strip = np.zeros((by1 - by0, yx1 - bx0), dtype=np.uint8)
    for s_ in (bp, yp):
        u0, v0, u1, v1 = map(int, s_["uv"])
        x0_, y0_ = int(s_["xy"][0]) - bx0, int(s_["xy"][1]) - by0
        strip[y0_:y0_ + v1 - v0, x0_:x0_ + u1 - u0] = atl[s_["tbp"]][v0:v1, u0:u1]
    top_c = int(strip.max())
    top_m = top(menu_sets)

    # free the old pieces, mark what must stay
    replaced = set()
    for tbp, at in SET_A + SET_B + menu_sets + [BANDAI, YEAR, TOHOKU]:
        for s in packets(tbp, at):
            replaced.add(s["off"])
            u0, v0, u1, v1 = map(int, s["uv"])
            atl[tbp][v0:v1, u0:u1] = 0
    busy = {}
    for tbp in TBP:
        m = atl[tbp] > 0
        for s in S:
            if s["tbp"] == tbp and s["off"] not in replaced:
                u0, v0, u1, v1 = map(int, s["uv"])
                m[v0:v1, u0:u1] = True
        busy[tbp] = np.asarray(Image.fromarray(m.astype(np.uint8) * 255).filter(ImageFilter.MaxFilter(3))) > 0

    width = COLS[-1] - COLS[0]
    fill, outline, squeeze = render(width, LINE_H)
    y0 = LINE_MID - LINE_H // 2

    def place(w, h, tbps=tuple(TBP)):       # SPARE is last: used only when the others are full
        for tbp in tbps:
            m = busy[tbp]
            for v in range(0, 256 - h + 1):
                for u in range(0, 256 - w + 1):
                    if not m[v:v + h, u:u + w].any():
                        m[v:v + h, u:u + w] = True
                        return tbp, u, v
        best = {}
        for tbp in TBP:
            m = busy[tbp]
            for v in range(0, 256 - h + 1):
                row = ~m[v:v + h].any(axis=0)
                run = r = 0
                for f in row:
                    r = r + 1 if f else 0
                    run = max(run, r)
                best[hex(tbp)] = max(best.get(hex(tbp), 0), run)
        raise SystemExit("title: no room in the pictures for a %dx%d piece (widest free: %s)" % (w, h, best))

    # Each letter has a still packet per layer (palette); the animated copy (drawn relative to an origin that
    # the animation moves) is tied to the still copy of its layer. The Japanese layers sit a few pixels apart,
    # by a different amount per letter (letter shapes); the English pieces get one offset per layer (median).
    moves = []      # (packet, new tbp, new uv rect, new xy rect)
    for sets, img, cap in ((SET_A, fill, top_a), (SET_B, outline, top_b)):
        groups = [packets(tbp, at) for tbp, at in sets]
        refs = [next(s for s in pk if s["tex0hi"] == REF_HI and s["xy"][0] > 0) for pk in groups]
        layer = {}
        for pk, ref in zip(groups, refs):
            for s in pk:
                if s["xy"][0] > 0:
                    layer.setdefault(s["tex0hi"], []).append((s["xy"][0] - ref["xy"][0], s["xy"][1] - ref["xy"][1]))
        layer = {k: (float(np.median([d[0] for d in v])), float(np.median([d[1] for d in v]))) for k, v in layer.items()}
        order = sorted(range(10), key=lambda i: -(COLS[i + 1] - COLS[i]))
        for i in order:
            pk = groups[i]
            w = COLS[i + 1] - COLS[i]
            ntbp, u, v = place(w, LINE_H)
            piece = img[:, COLS[i] - COLS[0]:COLS[i + 1] - COLS[0]]
            atl[ntbp][v:v + LINE_H, u:u + w] = np.rint(piece * cap).astype(np.uint8)
            still = {}
            for s in pk:
                if s["xy"][0] > 0:
                    dx, dy = layer[s["tex0hi"]]
                    still[s["tex0hi"]] = (s, (COLS[i] + dx, y0 + dy))
                    moves.append((s, ntbp, (u, v, u + w, v + LINE_H),
                                  (COLS[i] + dx, y0 + dy, COLS[i + 1] + dx, y0 + LINE_H + dy)))
            for s in pk:
                if s["xy"][0] <= 0:      # animated: same place relative to its origin as the still copy
                    st, (nx, ny) = still[s["tex0hi"]]
                    ox, oy = st["xy"][0] - s["xy"][0], st["xy"][1] - s["xy"][1]
                    moves.append((s, ntbp, (u, v, u + w, v + LINE_H),
                                  (nx - ox, ny - oy, nx - ox + w, ny - oy + LINE_H)))

    # menu words
    for text, draw, hide in MENU:
        img = render_label(text, MENU_H)
        w = img.shape[1]
        ntbp, u, v = place(w, MENU_H)
        atl[ntbp][v:v + MENU_H, u:u + w] = np.rint(img * top_m).astype(np.uint8)
        for tbp, at in draw:
            for s in packets(tbp, at):
                yy = s["xy"][1]
                moves.append((s, ntbp, (u, v, u + w, v + MENU_H), (-(w // 2), yy, w - w // 2, yy + MENU_H)))
        for tbp, at in hide:            # nothing drawn: a sprite with no width
            for s in packets(tbp, at):
                moves.append((s, ntbp, (u, v, u, v + MENU_H), (0, s["xy"][1], 0, s["xy"][3])))

    # copyright line up, our credit below it
    shift = COPYRIGHT_SHIFT
    ntbp, u, v = place(strip.shape[1], strip.shape[0])
    atl[ntbp][v:v + strip.shape[0], u:u + strip.shape[1]] = strip
    moves.append((bp, ntbp, (u, v, u + strip.shape[1], v + strip.shape[0]),
                  (bx0, by0 + shift, yx1, by1 + shift)))
    for s_ in S:
        if s_["off"] not in (bp["off"], yp["off"], tp["off"], cp["off"]) and s_["xy"][1] >= 390 and s_["xy"][3] <= 415                 and s_["tex0hi"] == bp["tex0hi"]:
            moves.append((s_, s_["tbp"], s_["uv"], (s_["xy"][0], s_["xy"][1] + shift,
                                                    s_["xy"][2], s_["xy"][3] + shift)))
    ntbp, u, v = place(tstrip.shape[1], tstrip.shape[0])
    atl[ntbp][v:v + tstrip.shape[0], u:u + tstrip.shape[1]] = tstrip
    moves.append((tp, ntbp, (u, v, u + tstrip.shape[1], v + tstrip.shape[0]),
                  (cx0, ty0 + shift, tx1, ty1 + shift)))
    img = render_label(SERIES, SERIES_H, SERIES_PX)
    w = img.shape[1]
    ntbp, u, v = place(w, SERIES_H, (SPARE,))
    atl[ntbp][v:v + SERIES_H, u:u + w] = np.rint(img * top_c).astype(np.uint8)
    moves.append((cp, ntbp, (u, v, u + w, v + SERIES_H),
                  (SERIES_X - w // 2, SERIES_Y, SERIES_X - w // 2 + w, SERIES_Y + SERIES_H)))
    img = render_label(CREDIT, CREDIT_H, CREDIT_PX)
    w = img.shape[1]
    ntbp, u, v = place(w, CREDIT_H)
    atl[ntbp][v:v + CREDIT_H, u:u + w] = np.rint(img * top_c).astype(np.uint8)
    moves.append((yp, ntbp, (u, v, u + w, v + CREDIT_H), (320 - w // 2, CREDIT_Y, 320 - w // 2 + w, CREDIT_Y + CREDIT_H)))

    # glow strips: blur of the (grown) English line, drawn where the strips sit on screen
    for tbp, at in GLOW:
        for s in packets(tbp, at):
            u0, v0, u1, v1 = map(int, s["uv"])
            x0, gy0, x1, gy1 = map(int, s["xy"])
            canvas = np.zeros((gy1 - gy0, x1 - x0), dtype=np.float32)
            lx0, ly0 = COLS[0] - x0, y0 - gy0
            src = np.maximum(fill, outline)
            sx0, sy0 = max(0, -lx0), max(0, -ly0)
            ex, ey = min(src.shape[1], canvas.shape[1] - lx0), min(src.shape[0], canvas.shape[0] - ly0)
            canvas[ly0 + sy0:ly0 + ey, lx0 + sx0:lx0 + ex] = src[sy0:ey, sx0:ex]
            g = Image.fromarray((canvas * 255).astype(np.uint8)).filter(ImageFilter.MaxFilter(3))
            g = np.asarray(g.filter(ImageFilter.GaussianBlur(3)), dtype=np.float32) / 255
            g = g / max(g.max(), 1e-6)
            atl[tbp][v0:v1, u0:u1] = np.rint(g * top_g).astype(np.uint8)

    # rewrite the packets
    for s, ntbp, uv, xy in moves:
        lo = struct.unpack_from("<I", title, s["off"])[0]
        struct.pack_into("<I", title, s["off"], (lo & ~0x3FFF) | ntbp)
        ou0, ov0, ou1, ov1 = s["uv"]
        ox0, oy0, ox1, oy1 = s["xy"]
        q = s["off"] + 0x20
        for k in range(4):
            u, v, _, _, x, y, _, _ = struct.unpack_from("<4I4i", title, q + 32 * k)
            nu = uv[0] if u / 16 == ou0 else uv[2]
            nv = uv[1] if v / 16 == ov0 else uv[3]
            nx = xy[0] if x / 16 == ox0 else xy[2]
            ny = xy[1] if y / 16 == oy0 else xy[3]
            struct.pack_into("<II", title, q + 32 * k, int(nu * 16), int(nv * 16))
            struct.pack_into("<ii", title, q + 32 * k + 16, int(nx * 16), int(ny * 16))

    for tbp, ti in TBP.items():
        t = tex[ti]
        packed = vrm.swizzle4(atl[tbp].flatten().tolist(), t["w"] * 2, t["h"] * 4)
        vr[t["off"]:t["off"] + len(packed)] = packed
    a.replace("dat/title.dat", bytes(title))
    a.replace("vrm/taitoru.vrm", bytes(vr))
    if preview:
        grey = np.arange(16, dtype=np.uint8) * 17
        Image.fromarray(np.hstack([grey[atl[0x1AC0]], grey[atl[0x1B40]]])).save(preview)
    return squeeze


def main(argv):
    from archive import Archives
    a = Archives()
    prev = argv[argv.index("--preview") + 1] if "--preview" in argv else None
    sq = apply(a, prev)
    print("title: English subtitle placed (letters narrowed to %.0f%%)" % (sq * 100))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
