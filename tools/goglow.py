#!/usr/bin/env python3
"""
Game Over screens (dat/gameover.dat with vrm/gameover.vrm, dat/hgameove.dat with vrm/hefego.vrm): the
"-作戦失敗-" line is drawn twice: sharp, from the 4-bit word sheet at 0x2040 (rows 114-154, made English by
picwords, script/pictures/gameover.tsv and hgameove.tsv), and as a soft glow behind it, from the 8-bit
picture at 0x1BC0 (uv 2,2-252,56, drawn at x -132..118, y -27..27). This redraws the glow from the English
sharp line: sheet pixel (u, v) -> glow pixel (u + 8, v - 105), blurred (radius 3, gain 1.8: the values that
rebuild the original glow from the original Japanese line best, mean error 11/255 at that exact offset), each
brightness mapped to the nearest colour (green channel) of those the original glow uses.
Run after picwords (tools/build.py STEPS). (Pillow + numpy: no -I)
"""
import os
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(HERE, "ps2"))
import picwords  # noqa: E402
import vrm  # noqa: E402

FILES = ["vrm/gameover.vrm", "vrm/hefego.vrm"]
BAND = (114, 154, 2, 250)            # sharp line on the 0x2040 sheet: rows v0..v1, columns u0..u1
GLOW = (2, 56, 2, 252)               # glow on the 0x1BC0 picture: rows, columns
DU, DV = 8, -105                     # sheet -> glow offset
RADIUS, GAIN = 3, 1.8


def glow_of(sheet):
    from PIL import Image, ImageFilter
    v0, v1, u0, u1 = BAND
    src = np.zeros((256, 272), np.uint8)
    src[v0 + DV:v1 + DV, u0 + DU:u1 + DU] = (sheet[v0:v1, u0:u1].astype(np.float32) * 17).astype(np.uint8)
    b = np.asarray(Image.fromarray(src).filter(ImageFilter.GaussianBlur(RADIUS)), np.float32) * GAIN
    return np.clip(b, 0, 255)


def apply(a):
    n = 0
    for name in FILES:
        for place in picwords.copies(a, name):
            d = bytearray(a.read(place))
            tex, pals = vrm.parse(bytes(d))
            k = next(i for i, t in enumerate(tex) if t["id"] == 2 and t["psm"] == 0x13)
            t, pal = tex[k], vrm.palettes_for(bytes(d), tex, pals)[k]
            idx = np.frombuffer(bytes(d[t["off"]:t["off"] + t["w"] * t["h"]]), np.uint8).reshape(t["h"], t["w"]).copy()
            r0, r1, c0, c1 = GLOW
            used = sorted(set(idx[r0:r1, c0:c1].ravel().tolist()))
            used = [i for i in used if pal[i][3]] + [0]
            green = np.array([pal[i][1] if pal[i][3] else 0 for i in used], np.float32)
            want = glow_of(picwords.sheets(bytes(d))[0x2040][1])[r0:r1, c0:c1]
            new = np.array(used, np.uint8)[np.abs(want[..., None] - green[None, None, :]).argmin(-1)]
            idx[r0:r1, c0:c1] = new
            d[t["off"]:t["off"] + t["w"] * t["h"]] = idx.tobytes()
            a.replace(place, bytes(d))
            n += 1
    return n
