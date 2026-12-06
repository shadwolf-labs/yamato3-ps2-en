#!/usr/bin/env python3
"""
Ground-combat help pages (game 2; game 3 has only floor maps, see MAPS): uen/hmm00_0-5.vrm (the controls, shown in dat/b01_27-31_b) and
uen/hmm02_1.vrm (the "Caution" page of the escape from Alphon's mansion, dat/b07_62_b).
Each page is two packed 4-bit sheets 256 x 256 drawn side by side (texels 1-255 at screen x 62-316 and
316-570, y 95-349): a 508 x 254 canvas. Two kinds of sheet (colours measured in PCSX2, captures/m8/hmm1-2):
  - grid pages: dark green panel with a grid (period 10 px), white text = indices 14 (brightest), 1, 9, 8,
    11, 5, 7, 10, 4; background 2, grid 3/6/12/13, ragged frame 0;
  - overlays (hmm00_1 sheets 2-3, hmm00_2; drawn 4 px further left over the "Using Weapons" grid page):
    text only, 0 brightest ... 13 dimmest, 14 see-through.
The Japanese is removed (grid pages: each text pixel gets its column's background for that grid row phase)
and the English drawn in its place (DejaVu Sans Bold, headings Bold Oblique as the Japanese).
Floor maps uen/hmm02_0 (Alphon's mansion, b07_02_b) and hmm03_0 (sewer, b10_05_b): same layout, own palette
(in the .vrm: black background, green grid every 10 px, red 現在地 label on a red pointer line). The labels
現在地 = "You are here" and the mansion's green address are redrawn in place (MAPS); 2F/1F/B1/Sewer/EXIT are
already English. Test switch YM_HMMSWAP=hmm02_0 makes b01_30_b show that map (test discs only).
  python -X utf8 tools/hmmpages.py [--preview OUT.png]       (Pillow + numpy: no -I)
"""
import os
import sys

import numpy as np
from PIL import Image, ImageDraw, ImageFont

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(HERE, "ps2"))
import picwords  # noqa: E402
import vrm  # noqa: E402

FONT = os.path.join(HERE, "from_ps1", "fonts", "DejaVuSans-Bold.ttf")
HFONT = os.path.join(HERE, "from_ps1", "fonts", "DejaVuSans-BoldOblique.ttf")
SS = 4
W, H = 508, 256          # canvas: rows = sheet rows (1-254 shown)
GRID_TEXT = [(4, 76), (10, 80), (7, 108), (5, 119), (11, 129), (8, 149), (9, 150), (1, 169), (14, 182)]
GRID_BG = 25
OVER_TEXT = [(13, 88), (12, 91), (11, 105), (8, 127), (9, 133), (10, 140), (7, 157), (5, 166), (6, 169),
             (4, 183), (3, 201), (1, 203), (2, 204), (0, 215)]
OVER_BG = 24
BODY_PX, STEP, HEAD_PX = 12, 19, 17
LEFT, RIGHT = 66, 444            # canvas columns of the body text (the Japanese: 60-445)

