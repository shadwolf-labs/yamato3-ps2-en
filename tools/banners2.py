#!/usr/bin/env python3
"""
Mission-order banners, game 2: vrm/seyoa01, seyob*, seyoc*, seyod04/05 (one per battle, shown top right
during the battle: "敵を撃破せよ!!").
Each file holds one plain 4-bit picture 256 x 164 (grey palette, 0 see-through, 15 white): the line is cut
into three strips, A rows 2..26, B 28..52, C 54..78 (text rows, then the underline 2 rows below), and the
battle file draws them side by side as ONE line (dat/spb05.dat, GS 0x26C0: A uv (2,2)-(252,26) at x 5-255,
B (4,28)-(252,52) at x 255-503, C (4,54)-(cEnd,78) at x 503-..., cEnd = where the Japanese ends, set per
battle). So the whole line is drawn even where it is empty; the Japanese sits right-aligned at its end. The
English is drawn the same way (right-aligned, ending where the Japanese ended), sliced back into the strips,
and the underlines are redrawn under the English. Backing strips (rows 80+) are kept.
  python -X utf8 tools/banners2.py [--preview OUT.png]       (Pillow + numpy: no -I)
  from banners2 import apply; apply(archives)                in tools/build.py
"""
import os
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(HERE, "ps2"))
import picwords  # noqa: E402
import vrm  # noqa: E402

# wording follows the victory conditions on the fleet screen (script/en/menus.json, organize:*)
TEXT = {
    "vrm/seyoa01.vrm": "Follow orders and finish the training!!",
    "vrm/seyob02.vrm": "Destroy the pursuing fleet!!",
    "vrm/seyob04.vrm": "Find and destroy the enemy hiding in this area!!",
    "vrm/seyob05.vrm": "Destroy the enemy and rescue the Seventh Fleet!!",
    "vrm/seyob06.vrm": "Destroy all the space jammers!!",
    "vrm/seyob08.vrm": "Destroy the ships left around the base!!",
    "vrm/seyob09.vrm": "Watch for mines and destroy the enemy!!",
    "vrm/seyob11.vrm": "Mind the course interference, advance and destroy the enemy flagship!!",
    "vrm/seyob12.vrm": "Destroy the Gorba!!",
    "vrm/seyoc01.vrm": "Destroy the enemy!!",
    "vrm/seyoc03.vrm": "Destroy the enemy fast fleet!!",
    "vrm/seyoc05.vrm": "Find and destroy the enemy carrier!!",
    "vrm/seyoc06.vrm": "Shoot down all enemy craft!!",
    "vrm/seyoc08.vrm": "Destroy the enemy fleet around the base!!",
    "vrm/seyoc09.vrm": "Destroy the enemy main fleet!!",
    "vrm/seyoc11.vrm": "Destroy all the energy transfer units!!",
    "vrm/seyod04.vrm": "Destroy the great enemy fleet!!",
    "vrm/seyod05.vrm": "Attack Dessler's ship and destroy the instant matter transporter!!",
}
W, H = 256, 164
TEXT_Y = [1, 27, 53]            # text rows (20 each) of strips A, B, C
UNDER_Y = [22, 48, 74]          # underline rows (3 each)
ROWS = 20
COLS = [(2, 252), (4, 252), (4, None)]   # columns of each strip the game draws (C: to the Japanese end)
PX = 16


def unpack(d, t):
    raw = np.frombuffer(d[t["off"]:t["off"] + W * H // 2], dtype=np.uint8)
    img = np.empty(W * H, np.uint8)
    img[0::2], img[1::2] = raw & 15, raw >> 4
    return img.reshape(H, W)


def pack(img):
    f = img.reshape(-1)
    return (f[0::2] | (f[1::2] << 4)).astype(np.uint8).tobytes()


def line_render(text, length):
    """English right-aligned in a ROWS x length line (shrunk if needed), and its first ink column."""
    for px in range(PX, 9, -1):
        r = picwords.render(text, 2000, ROWS, px, "left", True)
        ink = np.nonzero(r.max(axis=0) > 0.02)[0]
        r = r[:, ink.min():ink.max() + 2]
        if r.shape[1] <= length - 4:
            out = np.zeros((ROWS, length), np.float32)
            out[:, length - r.shape[1]:] = r
            return out, length - r.shape[1]
    raise SystemExit("banners2: %r does not fit %d px" % (text, length))


def apply(a, preview=None):
    shots = []
    for name, text in TEXT.items():
        d = bytearray(a.read(name))
        tex, _ = vrm.parse(bytes(d))
        t = tex[0]
        assert (t["psm"], t["w"], t["h"]) == (0x14, W, H), name
        img = unpack(bytes(d), t)
        c_ink = np.nonzero(img[TEXT_Y[2]:TEXT_Y[2] + ROWS].any(axis=0))[0]
        c_end = int(c_ink.max()) + 1 if len(c_ink) else COLS[2][0]
        cols = [COLS[0], COLS[1], (COLS[2][0], c_end)]
        length = sum(b - a_ for a_, b in cols)
        line, start = line_render(text, length)
        # underline profile (3 rows) from the longest existing underline
        prof = max((img[y:y + 3, :].max(axis=1) for y in UNDER_Y), key=lambda p: int(p.sum()))
        x = 0
        for (a0, a1), ty, uy in zip(cols, TEXT_Y, UNDER_Y):
            n = a1 - a0
            seg = line[:, x:x + n]
            img[ty:ty + ROWS, :] = 0
            img[ty:ty + ROWS, a0:a1] = np.rint(seg * 15).astype(np.uint8)
            img[uy:uy + 3, :] = 0
            u0 = max(a0, a0 + (start - x))      # underline from the English start to the strip end
            if u0 < a1:
                img[uy:uy + 3, u0:a1] = prof[:, None]
            x += n
        d[t["off"]:t["off"] + W * H // 2] = pack(img)
        a.replace(name, bytes(d))
        shots.append(np.hstack([img[0:26, 2:252], img[26:52, 4:252], img[52:78, 4:c_end]]))
    if preview:
        from PIL import Image
        wmax = max(s_.shape[1] for s_ in shots)
        Image.fromarray((np.vstack([np.pad(s_, ((0, 0), (wmax - s_.shape[1], 0))) for s_ in shots]) * 17)
                        .astype(np.uint8)).save(preview)
    return len(TEXT)


def main(argv):
    from archive import Archives
    prev = argv[argv.index("--preview") + 1] if "--preview" in argv else None
    print(apply(Archives(), prev), "mission banners")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
