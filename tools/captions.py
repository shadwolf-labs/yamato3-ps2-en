#!/usr/bin/env python3
"""
English crew-introduction captions (prologue: "通信長 相原 義一" etc., milestone 8).

The captions are 4-bit pictures uen/opt_a00a/b/d.vrm (256x252, three captions each: the first part of
caption k in rows 42k..42k+40, the rest in rows 128+42k..) and uen/opt_a00c.vrm (texture 1, 216x52, one
caption). The scenes dat/a00_04_h.dat and a00_05_h.dat draw them with ready-made GS packets (tools/sprites.py)
at GS address 0x3540 (0x35C0 for opt_a00c); several packet sets share the same rows (one set per picture
loaded there), so every packet of row k gets the same new place.

English caption: title small, name large (DejaVu Sans Bold Oblique), white, one line, right edge at x=RIGHT.
Two-piece captions use both pieces at full width (254 + 254 texels); the one-piece caption is squeezed
into its 214 texels and stretched back on screen.

  python -X utf8 tools/captions.py [--preview DIR]     (Pillow + numpy: no -I)
  from captions import apply; apply(archives)          inside tools/build.py
"""
import os
import struct
import sys

import numpy as np
from PIL import Image, ImageDraw, ImageFont

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import sprites  # noqa: E402
import vrm  # noqa: E402

TTF = os.path.join(HERE, "from_ps1", "fonts", "DejaVuSans-BoldOblique.ttf")
TITLE_PX, NAME_PX, GAP = 14, 24, 10
RIGHT = 410                 # screen x where captions end (Japanese: 380..430)
Y0, H = 282, 40             # screen rows of the caption line

# picture -> captions (title, name) by row; scenes that draw them
PICTURES = {
    "uen/opt_a00a.vrm": [("Comms Chief", "Yoshikazu Aihara"), ("Deputy Combat Chief", "Yasuo Nambu"),
                         ("Deputy Navigation Chief", "Kenjiro Ota")],
    "uen/opt_a00b.vrm": [("Ship's Doctor", "Sakezo Sado"), ("Multi-Purpose Analysis Robot", "Analyzer"),
                         ("Radar Chief / Life Group Chief", "Yuki Mori")],
    "uen/opt_a00d.vrm": [("Science Officer", "Shiro Sanada"), ("Combat Chief / Acting Captain", "Susumu Kodai")],
}
SINGLE = ("uen/opt_a00c.vrm", 1, ("Navigation Chief", "Daisuke Shima"))
SCENES = ["dat/a00_04_h.dat", "dat/a00_05_h.dat"]
TBP_ROWS, TBP_SINGLE = 0x3540, 0x35C0


def render(title, name, max_w=RIGHT - 12):
    """-> float array (H, width) 0..1, text white coverage, baseline shared; letters made smaller
    (down to 80 %) until the caption fits MAX_W."""
    for f in (1.0, 0.95, 0.9, 0.85, 0.8):
        img = _render(title, name, f)
        if img.shape[1] <= max_w:
            break
    return img