# vrm, sheet pair, kind ("grid" / "over"), heading (None: none on this sheet), its top row, body top row,
# body: paragraphs; "* " starts a bullet line (indented), "" = a blank line
PAGES = [
    ("uen/hmm00_0.vrm", 0, "grid", "Movement", 22, 61, [
        "Use the left stick to move around the map.", "",
        "* Left stick forward: move forward",
        "* Left stick left/right: turn left/right",
        "* Left stick back: turn around",
        "",
        "When an enemy is near, a red arrow appears on the screen. It points toward the enemy closest "
        "to you."]),
    ("uen/hmm00_1.vrm", 0, "grid", "Using Weapons", 15, None, []),
    ("uen/hmm00_1.vrm", 1, "over", None, None, 51, [
        "Press L2 to ready your weapon. With it ready, hold L1 to lock on to a target you can shoot.",
        "While locked on, movement changes:", "",
        "* Left stick left/right: move sideways",
        "* Left stick back: back away", "",
        "Press L2 again to lower the weapon and go back to normal."]),
    ("uen/hmm00_2.vrm", 0, "over", None, None, 54, [
        "With your weapon ready you can fire it, switch weapons and more.", "",
        "* R1: fire",
        "* R2: switch weapons",
        "* L1: lock on while held", "",
        "There are some boxes at the back of this room. Go up to them, ready your weapon and practise "
        "shooting."]),
    ("uen/hmm00_3.vrm", 0, "grid", "Crouching and Standing", 18, 57, [
        "Press L3 to make your character crouch. On some maps there are places, such as under low "
        "ceilings, that you can only get through crouching.", "",
        "While crouching you can also fire the Cosmo Gun faster.", "",
        "Press L3 again to stand up."]),
    ("uen/hmm00_4.vrm", 0, "grid", "Switching Characters", 30, 79, [
        "Press △ to switch the character you control. When the character you control runs out of HP, "
        "control switches automatically.", "",
        "Characters you are not controlling slowly get their HP back as time passes."]),
    ("uen/hmm00_5.vrm", 0, "grid", "Covering Fire", 25, 72, [
        "Press □ to have your partner give you covering fire.", "",
        "Your partner then crouches behind you and fires at nearby enemies.", "",
        "Press □ again, or move a certain distance away from your partner, to end the covering fire."]),
    ("uen/hmm02_1.vrm", 0, "grid", "Caution", 36, 84, [
        "On this map, your goal is to escape from Alphon's mansion without being seen by the enemy. "
        "So there is no fighting here.", "",
        "If the enemy spots you, the game is over. Move carefully!"]),
]


# vrm, [(area x0, y0, x1, y1 on the 512-wide sheet pair, Japanese text indices there, ink indices dark ->
# bright, [(text, x0, y0, x1, y1, align)])]
MAPS = [
    ("uen/hmm02_0.vrm", [
        ((160, 109, 206, 125), {12, 13, 14}, [12, 13, 14], [("You are here", 148, 110, 206, 125, "right")]),
        ((214, 4, 488, 40), {0, 1, 2, 3, 4, 8, 9, 10, 11}, [11, 9, 10], [
            ("Earth Federation Government, Far East District", 214, 6, 488, 17, "centre"),
            ("Interior Minister's Residence", 214, 17, 488, 28, "centre"),
            ("Metropolis Ward 42, B-13", 214, 28, 488, 39, "centre")])]),
    ("uen/hmm03_0.vrm", [
        ((190, 122, 250, 145), {1, 13, 14}, [1, 13, 14], [("You are here", 186, 125, 252, 140, "left")])]),
    # game 3: EDF headquarters (B1 / 4F) and the enemy weapons factory (old EDF crater mining base); colours
    # measured against plain grid (2026-12-06); names as the story's English ("EDF Headquarters", "south wing")
    ("uen/hmm06_0.vrm", [
        ((28, 29, 80, 44), {8, 9, 10, 11, 12, 13}, [9, 10, 13, 11], [("You are here", 26, 30, 100, 43, "left")]),
        ((122, 8, 272, 30), {3, 4, 5, 6, 7}, [6, 7], [("EDF Headquarters", 122, 9, 272, 27, "centre")], (0, 10))]),
    ("uen/hmm04_1.vrm", [
        ((170, 10, 486, 36), {4, 5, 6, 7, 8, 9, 10, 11}, [8, 9, 10], [
            ("Enemy Weapons Factory", 172, 8, 484, 21, "centre"),
            ("(formerly the EDF Crater Resource Mining Base)", 172, 21, 484, 34, "centre")], (0, 10)),
        ((64, 215, 174, 242), {4, 5, 6, 7, 8, 9, 10, 11}, [8, 9, 10], [
            ("North Wing", 50, 216, 190, 229, "centre"), ("(Weapons Factory)", 50, 229, 190, 242, "centre")],
         (244, 254)),
        ((312, 215, 478, 242), {4, 5, 6, 7, 8, 9, 10, 11}, [8, 9, 10], [
            ("South Wing", 300, 216, 490, 229, "centre"), ("(Energy Plant)", 300, 229, 490, 242, "centre")],
         (244, 254))]),
]


