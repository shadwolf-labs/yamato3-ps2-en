#!/usr/bin/env python3
"""
Training manual pages (milestone 8): uen/tuto00-09.vrm, shown in the training chapter's scenes
(dat/a01_*_f.dat) as a green panel with a heading and a few paragraphs.

Each vrm has two 4-bit sheets (entry 55 -> GS 0x35C0, entry 56 -> 0x3640; plain or packed) and 12 palettes.
The panel frame comes from the top-left of sheet 55 (green palettes); the text is cut into a few rectangles
drawn 1:1 with the grey palette (id 0x4ED: index 0 white ... 13 near black, 14/15 see-through), listed in
the scene file as one run of sprites (tools/sprites.py). The English is flowed into the screen area those
rectangles cover, then each rectangle's pixels are written back into its place on the sheet.

  python -X utf8 tools/tutopages.py [--preview DIR]       (Pillow + numpy: no -I)
  from tutopages import apply; apply(archives)           in tools/build.py
"""
import os
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(HERE, "ps2"))
import picwords  # noqa: E402
import sprites  # noqa: E402
import vrm  # noqa: E402

FONT = os.path.join(HERE, "from_ps1", "fonts", "DejaVuSans-Bold.ttf")
HFONT = os.path.join(HERE, "from_ps1", "fonts", "DejaVuSans-BoldOblique.ttf")
TBP = {0x35C0: 55, 0x3640: 56}
TEXT_CLUT = 0x2D                 # (TEX0 hi >> 5) & 0xFF of the text sprites -> palette id 0x4ED
GREY = 0x4ED
CLEAR = 14                       # see-through index of the grey palette
SS = 4                           # supersampling

# (vrm, scenes that show it, which run of text sprites in those scenes) -> heading, paragraphs
PAGES = [
    ("uen/tuto00.vrm", ["a01_03_f", "a01_07_f"], 0, "Camera Controls", [
        "Use the right stick to turn the camera freely.",
        "Press R1 to move the camera one step closer, and R2 to move it one step away. "
        "There are 4 distances (close-up, near, middle, far); the far view also serves as a radar "
        "screen for checking your surroundings."]),
    ("uen/tuto01.vrm", ["a01_05_f"], 0, "Route Setting (Move)", [
        "Press △ once to bring up the green route disc.",
        "Turn the disc with the D-pad to set the direction of travel. "
        "Press ○ to confirm, and the ship starts moving in that direction."]),
    ("uen/tuto02.vrm", ["a01_12_f"], 0, "Route Setting (Stop / Rotate)", [
        "Press △ twice in a row to bring up the light-blue rotation disc.",
        "Turn the disc with the D-pad to set the direction to turn. "
        "Press ○ to confirm: a moving ship stops, then turns to face that direction."]),
    ("uen/tuto03.vrm", ["a01_12_f"], 1, "Route Setting (Analog Steering)", [
        "While moving, you can steer directly with the left stick.",
        "Set the rough course with the route disc, and make fine adjustments with the stick "
        "as you go."]),
    ("uen/tuto04.vrm", ["a01_18_f"], 0, "Route Setting (Pursuit)", [
        "Press △ three times in a row to show the pursuit cursor over one of the enemies on screen.",
        "Move the cursor to the next enemy with left/right on the D-pad. Press ○ to confirm, and the "
        "ship starts moving toward the enemy under the cursor."]),
    ("uen/tuto05.vrm", ["a01_24_f"], 0, "Changing Modes", [
        "Press □ to open the main menu. Choose a mode under \"Mode\" at the left end of the menu.",
        "In Battle mode you choose where to aim on the enemy: Engines / Drive / Weapons / Armor, "
        "and which weapons to attack with: Guns / Torpedo / Mixed.",
        "(Enemies in range are attacked automatically.)"]),
    ("uen/tuto06.vrm", ["a01_29_f"], 0, "Changing Modes (WMG Mode)", [
        "Press □ to open the main menu. Choose a mode under \"Mode\" at the left end of the menu.",
        "In Wave-Motion Gun mode the gun starts charging. While it charges, no weapons can be used "
        "and the ship's speed drops sharply.",
        "When the charge is complete, fire the Wave-Motion Gun from the main menu."]),
    ("uen/tuto07.vrm", ["a01_32_f"], 0, "Changing Modes (Direct Attack)", [
        "Press □ to open the main menu. Choose a mode under \"Mode\" at the left end of the menu.",
        "In Direct Attack mode you choose which weapons to attack with: Guns / Torpedo / Mixed.",
        "Then a target cursor appears. Move it with left/right on the D-pad to concentrate "
        "your attack on the enemy you choose."]),
    ("uen/tuto08.vrm", ["a01_36_f"], 0, "Camera Controls (Switching Focus)", [
        # game 2's page says 左上 (top left; game 1's: top right)
        "Press R3 to show the unit tree at the top left of the screen.",
        "Tilt the right stick to move the cursor over the units in the tree. Choose a unit and "
        "press R3 again to focus the camera on it."]),
    ("uen/tuto09.vrm", ["a01_36_f"], 1, "Camera Controls (Switching Focus)", [
        "Switching focus is one of the most important controls.",
        "Press R3 to show the unit tree and try switching the focus yourself."]),
]


