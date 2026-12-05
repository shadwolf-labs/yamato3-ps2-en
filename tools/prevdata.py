#!/usr/bin/env python3
"""
The carry-over screen (dat/prevdata.dat: game 1's clear data, opened by "Carry Over" on the title menu) loads
vrm/kuriab00.vrm or kuriac00.vrm at GS 0x21C0 (not 0x1AC0 like the other screens, so tools/picwords.py does
not see its packets). Their sheets 0x1AC0 / 0x1B40 / 0x1CC0 / 0x1DC0 are byte-identical to the load screen's
(vrm/menyuu04.vrm, checked): script/pictures/mload.tsv's words for those sheets are drawn the same way here.
Sheet 0x1D40 is the screen's own:
  - (1,1)-(219,25) game 1's subtitle イスカンダルへの追憶 under the small 宇宙戦艦ヤマト logo (logo kept, as on the
    title screen) -> "Reminiscences of Iscandar";
  - the heading 前作データ, two pieces side by side: (212,48)-(253,100) then (3,162)-(254,214), drawn at
    x -320..-28; lettering with a glow over a left-to-right fade with light streaks. The fade is rebuilt
    row by row from the columns outside the lettering, then "CARRY OVER" (decision 9: 前作データ = Carry Over)
    drawn sharp + glow like the load screen's carry-over heading.
  python -X utf8 tools/prevdata.py [--preview OUT.png]        (Pillow + numpy: no -I)
"""
import os
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(HERE, "ps2"))
import picwords  # noqa: E402

# file -> the English of the previous game's subtitle it shows: kuriab00 = game 1's イスカンダルへの追憶 (game 2's
# carry-over screen), kuriac00 = game 2's 暗黒星団帝国の逆襲 (game 3's; game 2's tool drew game 1's here too)
SUBTITLES = {"vrm/kuriab00.vrm": "Reminiscences of Iscandar",
             "vrm/kuriac00.vrm": "Counterattack of the Dark Nebula Empire"}
FILES = list(SUBTITLES)
SAME_AS_LOAD = {0x1AC0, 0x1B40, 0x1CC0, 0x1DC0}
HEAD = [(212, 48, 253, 100), (3, 162, 254, 214)]      # left piece, right piece (52 rows each)
SUB = (1, 1, 219, 25)
TEXT_COLS = (24, 226)        # canvas columns holding the Japanese lettering + glow (canvas = 41 + 251 wide)


def heading(can):
    """Canvas (52 x 292) -> the same with the lettering replaced by CARRY OVER."""
    h, w = can.shape
    c0, c1 = TEXT_COLS
    bg = can.astype(np.float32).copy()
    for y in range(h):
        left = float(np.median(can[y, max(0, c0 - 14):c0]))
        right = float(np.median(can[y, c1:c1 + 10]))
        bg[y, c0:c1] = np.linspace(left, right, c1 - c0)
    text = picwords.draw("CARRY OVER", c1 - c0 + 30, 40, ["italic", "left"])
    glow = picwords.draw("CARRY OVER", c1 - c0 + 30, 40, ["italic", "left", "blur=2.5"])
    ink = np.zeros((h, w), np.float32)
    gl = np.zeros((h, w), np.float32)
    ink[6:46, c0 - 2:c1 + 28] = text
    gl[6:46, c0 - 2:c1 + 28] = glow
    out = np.maximum(bg, np.maximum(gl * 11, ink * 15))
    return np.clip(np.rint(out), 0, 15).astype(np.uint8)


def apply(a, preview=None):
    specs = [s for s in picwords.load_specs("mload") if s[0] in SAME_AS_LOAD and len(s[1]) == 1]
    shots = []
    for name in FILES:
        d = bytearray(a.read(name))
        sh = picwords.sheets(bytes(d))
        for tbp, rects, text, opts in specs:
            img = sh[tbp][1]
            u0, v0, u1, v1 = rects[0]
            ink, bg = picwords.inker([img[v0:v1, u0:u1]])
            img[v0:v1, u0:u1] = ink(picwords.draw(text, u1 - u0, v1 - v0, opts))
        img = sh[0x1D40][1]
        u0, v0, u1, v1 = SUB
        ink, _ = picwords.inker([img[v0:v1, u0:u1]])
        img[v0:v1, u0:u1] = ink(picwords.draw(SUBTITLES[name], u1 - u0, v1 - v0, []))
        (a0, b0, a1, b1), (p0, q0, p1, q1) = HEAD
        can = heading(np.hstack([img[b0:b1, a0:a1], img[q0:q1, p0:p1]]))
        img[b0:b1, a0:a1], img[q0:q1, p0:p1] = can[:, :a1 - a0], can[:, a1 - a0:]
        img[q0:q1, p0 - 1] = can[:, a1 - a0]             # filtering reads one texel before the piece
        for t, im in sh.values():
            raw = picwords.sheet_bytes(t, im)
            d[t["off"]:t["off"] + len(raw)] = raw
        a.replace(name, bytes(d))
        shots.append(np.vstack([np.pad(can, ((0, 4), (0, 0))), np.pad(img[0:26, 0:220], ((0, 4), (0, 72)))]))
    if preview:
        from PIL import Image
        Image.fromarray(np.vstack(shots) * 17).resize((292 * 3, sum(s.shape[0] for s in shots) * 3)).save(preview)
    return len(FILES)


def main(argv):
    from archive import Archives
    prev = argv[argv.index("--preview") + 1] if "--preview" in argv else None
    print(apply(Archives(), prev), "carry-over screen files")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