def clean_area(can, box, text, rows=None):
    """Japanese pixels in BOX -> the commonest other value of their column at the same grid phase nearby
    ROWS = (lo, hi), game 3: a strip of plain grid outside the box; every pixel of the box whose value is in
    TEXT gets the strip's value in its column at the same grid phase (the grid repeats every 10 rows)."""
    x0, y0, x1, y1 = box
    out = can.copy()
    if rows:
        strip = {r % 10: r for r in range(*rows)}
        assert len(strip) == 10, "the strip must cover 10 rows"
        for y in range(y0, y1):
            m = np.isin(can[y, x0:x1], list(text))
            out[y, x0:x1][m] = can[strip[y % 10], x0:x1][m]
        return out
    lo, hi = max(0, y0 - 30), min(can.shape[0], y1 + 30)
    for x in range(x0, x1):
        col = can[:, x]
        for y in range(y0, y1):
            if col[y] not in text:
                continue
            rows = np.arange(lo + (y - lo) % 10, hi, 10)
            vals = [v for v in col[rows] if v not in text]
            if vals:
                out[y, x] = np.bincount(vals).argmax()
    return out


def draw_maps(a):
    shots = []
    for name, labels in MAPS:
        if name not in a.by_name:
            continue                     # game 2's maps are not on game 3's disc and the reverse
        d = bytearray(a.read(name))
        tex, pals = vrm.parse(bytes(d))
        lum = [0.3 * c[0] + 0.59 * c[1] + 0.11 * c[2] for c in vrm.colours(bytes(d), pals[0]["off"], 16)]
        sh = picwords.sheets(bytes(d))
        ks = sorted(sh)[:2]
        L, R = sh[ks[0]][1], sh[ks[1]][1]
        can = np.hstack([L, R])
        for box, text, ink, lines, *rows in labels:
            can = clean_area(can, box, text, *rows)
            lv = np.array([lum[i] for i in ink], np.float32)
            for t, x0, y0, x1, y1, align in lines:
                cov = picwords.render(t, x1 - x0, y1 - y0, align=align)
                on = cov > 0.22
                want = cov[on] * lv.max()
                area = can[y0:y1, x0:x1]
                area[on] = np.array(ink, np.uint8)[np.abs(want[:, None] - lv[None, :]).argmin(axis=1)]
        L[:, :], R[:, :] = can[:, :256], can[:, 256:]
        L[:, 255], R[:, 0] = R[:, 1], L[:, 254]             # filtering reads one texel past each piece
        for tbp in ks:          # only the map's two sheets (game 3's maps also hold an 8-bit picture)
            t, img = sh[tbp]
            d[t["off"]:t["off"] + t["w"] * t["h"] * 4] = picwords.sheet_bytes(t, img)
        a.replace(name, bytes(d))
        pal = np.array([c[:3] for c in vrm.colours(bytes(d), pals[0]["off"], 16)], np.uint8)
        shots.append(pal[can])
    swap = os.environ.get("YM_HMMSWAP")
    if swap:                    # test discs only: the references to hmm00_4 (b01_30_b) point at this map
        import struct
        arch, sec, cnt = a.locate("uen/%s.vrm" % swap)
        for k, holders in a.refs.items():
            if k[3] == "uen/hmm00_4.vrm":
                for holder, off in holders:
                    struct.pack_into("<II", a.blob(holder), off, (arch << 24) | cnt, sec)
                    a.dirty.add(holder)
    return shots


def font(path, px):
    return ImageFont.truetype(path, px * SS)


def wrap(text, f, width):
    words, lines, cur = text.split(" "), [], ""
    for w in words:
        t = (cur + " " + w) if cur else w
        if cur and f.getlength(t) > width * SS:
            lines.append(cur)
            cur = w
        else:
            cur = t
    return lines + [cur]