def text_runs(dat):
    """The runs of text sprites in a scene file (consecutive packets with the grey palette)."""
    out = []
    for s in sprites.sprites(dat):
        if s["tbp"] in TBP and ((s["tex0hi"] >> 5) & 0xFF) == TEXT_CLUT:
            if out and s["off"] - out[-1][-1]["off"] <= 0x100:
                out[-1].append(s)
            else:
                out.append([s])
    return out


def rects(run):
    """[(tbp, u0, v0, x0, y0, w, h)] for a run; every text sprite is drawn 1:1."""
    out = []
    for s in run:
        u0, v0, u1, v1 = [int(round(c)) for c in s["uv"]]
        x0, y0, x1, y1 = [int(round(c)) for c in s["xy"]]
        assert (u1 - u0, v1 - v0) == (x1 - x0, y1 - y0), "tutopages: scaled text sprite"
        out.append((s["tbp"], u0, v0, x0, y0, u1 - u0, v1 - v0))
    return out


def busy_mask(a, scenes, sheets):
    """Texels of the sheets used by the scenes' other sprites (frame, icons): {tbp: bool array}."""
    out = {tbp: np.zeros(sheets[tbp].shape, bool) for tbp in TBP}
    for sc in scenes:
        for s in sprites.sprites(a.read("dat/%s.dat" % sc)):
            if s["tbp"] in TBP and ((s["tex0hi"] >> 5) & 0xFF) != TEXT_CLUT:
                u0, v0, u1, v1 = [int(round(c)) for c in s["uv"]]
                m = out[s["tbp"]]
                m[max(0, min(v0, v1) - 1):max(v0, v1) + 1, max(0, min(u0, u1) - 1):max(u0, u1) + 1] = True
    return out


def free_band(busy, width):
    """Longest run of rows whose columns 2..2+width are all free -> (first row, height)."""
    rows = ~busy[:, 2:2 + width].any(axis=1)
    rows[:2] = False
    rows[-2:] = False
    best, k = (0, 0), 0
    while k < len(rows):
        if rows[k]:
            e = k
            while e < len(rows) and rows[e]:
                e += 1
            if e - k > best[1]:
                best = (k, e - k)
            k = e
        k += 1
    return best


def layout(heading, paras, widths, hpx, bpx):
    """WIDTHS(y) -> room at line top y. -> (items, bottom) or None."""
    from PIL import ImageFont
    hf, bf = ImageFont.truetype(HFONT, hpx * SS), ImageFont.truetype(FONT, bpx * SS)
    hh, lh = int(hpx * 1.6), int(bpx * 1.6)
    items = []
    room = widths(0, hh)
    if not room:
        return None
    items.append((HFONT, hpx, 6, 0, heading, room - 10))
    y = hh + 4
    for p in paras:
        words = p.split(" ")
        while words:
            room = widths(y, lh) - 14
            if room < 60:
                return None
            n = 1
            while n < len(words) and bf.getlength(" ".join(words[:n + 1])) / SS <= room:
                n += 1
            if bf.getlength(" ".join(words[:n])) / SS > room:
                return None
            items.append((FONT, bpx, 8, y, " ".join(words[:n]), room))
            words = words[n:]
            y += lh
        y += bpx // 2
    return items, y


