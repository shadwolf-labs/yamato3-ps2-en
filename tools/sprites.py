#!/usr/bin/env python3
"""
List the textured quads (sprites) stored as GS packets inside a script/data sub-file:
  ... TEX0 (2 words: TBP0 | TBW<<14 | PSM<<20 | TW<<26 | TH<<30, CBP..) , 6 0, RGBA (4 words),
  then 4 vertices of (u, v, 0, 0, x, y, 0, 1)  (u v in 1/16 texel, x y signed 1/16 pixel, centre origin).
  python -X utf8 -I tools/sprites.py SUBFILE [TBP ...]     e.g. dat/title.dat 1ac0 1a40
Prints offset, TBP, PSM, palette word, UV rectangle (texels) and XY rectangle (pixels).
"""
import os
import struct
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))


def sprites(d):
    out = []
    for p in range(0, len(d) - 0xA0, 4):
        lo, hi, six, z = struct.unpack_from("<4I", d, p)
        if six != 6 or z != 0 or (lo >> 24) not in (0x20, 0x21, 0x22, 0x23):
            continue
        verts = []
        q = p + 0x20
        for k in range(4):
            u, v, a, b, x, y, c, one = struct.unpack_from("<4I4i", d, q + 32 * k)
            if a or b or c or one != 1:
                break
            verts.append((u, v, x, y))
        if len(verts) != 4:
            continue
        us, vs = [t[0] for t in verts], [t[1] for t in verts]
        xs, ys = [t[2] for t in verts], [t[3] for t in verts]
        out.append({"off": p, "tbp": lo & 0x3FFF, "psm": (lo >> 20) & 0x3F, "tex0hi": hi,
                    "uv": (min(us) / 16, min(vs) / 16, max(us) / 16, max(vs) / 16),
                    "xy": (min(xs) / 16, min(ys) / 16, max(xs) / 16, max(ys) / 16)})
    return out


def main(argv):
    from archive import Archives
    d = Archives().read(argv[0])
    want = {int(t, 16) for t in argv[1:]}
    for s in sprites(d):
        if not want or s["tbp"] in want:
            print("%6x tbp %4x psm %2x hi %08x uv %5.1f %5.1f %5.1f %5.1f  xy %6.1f %6.1f %6.1f %6.1f" % (
                (s["off"], s["tbp"], s["psm"], s["tex0hi"]) + s["uv"] + s["xy"]))


if __name__ == "__main__":
    main(sys.argv[1:])