def render(heading, htop, btop, body):
    """-> coverage canvas (H, W) 0..1 and the rows used by text."""
    img = Image.new("L", (W * SS, H * SS), 0)
    d = ImageDraw.Draw(img)
    if heading:
        fh = font(HFONT, HEAD_PX)
        t = "— %s —" % heading
        d.text((W * SS // 2, (htop + 17) * SS), t, font=fh, fill=255, anchor="ms")
    if btop is not None:
        fb = font(FONT, BODY_PX)
        y = btop
        for para in body:
            if para == "":
                y += STEP // 2 + 1
                continue
            bullet = para.startswith("* ")
            x0 = LEFT + (26 if bullet else 0)
            text = ("★ " + para[2:]) if bullet else para
            for line in wrap(text, fb, RIGHT - x0):
                d.text((x0 * SS, (y + 12) * SS), line, font=fb, fill=255, anchor="ls")
                y += STEP
        assert y <= H - 6, "hmmpages: text too long for the page (%r...)" % body[0][:30]
    small = img.resize((W, H), Image.LANCZOS)
    return np.asarray(small, dtype=np.float32) / 255


def to_index(cov, ladder, bg, base, cut):
    lv = np.array([l for _, l in ladder], np.float32)
    ids = np.array([i for i, _ in ladder], np.uint8)
    out = base.copy()
    on = cov > cut
    want = bg + cov[on] * (lv.max() - bg)
    out[on] = ids[np.abs(want[:, None] - lv[None, :]).argmin(axis=1)]
    return out


def clean_grid(can):
    """Text pixels -> the background of their column at the same grid row phase (median of the rest)."""
    text = np.isin(can, [i for i, _ in GRID_TEXT])
    out = can.copy()
    for x in range(30, W - 30):
        col, tcol = can[:, x], text[:, x]
        for ph in range(10):
            rows = np.arange(ph, H, 10)
            keep = rows[~tcol[rows]]
            if not len(keep):
                continue
            vals, cnt = np.unique(col[keep], return_counts=True)
            fill = vals[cnt.argmax()]
            bad = rows[tcol[rows]]
            out[bad, x] = fill
    return out


def apply(a, preview=None):
    shots = []
    files = {}
    for name, pair, kind, heading, htop, btop, body in PAGES:
        if name not in a.by_name:
            continue                     # game 2's help pages: not on game 3's disc
        if name not in files:
            d = bytearray(a.read(name))
            files[name] = (d, picwords.sheets(bytes(d)))
        d, sh = files[name]
        ks = sorted(sh)[2 * pair:2 * pair + 2]
        L, R = sh[ks[0]][1], sh[ks[1]][1]
        can = np.hstack([L[:, 1:255], R[:, 1:255]])
        cov = render(heading, htop, btop, body)
        if kind == "grid":
            base = clean_grid(can)
            new = to_index(cov, GRID_TEXT, GRID_BG, base, 0.15)
        else:
            base = np.full(can.shape, 14, np.uint8)
            new = to_index(cov, OVER_TEXT, OVER_BG, base, 0.12)
        L[:, 1:255], R[:, 1:255] = new[:, :254], new[:, 254:]
        L[:, 255], R[:, 0] = new[:, 254], new[:, 253]       # filtering reads one texel past each piece
        shots.append(new)
    for name, (d, sh) in files.items():
        for tbp, (t, img) in sh.items():
            d[t["off"]:t["off"] + t["w"] * t["h"] * 4] = picwords.sheet_bytes(t, img)
        a.replace(name, bytes(d))
    maps = draw_maps(a)
    if preview:
        if shots:
            Image.fromarray(np.vstack(shots) * 17).save(preview)
        m = np.vstack(maps)
        Image.fromarray(m).resize((m.shape[1] * 2, m.shape[0] * 2), Image.NEAREST).save(preview[:-4] + "_maps.png")
    return len(shots) + len(maps)


def main(argv):
    from archive import Archives
    prev = argv[argv.index("--preview") + 1] if "--preview" in argv else None
    print(apply(Archives(), prev), "ground-combat pages")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
