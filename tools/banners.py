#!/usr/bin/env python3
"""
Mission-order banners (milestone 8): vrm/seyoa01-13.vrm, vrm/seyod00-03.vrm, one per battle, shown at the top
right during the battle ("指示に従い訓練を終了せよ!!").

Each file holds one 4-bit picture, 256 x 110, stored plainly (not swizzled), grey palette (index 0
see-through, 15 white). The text line is cut in two: its first part on rows 2-19 ending at x 254 (right
side of the picture), its second part on rows 28-45 from x 2 (left side); the underlines (rows 22-24 and
48-50) and the dark backing strips (rows 54-79 and 82-107) follow the same cut. The start of the first part
changes with the length of the line (the game draws from there; how it knows is not known), so the English
is right-aligned and kept inside the Japanese line's width: underlines and backing are kept as they are.
The game drops a few pixels at the cut, so the English is cut at a word space near it, with blank margins.

  python -X utf8 tools/banners.py [--preview OUT.png]       (Pillow + numpy: no -I)
  from banners import apply; apply(archives)                in tools/build.py
"""
import os
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(HERE, "ps2"))
import picwords  # noqa: E402
import vrm  # noqa: E402

# wording follows the objectives on the fleet screen's map info (script/en/organize.json)
TEXT = {
    "vrm/seyoa01.vrm": "Follow orders and finish the training!!",
    "vrm/seyoa02.vrm": "Advance on Gamilas and wipe out the transport fleet!!",
    "vrm/seyoa03.vrm": "Sink the flagship and hold until help arrives!!",
    "vrm/seyoa04.vrm": "Use the Dessler Gun to wipe out the enemy!!",
    "vrm/seyoa05.vrm": "Destroy the enemy before it nears Titan!!",
    "vrm/seyoa06.vrm": "Find the enemy carrier and wipe out its fleet!!",
    "vrm/seyoa07.vrm": "Sink both enemy wing flagships!!",
    "vrm/seyoa08.vrm": "Destroy the fifth planet Astal with the Dessler Gun!!",
    "vrm/seyoa09.vrm": "Break through the fighters and sink the carriers!!",
    "vrm/seyoa10.vrm": "Descend to Iscandar!!",
    "vrm/seyoa11.vrm": "Destroy the enemy flagship Pleiades!!",
    "vrm/seyoa12.vrm": "Destroy all the attack craft, then attack Golba!!",
    "vrm/seyoa13.vrm": "Destroy the automated planet Golba!!",
    "vrm/seyod00.vrm": "Wipe out the enemy fighters!!",
    "vrm/seyod01.vrm": "Head for Alpha Orionis!!",
    "vrm/seyod02.vrm": "Find and attack the enemy carrier fleet!!",
    "vrm/seyod03.vrm": "Survive the ceiling city's missile barrage!!",
}
W, H = 256, 110
CUT = 254               # first part: x < 254 on the top rows; second part from x 2 on the lower rows
B_X0, B_END = 2, 152    # second part: x 2 .. 151 (the Japanese text always ends at 151)
TOP_Y, LOW_Y = 1, 27    # text rows: first part 1..20, second part 27..46 (26 rows apart)
ROWS = 20
PX = 16                 # letter size
SEAM = 5                # blank columns kept on each side of the cut: the game shows a few pixels less there
                        # (checked: "orders and" lost its space, ~7 px at 640 wide, captures/m8/e1.png)


def unpack(d, t):
    raw = np.frombuffer(d[t["off"]:t["off"] + W * H // 2], dtype=np.uint8)
    img = np.empty(W * H, np.uint8)
    img[0::2], img[1::2] = raw & 15, raw >> 4
    return img.reshape(H, W)


def pack(img):
    f = img.reshape(-1)
    return (f[0::2] | (f[1::2] << 4)).astype(np.uint8).tobytes()


def line(img):
    """The text line as one strip (ROWS x (CUT + B_END - B_X0)) and where the Japanese starts in it."""
    strip = np.hstack([img[TOP_Y:TOP_Y + ROWS, :CUT], img[LOW_Y:LOW_Y + ROWS, B_X0:B_END]])
    cols = np.nonzero(strip.any(axis=0))[0]
    return strip, int(cols.min())


def apply(a, preview=None):
    shots = []
    for name, text in TEXT.items():
        d = bytearray(a.read(name))
        tex, _ = vrm.parse(bytes(d))
        t = tex[0]
        assert (t["psm"], t["w"], t["h"]) == (0x14, W, H), name
        img = unpack(bytes(d), t)
        strip, start = line(img)
        new = np.zeros_like(strip)
        a_room = CUT - SEAM - start               # room for the first part (top rows)
        b_room = B_END - B_X0 - SEAM              # room for the second part (lower rows)
        best = None
        for slack in range(0, 80, 2):           # narrower lines give other places to cut
            r = picwords.render(text, a_room + b_room + 2 - slack, ROWS, PX, "right", True)
            r = r[:, np.nonzero(r.max(axis=0) > 0.02)[0].min():]       # from the first ink
            ink = r.max(axis=0) > 0.02
            k = 0
            while k < len(ink):                 # word spaces (3+ columns without ink)
                if not ink[k]:
                    e = k
                    while e < len(ink) and not ink[e]:
                        e += 1
                    if e - k >= 3 and k <= a_room and 0 <= b_room - (len(ink) - e):
                        cost = (b_room - (len(ink) - e)) + slack * 0.7
                        if best is None or cost < best[0]:
                            best = (cost, r, k, e)
                    k = e
                k += 1
        if best is None:
            raise SystemExit("banners: no place to cut %r" % text)
        _, r, g0, g1 = best
        left, right = r[:, :g0], r[:, g1:]
        new[:, CUT - SEAM - left.shape[1]:CUT - SEAM] = np.rint(left * 15).astype(np.uint8)
        b0 = CUT + SEAM                         # second part starts just after the cut
        new[:, b0:b0 + right.shape[1]] = np.rint(right * 15).astype(np.uint8)
        img[TOP_Y:TOP_Y + ROWS, :CUT] = new[:, :CUT]
        img[LOW_Y:LOW_Y + ROWS, B_X0:B_END] = new[:, CUT:]
        d[t["off"]:t["off"] + W * H // 2] = pack(img)
        a.replace(name, bytes(d))
        shots.append(np.hstack([img[0:26, :CUT], img[26:52, B_X0:168]]))
    if preview:
        from PIL import Image
        Image.fromarray((np.vstack(shots) * 17).astype(np.uint8)).save(preview)
    return len(TEXT)


def main(argv):
    from archive import Archives
    prev = argv[argv.index("--preview") + 1] if "--preview" in argv else None
    print(apply(Archives(), prev), "mission banners")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