def render(items, w, h):
    """-> float array (h, w) 0..1."""
    from PIL import Image, ImageDraw, ImageFont
    out = np.zeros((h, w), np.float32)
    for path, px, x, y, text, room in items:
        f = ImageFont.truetype(path, px * SS)
        bw = int(f.getlength(text)) + 8 * SS
        bh = int(px * 1.6) * SS
        big = Image.new("L", (bw, bh), 0)
        ImageDraw.Draw(big).text((2 * SS, bh // 2), text, font=f, fill=255, anchor="lm")
        sw = min(room, bw // SS)
        small = np.asarray(big.resize((sw, bh // SS), Image.LANCZOS), np.float32) / 255
        hh, ww = min(small.shape[0], h - y), min(sw, w - x)
        out[y:y + hh, x:x + ww] = np.maximum(out[y:y + hh, x:x + ww], small[:hh, :ww])
    return out


def to_index(c, grey):
    """Ink 0..1 -> palette index: see-through below 0.12, else the grey level nearest to the ink."""
    opaque = [(i, col[0]) for i, col in enumerate(grey) if col[3] > 0]
    lv = np.array([v for _, v in opaque], np.float32)
    ix = np.array([i for i, _ in opaque], np.uint8)
    clear = [i for i, col in enumerate(grey) if col[3] == 0][0]
    idx = ix[np.abs(c[..., None] * 247 - lv[None, None, :]).argmin(axis=2)]
    return np.where(c < 0.12, clear, idx).astype(np.uint8)


def apply(a, preview=None):
    """Each page's text sprites are re-aimed: two columns side by side, the left one from the sheet
    with the taller free band, the right one from the other; the rest of the run is drawn zero-wide."""
    done = 0
    for name, scenes, ri, heading, paras in PAGES:
        dats = {sc: bytearray(a.read("dat/%s.dat" % sc)) for sc in scenes}
        runs = {sc: text_runs(bytes(dats[sc]))[ri] for sc in scenes}
        geo = [rects(r) for r in runs.values()]
        assert all(g == geo[0] for g in geo), "tutopages: %s drawn differently in %s" % (name, scenes)
        rs = geo[0]
        x0 = min(r[3] for r in rs)
        y0 = min(r[4] for r in rs)
        x1 = max(r[3] + r[5] for r in rs)
        y1 = max(r[4] + r[6] for r in rs)
        d = bytearray(a.read(name))
        tex, pals = vrm.parse(bytes(d))
        grey = vrm.colours(bytes(d), [p for p in pals if p["id"] == GREY][0]["off"], 16)
        sh = picwords.sheets(bytes(d))
        by_tbp = {tbp: [(t, img) for t, img in sh.values() if t["id"] == i][0] for tbp, i in TBP.items()}
        busy = busy_mask(a, scenes, {tbp: img for tbp, (t, img) in by_tbp.items()})
        total = min(x1 - x0 + 8, 500)
        cols = []
        for tbp in TBP:
            img = by_tbp[tbp][1]
            w = min(img.shape[1] - 6, total // 2 + 4)
            v, h = free_band(busy[tbp], w + 2)          # columns 2..w+3, the text at 3..w+2
            img[v:v + h, 2:w + 4] = CLEAR               # blank border: the game's filtering reads it
            cols.append((h - 2, tbp, v + 1, w))
        cols.sort(reverse=True)                 # taller band on the left
        (hl, tl, vl, wl), (hr, tr, vr, wr) = cols
        wr = min(wr, total - wl)
        hl, hr = min(hl, y1 - y0 + 24), min(hr, y1 - y0 + 24)

        def widths(y, h):
            if y + h <= hr:
                return wl + wr
            if y + h <= hl:
                return wl
            return 0
        for hpx, bpx in ((20, 13), (19, 12), (18, 12), (18, 11), (17, 11), (16, 10)):
            got = layout(heading, paras, widths, hpx, bpx)
            if got:
                break
        else:
            raise SystemExit("tutopages: %s does not fit" % name)
        items, bottom = got
        page = to_index(render(items, wl + wr, hl), grey)
        used_l, used_r = min(hl, bottom + 4), min(hr, bottom + 4)
        by_tbp[tl][1][vl:vl + hl, 3:3 + wl] = page[:hl, :wl]
        by_tbp[tr][1][vr:vr + hr, 3:3 + wr] = page[:hr, wl:wl + wr]
        for t, img in sh.values():
            raw = picwords.sheet_bytes(t, img)
            d[t["off"]:t["off"] + len(raw)] = raw
        a.replace(name, bytes(d))
        left = (tl, (3, vl, 3 + wl, vl + used_l), (x0, y0, x0 + wl, y0 + used_l))
        right = (tr, (3, vr, 3 + wr, vr + used_r), (x0 + wl, y0, x0 + wl + wr, y0 + used_r))
        for sc in scenes:
            run = runs[sc]
            given = []                      # (original tbp, xy) -> geometry, so repeated packets match
            for s in run:
                key = (s["tbp"], s["xy"][0], s["xy"][1])
                same = [g for k, g in given if k[0] == key[0] and abs(k[1] - key[1]) < 8 and abs(k[2] - key[2]) < 8]
                if same:
                    g = same[0]
                elif not any(g is left for _, g in given) and (s["tbp"] == tl or len(run) - len(given) <= 1
                                                                or any(g is right for _, g in given)):
                    g = left
                elif not any(g is right for _, g in given):
                    g = right
                else:
                    x, y = s["xy"][0], s["xy"][1]
                    g = (s["tbp"], s["uv"], (x, y, x, y))
                given.append((key, g))
                picwords.repoint(dats[sc], s, g[0], g[1], g[2])
            assert any(g is left for _, g in given) and any(g is right for _, g in given), name
            a.replace("dat/%s.dat" % sc, bytes(dats[sc]))
        done += 1
        if preview:
            from PIL import Image
            g = np.array([c[0] for c in grey], np.uint8)
            m = np.array([c[3] > 0 for c in grey])
            shot = np.zeros((448, 640, 3), np.uint8)
            shot[...] = (0, 40, 20)
            for tbp, (u0, v0, u1, v1), (sx0, sy0, sx1, sy1) in (left, right):
                piece = by_tbp[tbp][1][v0:v1, u0:u1]
                shot[sy0:sy1, sx0:sx1] = np.where(m[piece][..., None], g[piece][..., None], shot[sy0:sy1, sx0:sx1])
            Image.fromarray(shot).save(os.path.join(preview, "tuto_en_%s.png" % os.path.basename(name)[:-4]))
    return done


def main(argv):
    from archive import Archives
    prev = argv[argv.index("--preview") + 1] if "--preview" in argv else None
    print(apply(Archives(), prev), "training manual pages")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