def _render(title, name, f):
    s = 4
    ft = ImageFont.truetype(TTF, int(TITLE_PX * s * f))
    fn = ImageFont.truetype(TTF, int(NAME_PX * s * f))
    wt = int(ft.getlength(title))
    wn = int(fn.getlength(name))
    w = wt + GAP * s + wn + 8 * s
    img = Image.new("L", (w, H * s), 0)
    d = ImageDraw.Draw(img)
    base = int(H * s * 0.75)
    d.text((4 * s, base), title, font=ft, fill=255, anchor="ls")
    d.text((4 * s + wt + GAP * s, base), name, font=fn, fill=255, anchor="ls")
    img = img.resize((w // s, H), Image.LANCZOS)
    return np.asarray(img, dtype=np.float32) / 255


def to_index(cov, pal):
    """Coverage 0..1 -> palette index: nearest grey among the opaque entries; 0 -> the see-through/black
    background entry the original uses most (index 14)."""
    greys = [(i, c[0]) for i, c in enumerate(pal[:14])]
    white = max(g for _, g in greys)
    out = np.full(cov.shape, 14, dtype=np.uint8)
    lv = np.array([g for _, g in greys], dtype=np.float32)
    ids = np.array([i for i, _ in greys], dtype=np.uint8)
    on = cov > 0.08
    want = cov[on] * white
    out[on] = ids[np.abs(want[:, None] - lv[None, :]).argmin(axis=1)]
    return out


def _tex4(d, t):
    raw = d[t["off"]:t["off"] + t["w"] * t["h"] // 2]
    a = np.frombuffer(raw, dtype=np.uint8)
    return np.stack([a & 15, a >> 4], axis=1).reshape(t["h"], t["w"]).copy()


def _put4(d, t, px):
    flat = px.reshape(-1, 2)
    d[t["off"]:t["off"] + t["w"] * t["h"] // 2] = (flat[:, 0] | (flat[:, 1] << 4)).astype(np.uint8).tobytes()


def _repoint(data, s, uv, xy):
    ou0, ov0, ou1, ov1 = s["uv"]
    ox0, oy0, ox1, oy1 = s["xy"]
    q = s["off"] + 0x20
    for k in range(4):
        u, v, _, _, x, y, _, _ = struct.unpack_from("<4I4i", data, q + 32 * k)
        nu = uv[0] if u / 16 == ou0 else uv[2]
        nv = uv[1] if v / 16 == ov0 else uv[3]
        nx = xy[0] if x / 16 == ox0 else xy[2]
        ny = xy[1] if y / 16 == oy0 else xy[3]
        struct.pack_into("<II", data, q + 32 * k, int(nu * 16), int(nv * 16))
        struct.pack_into("<ii", data, q + 32 * k + 16, int(nx * 16), int(ny * 16))


def apply(a, preview=None):
    piece_w = 254
    # pictures with rows
    for name, caps in PICTURES.items():
        d = bytearray(a.read(name))
        tex, pals = vrm.parse(bytes(d))
        t = tex[0]
        pal = vrm.colours(bytes(d), pals[0]["off"], 16)
        px = _tex4(d, t)
        px[:, :] = 14
        for k, (title, nm) in enumerate(caps):
            cov = render(title, nm)
            canvas = np.zeros((H, 2 * piece_w), dtype=np.float32)
            w = min(cov.shape[1], 2 * piece_w)
            canvas[:, 2 * piece_w - w:] = cov[:, cov.shape[1] - w:]
            idx = to_index(canvas, pal)
            px[42 * k:42 * k + H, 1:1 + piece_w] = idx[:, :piece_w]
            px[128 + 42 * k:128 + 42 * k + H, 1:1 + piece_w] = idx[:, piece_w:]
            # texture filtering reads one texel past each piece's edge: repeat the neighbour's column there
            px[42 * k:42 * k + H, 1 + piece_w] = idx[:, piece_w]
            px[128 + 42 * k:128 + 42 * k + H, 0] = idx[:, piece_w - 1]
            if preview:
                Image.fromarray((canvas * 255).astype(np.uint8)).save(os.path.join(preview, "%s_%d.png" % (
                    os.path.basename(name)[:-4], k)))
        _put4(d, t, px)
        a.replace(name, bytes(d))
    # the one-piece caption
    name, ti, (title, nm) = SINGLE
    d = bytearray(a.read(name))
    tex, pals = vrm.parse(bytes(d))
    t = tex[ti]
    pal = vrm.colours(bytes(d), [p for p in pals if p["w"] * p["h"] == 16][0]["off"], 16)
    cov = render(title, nm)
    disp_w = cov.shape[1]
    tw = t["w"] - 2
    img = Image.fromarray((cov * 255).astype(np.uint8)).resize((min(tw, disp_w), H), Image.LANCZOS)
    single = np.asarray(img, dtype=np.float32) / 255
    px = _tex4(d, t)
    px[:, :] = 14
    px[4:4 + H, 1:1 + single.shape[1]] = to_index(single, pal)
    _put4(d, t, px)
    a.replace(name, bytes(d))
    single_uv = (1, 4, 1 + single.shape[1], 4 + H)
    single_xy = (RIGHT - disp_w, Y0, RIGHT, Y0 + H)

    # the packets
    for scene in SCENES:
        data = bytearray(a.read(scene))
        for s in sprites.sprites(bytes(data)):
            if s["tbp"] == TBP_ROWS:
                v0 = s["uv"][1]
                second = v0 >= 126
                k = int(round(((v0 - 128) if second else v0) / 42))
                left = RIGHT - 2 * piece_w
                uv = (1, (128 if second else 0) + 42 * k, 1 + piece_w, (128 if second else 0) + 42 * k + H)
                xy = (left + (piece_w if second else 0), Y0, left + (2 * piece_w if second else piece_w), Y0 + H)
                _repoint(data, s, uv, xy)
            elif s["tbp"] == TBP_SINGLE:
                _repoint(data, s, single_uv, single_xy)
        a.replace(scene, bytes(data))


def main(argv):
    from archive import Archives
    prev = argv[argv.index("--preview") + 1] if "--preview" in argv else None
    if prev:
        os.makedirs(prev, exist_ok=True)
    apply(Archives(), prev)
    print("captions: done")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
