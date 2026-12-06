#!/usr/bin/env python3
"""
Words in pictures (milestone 8): menus whose labels are pieces cut from 4-bit "word sheets" in a .vrm file.

A screen's sub-file (dat/organize.dat ...) holds ready-made GS drawing packets (tools/sprites.py); each packet
cuts a rectangle (UV) from a picture at a GS address (TBP) and draws it on screen (XY). The pictures of the
.vrm the screen loads sit at GS address 0x1AC0 + entry id * 0x80 (checked on the title screen). Word sheets
are "32-bit 128x64" entries that really hold 4-bit 256x256 pictures (vrm.decode_packed4).

  python -X utf8 tools/picwords.py list SCREEN[:TBP,..] -> captures/m8/SCREEN_pieces.png + work/pic_SCREEN.tsv:
                                                       every distinct piece (number, TBP, UV, use count,
                                                       first screen XY) on the screen's word sheets
  from picwords import apply; apply(archives)       in tools/build.py: script/pictures/*.tsv

script/pictures/SCREEN.tsv: "TBP<TAB>u0,v0,u1,v1<TAB>English[<TAB>options]" (lines starting # are notes).
The English is drawn into the same rectangle (same palette level as the Japanese pixels), so nothing on
screen moves; text too wide is narrowed (down to MIN_SQUEEZE, then made smaller). Options:
  left / right    align in the rectangle (default: centre)
  px=N            letter size (default: from the rectangle height)
  italic          slanted letters (for the italic Japanese headings)
  fill            stretch the word across the whole rectangle, no margin (letters split over side-by-side
                  pieces, e.g. battle "MISSILE")
  blur=R          blurred copy (glow layers drawn behind the sharp word), R in pixels
(Pillow + numpy: no -I)
"""
import os
import struct
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(HERE, "ps2"))
import sprites  # noqa: E402
import vrm  # noqa: E402

TTF = os.path.join(HERE, "from_ps1", "fonts", "DejaVuSans-Bold.ttf")
BASE = 0x1AC0           # GS address of entry id 0
MIN_SQUEEZE = 0.62
# screen sub-file -> the .vrm it loads (word sheets are found in it)
SCREENS = {     # game 2 (the program's own stale table names other copies of mload/sceed/omake: unused)
    "organize": ("dat/organize.dat", "vrm/menyuu01.vrm"),
    "result": ("dat/result.dat", "vrm/menyuu02.vrm"),
    "factory": ("dat/factory.dat", "vrm/menyuu03.vrm"),
    "mload": ("dat/mload.dat@3081", "vrm/menyuu04.vrm"),
    "msave": ("dat/msave.dat", "vrm/menyuu04.vrm"),
    "mceed": ("dat/mceed.dat", "vrm/menyuu04.vrm"),
    "omake": ("dat/omake.dat@1671", "vrm/omake200.vrm"),
    "omake3": ("dat/omake.dat@1671", "vrm/omake300.vrm"),
    "gameover": ("dat/gameover.dat", "vrm/gameover.vrm"),
    "smap_b": ("dat/smap_b.dat", "vrm/chizu02.vrm"),
    "smap_c": ("dat/smap_c.dat", "vrm/chizu03.vrm"),
    "mstart": ("dat/mstart.dat", "vrm/memori01.vrm"),
    "hgameove": ("dat/hgameove.dat", "vrm/hefego.vrm"),      # ground-combat Game Over (same sheet)
    "hmenu_go": ("dat/hmenu_go.dat", "vrm/hmenyu00.vrm"),
    "eboxa": ("dat/spa01.dat", "vrm/eboxa.vrm"),
    "tuzuku": ("dat/b06_19_s.dat", "uen/tuzuku00.vrm"),       # also b09_18_s, b11_25_s (same packets)
    "tuzuku3": ("dat/c03_16_s.dat", "uen/tuzuku00.vrm"),      # game 3 (end of chapter 3); spec tuzuku.tsv
    "doiefe": ("dat/b00_01_s.dat", "uen/doiefe.vrm"),
    "doiefe3": ("dat/c01_01_s.dat", "uen/doiefe.vrm"),         # game 3; spec doiefe.tsv
}
# the battle screen word sheet: loaded by every battle file, dat/default.dat and dat/prevdata.dat (all their
# packets are patched)
for _n in (["dat/spa01.dat", "dat/default.dat", "dat/prevdata.dat"] +
           ["dat/spb%02d.dat" % i for i in (2, 4, 5, 6, 8, 9, 11, 12)] +
           ["dat/spc%02d.dat" % i for i in (1, 3, 5, 6, 8, 9, 11)] +
           ["dat/spd04.dat", "dat/spd05.dat", "dat/spx00.dat", "dat/spx01.dat"]):
    SCREENS["battle" if _n.endswith("spa01.dat") else os.path.basename(_n)[:-4]] = (_n, "vrm/menyuu00.vrm")


def copies(a, name):
    """All places of a sub-file name (menyuu00.vrm is on the disc twice): names for Archives.read."""
    spans = sorted(a.by_name[name])
    if len(spans) == 1:
        return [name]
    if len({sp[1] for sp in spans}) < len(spans):     # same sector in two archives
        return ["%s@%d:%d" % (name, sp[0], sp[1]) for sp in spans]
    return ["%s@%d" % (name, sp[1]) for sp in spans]


def sheets(d):
    """{TBP: (texture entry, index array)} for the 4-bit pictures of a vrm: packed ones ("32-bit 128x64",
    4-bit 256x256 inside, swizzled) and plain 4-bit ones (psm 0x14, stored line by line, low nibble first)."""
    tex, _ = vrm.parse(d)
    out = {}
    for t in tex:
        if t["psm"] == 0 and t["w"] == 128 and t["h"] == 64:
            vals = vrm.unswizzle4(d[t["off"]:t["off"] + t["w"] * t["h"] * 4], 256, 256)
            out[BASE + t["id"] * 0x80] = (t, np.array(vals, dtype=np.uint8).reshape(256, 256))
        elif t["psm"] == 0x14:
            raw = np.frombuffer(d[t["off"]:t["off"] + t["w"] * t["h"] // 2], dtype=np.uint8)
            img = np.empty(t["w"] * t["h"], np.uint8)
            img[0::2], img[1::2] = raw & 15, raw >> 4
            out[BASE + t["id"] * 0x80] = (t, img.reshape(t["h"], t["w"]))
    return out


def sheet_bytes(t, img):
    """The bytes of a sheet from sheets() for the vrm file."""
    if t["psm"] == 0x14:
        f = img.reshape(-1)
        return (f[0::2] | (f[1::2] << 4)).astype(np.uint8).tobytes()
    return bytes(vrm.swizzle4(img.flatten().tolist(), 256, 256))


def pieces(dat, sh):
    """Distinct (TBP, UV) pieces on the word sheets: [(tbp, uv, [sprites])] in sheet order."""
    S = [s for s in sprites.sprites(dat) if s["tbp"] in sh and s["psm"] == 0x14]
    groups = {}
    for s in S:
        groups.setdefault((s["tbp"], tuple(int(round(c)) for c in s["uv"])), []).append(s)
    return sorted(((k[0], k[1], v) for k, v in groups.items()), key=lambda g: (g[0], g[1][1], g[1][0]))


def list_screen(a, screen):
    """SCREEN or SCREEN:TBP,TBP (only those sheets in the picture)."""
    from PIL import Image, ImageDraw
    screen, _, keep = screen.partition(":")
    keep = {int(t, 16) for t in keep.split(",")} if keep else None
    sub, vr = SCREENS[screen]
    d = a.read(copies(a, vr)[0])
    sh = sheets(d)
    ps = pieces(a.read(sub), sh)
    grey = np.arange(16, dtype=np.uint8) * 17
    tiles = []
    with open(os.path.join(ROOT, "work", "pic_%s.tsv" % screen), "w", encoding="utf-8") as o:
        for i, (tbp, uv, ss) in enumerate(ps):
            u0, v0, u1, v1 = uv
            x0, y0, x1, y1 = ss[0]["xy"]
            o.write("%d\t%x\t%d,%d,%d,%d\t%d\t%d,%d,%d,%d\n" % (i, tbp, u0, v0, u1, v1, len(ss), x0, y0, x1, y1))
            if u1 > u0 and v1 > v0 and (keep is None or tbp in keep) and sh[tbp][1][v0:v1, u0:u1].size:
                crop = Image.fromarray(grey[sh[tbp][1][v0:v1, u0:u1]])
                tiles.append((i, "%d %x %d,%d %dx%d" % (i, tbp, u0, v0, u1 - u0, v1 - v0),
                              crop.resize((crop.width * 2, crop.height * 2), Image.NEAREST)))
    width, x, y, rowh, places = 1600, 0, 0, 0, []
    for i, label, im in tiles:
        w = max(im.width, 8 * len(label))
        if x + w > width:
            x, y, rowh = 0, y + rowh + 16, 0
        places.append((x, y, label, im))
        x += w + 8
        rowh = max(rowh, im.height)
    out = Image.new("RGB", (width, y + rowh + 16), (40, 40, 90))
    dr = ImageDraw.Draw(out)
    for x, y, label, im in places:
        out.paste(im.convert("RGB"), (x, y + 13))
        dr.text((x, y), label, fill=(255, 255, 0))
    path = os.path.join(ROOT, "captures", "m8", "%s_pieces.png" % screen)
    os.makedirs(os.path.dirname(path), exist_ok=True)
    out.save(path)
    print(len(ps), "pieces ->", path)


def render(text, w, h, px=None, align="centre", italic=False):
    """-> float array (h, w) 0..1: TEXT drawn white, anti-aliased, fitted into w x h."""
    from PIL import Image, ImageDraw, ImageFont
    px = px or max(8, int(h * 0.8))
    while True:
        font = ImageFont.truetype(TTF, px * 8)
        box = font.getbbox(text)
        cap = font.getbbox("H")
        tw = (box[2] - box[0]) / 8 + (px * 0.25 if italic else 0)
        if tw * MIN_SQUEEZE <= w - 2 or px <= 8:
            break
        px -= 1
    big = Image.new("L", (box[2] - box[0] + 16 + (px * 2 if italic else 0), h * 8), 0)
    ImageDraw.Draw(big).text((8 - box[0], (h * 8 - (cap[3] - cap[1])) // 2 - cap[1]), text, font=font, fill=255)
    if italic:
        sh = 0.25
        big = big.transform(big.size, Image.AFFINE, (1, sh, -sh * big.height, 0, 1, 0), Image.BICUBIC)
    nw = max(1, min(w - 2, int(round(big.width / 8))))
    small = big.resize((nw, h), Image.LANCZOS)
    out = np.zeros((h, w), dtype=np.float32)
    x = {"left": 1, "right": w - 1 - nw}.get(align, (w - nw) // 2)
    out[:, x:x + nw] = np.asarray(small, dtype=np.float32) / 255
    return out


def load_specs(screen):
    path = os.path.join(ROOT, "script", "pictures", screen + ".tsv")
    if not os.path.exists(path):
        return []
    out = []
    for line in open(path, encoding="utf-8"):
        if not line.strip() or line.startswith("#"):
            continue
        f = line.rstrip("\n").split("\t")
        opts = f[3].split() if len(f) > 3 else []
        rects = [tuple(int(c) for c in r.split(",")) for r in f[1].split(";")]
        out.append((int(f[0], 16), rects, f[2].replace("\\n", "\n"), opts))
    return out


def draw(text, w, h, opts):
    """-> float array (h, w) 0..1 of TEXT with the spec options (lines, align, italic, blur)."""
    px = next((int(o[3:]) for o in opts if o.startswith("px=")), None)
    align = "left" if "left" in opts else "right" if "right" in opts else "centre"
    lines = text.split("\n")
    lh = h // len(lines)
    area = np.zeros((h, w), dtype=np.float32)
    for k, line in enumerate(lines):
        if line:
            area[k * lh:(k + 1) * lh] = render(line, w, lh, px, align, "italic" in opts)
            if "fill" in opts:  # stretch the ink to the full width
                from PIL import Image
                row = area[k * lh:(k + 1) * lh]
                ink = np.nonzero(row.max(axis=0) > 0.02)[0]
                im = Image.fromarray((row[:, ink.min():ink.max() + 1] * 255).astype(np.uint8))
                area[k * lh:(k + 1) * lh] = np.asarray(im.resize((w, lh), Image.LANCZOS), dtype=np.float32) / 255
    blur = next((float(o[5:]) for o in opts if o.startswith("blur=")), 0)
    if blur:                    # glow copies: grown, blurred, brightest point at full level
        from PIL import Image, ImageFilter
        g = Image.fromarray((area * 255).astype(np.uint8)).filter(ImageFilter.MaxFilter(3))
        area = np.asarray(g.filter(ImageFilter.GaussianBlur(blur)), dtype=np.float32)
        area = area / max(float(area.max()), 1e-6)
    return area


def inker(regions):
    """How a sheet region stores ink -> (function ink 0..1 -> indices, background index). Most sheets: 0 =
    see-through, ink rising to the region's highest index. Some (crew captions, つづく): 0 = white ... 13 =
    near black, 14 = see-through; there full ink is 0."""
    px = np.concatenate([r.ravel() for r in regions])
    bg = int(np.bincount(px, minlength=16).argmax())
    if bg >= 14:
        lo = int(px.min())
        return (lambda c: np.where(c < 0.08, bg, np.rint(lo + (1 - c) * (13 - lo))).astype(np.uint8)), bg
    top = int(px.max()) or 15
    return (lambda c: np.rint(c * top).astype(np.uint8)), 0


def repoint(dat, s, tbp, uv, xy):
    """Rewrite packet S of DAT (bytearray): picture TBP, rectangle UV, screen rectangle XY."""
    lo = struct.unpack_from("<I", dat, s["off"])[0]
    struct.pack_into("<I", dat, s["off"], (lo & ~0x3FFF) | tbp)
    ou0, ov0, ou1, ov1 = s["uv"]
    ox0, oy0, ox1, oy1 = s["xy"]
    q = s["off"] + 0x20
    for k in range(4):
        u, v, _, _, x, y, _, _ = struct.unpack_from("<4I4i", dat, q + 32 * k)
        nu = uv[0] if u / 16 == ou0 else uv[2]
        nv = uv[1] if v / 16 == ov0 else uv[3]
        nx = xy[0] if x / 16 == ox0 else xy[2]
        ny = xy[1] if y / 16 == oy0 else xy[3]
        struct.pack_into("<II", dat, q + 32 * k, int(nu * 16), int(nv * 16))
        struct.pack_into("<ii", dat, q + 32 * k + 16, int(nx * 16), int(ny * 16))


def apply(a, only=None):
    """Draw the English of script/pictures/*.tsv into the word sheets. -> number of pieces drawn.
    Screens that load the same .vrm share one spec file (named after the first of them in SCREENS).
    A spec with several rectangles (r1;r2;...) joins pieces drawn side by side (letters with gaps between):
    the English goes into free space on a sheet, each packet of the first piece is stretched over the whole
    span (to the right end of its partner in the last piece: same palette, same line), the others get no width."""
    from PIL import Image, ImageFilter
    groups = {}
    for screen, (sub, vr) in SCREENS.items():
        if vr not in a.by_name or sub.split("@")[0] not in a.by_name:
            continue        # not on this disc (game 3 holds no game 2 story chapters)
        groups.setdefault(vr, []).append((screen, sub))
    n = 0
    for vr, members in groups.items():
        specs = load_specs(next(k for k, v in SCREENS.items() if v[1] == vr))   # spec named after the first
        # screen listed for the picture, present or not (game 3 entries reuse game 2's spec files)
        if not specs or (only and not any(m[0] in only for m in members)):
            continue
        places = copies(a, vr)
        d = bytearray(a.read(places[0]))
        sh = sheets(bytes(d))
        dats = {sub: bytearray(a.read(sub)) for _, sub in members}
        S = {sub: [s for s in sprites.sprites(bytes(dat)) if s["tbp"] in sh] for sub, dat in dats.items()}

        def uvkey(s):
            return tuple(int(round(c)) for c in s["uv"])
        replaced = {(tbp, r) for tbp, rects, _, _ in specs if len(rects) > 1 for r in rects}
        moves = []
        joins = []
        for tbp, rects, text, opts in specs:
            img = sh[tbp][1]
            top = max(int(img[r[1]:r[3], r[0]:r[2]].max()) for r in rects) or 15
            ink, bg = inker([img[r[1]:r[3], r[0]:r[2]] for r in rects])
            for u0, v0, u1, v1 in rects:
                img[v0:v1, u0:u1] = bg
            if len(rects) == 1:
                u0, v0, u1, v1 = rects[0]
                img[v0:v1, u0:u1] = ink(draw(text, u1 - u0, v1 - v0, opts))
            else:
                joins.append((tbp, rects, text, opts, top))
            n += 1
        # free space: sheet pixels in use + every packet rectangle that stays
        busy = {}
        for t, (_, img) in sh.items():
            m = img > 0
            for sub in S:
                for s in S[sub]:
                    if s["tbp"] == t and (t, uvkey(s)) not in replaced:
                        u0, v0, u1, v1 = uvkey(s)
                        m[v0:v1, u0:u1] = True
            busy[t] = np.asarray(Image.fromarray(m.astype(np.uint8) * 255).filter(ImageFilter.MaxFilter(3))) > 0

        def place(w, h, first):
            """Room for a w x h word: the full width if possible, else the widest free strip (>= 60%)."""
            order = [first] + [k for k in sh if k != first]
            for t in order:
                m = busy[t]
                for v in range(0, m.shape[0] - h + 1):
                    for u in range(0, m.shape[1] - w + 1):
                        if not m[v:v + h, u:u + w].any():
                            m[v:v + h, u:u + w] = True
                            return t, u, v, w
            best = (0,)
            for t in order:
                m = busy[t]
                for v in range(0, m.shape[0] - h + 1):
                    col = ~m[v:v + h].any(axis=0)
                    run = 0
                    for u in range(m.shape[1]):
                        run = run + 1 if col[u] else 0
                        if run > best[0]:
                            best = (run, t, u - run + 1, v)
            if best[0] < w * 0.6:
                raise SystemExit("picwords: no room on the sheets of %s for a %dx%d word" % (vr, w, h))
            run, t, u, v = best
            busy[t][v:v + h, u:u + run] = True
            return t, u, v, run

        used = set()

        def span_of(tbp, rects, text, opts):
            """Packets of the first piece and their partners. Default: partners on the same line with the
            same palette, the nearest to the right. "near": partners that touch the previous piece (gap
            -4..12 px, up to 10 px higher or lower; same palette preferred: a shadow copy may use another),
            each packet used once; a first piece without partners there is another word's, and is skipped."""
            near = "near" in opts
            spans = []
            for sub in S:
                firsts = [s for s in S[sub] if s["tbp"] == tbp and uvkey(s) == rects[0] and s["off"] not in used]
                for f in firsts:
                    last, hidden = f, []
                    for r in rects[1:]:
                        if near:
                            cands = [s for s in S[sub] if s["tbp"] == tbp and uvkey(s) == r and s["off"] not in used
                                     and s["off"] not in {h["off"] for h in hidden}
                                     and -4 <= s["xy"][0] - last["xy"][2] <= 12 and abs(s["xy"][1] - last["xy"][1]) <= 10]
                            cands.sort(key=lambda s: (s["tex0hi"] != f["tex0hi"], abs(s["xy"][1] - last["xy"][1]),
                                                      abs(s["xy"][0] - last["xy"][2])))
                        else:
                            cands = [s for s in S[sub] if s["tbp"] == tbp and uvkey(s) == r and
                                     s["tex0hi"] == f["tex0hi"] and s["xy"][1] == f["xy"][1] and s["xy"][0] > last["xy"][0]]
                            cands.sort(key=lambda s: s["xy"][0])
                        if not cands:
                            break
                        last = cands[0]
                        hidden.append(last)
                    if len(hidden) < len(rects) - 1:
                        if near:
                            continue
                        raise SystemExit("picwords: no partner for %s piece %s in %s" % (text, rects[len(hidden) + 1], sub))
                    if near:
                        used.update([f["off"]] + [h["off"] for h in hidden])
                    spans.append((sub, f, last, hidden))
            if not spans and not any(o.startswith("at=") for o in opts):
                raise SystemExit("picwords: no packets for %s" % text)
            return spans
        joins = [(tbp, rects, text, opts, top, span_of(tbp, rects, text, opts)) for tbp, rects, text, opts, top in joins]
        joins.sort(key=lambda j: -max([l["xy"][2] - f["xy"][0] for _, f, l, _ in j[5]] or [0]))
        for tbp, rects, text, opts, top, spans in joins:
            h = rects[0][3] - rects[0][1]
            full = int(max([l["xy"][2] - f["xy"][0] for _, f, l, _ in spans] or [0]))
            full = next((int(o[2:]) for o in opts if o.startswith("w=")), full)    # "w=N": N px wide on screen
            at = next((o[3:] for o in opts if o.startswith("at=")), None)
            if at:      # "at=TBP:U,V": a fixed place (sheet sets sharing one screen file need the same place)
                t, uv = at.split(":")
                t, (u, v) = int(t, 16), (int(c) for c in uv.split(","))
                w = full
                busy[t][v:v + h, u:u + w] = True
            else:
                t, u, v, w = place(full, h, tbp)
            sh[t][1][v:v + h, u:u + w] = np.rint(draw(text, w, h, opts) * top).astype(np.uint8)
            shift = 0 if "left" in opts else (full - w) // 2
            for sub, f, l, hidden in spans:
                for s in hidden:
                    r = uvkey(s)
                    moves.append((sub, s, s["tbp"], (r[0], r[1], r[0], r[3]),
                                  (s["xy"][0], s["xy"][1], s["xy"][0], s["xy"][3])))
                x0 = f["xy"][0] + shift
                moves.append((sub, f, t, (u, v, u + w, v + h), (x0, f["xy"][1], x0 + w, f["xy"][3])))
        for sub, s, t, uv, xy in moves:
            repoint(dats[sub], s, t, uv, xy)
        for tbp, (t, img) in sh.items():
            packed = sheet_bytes(t, img)
            d[t["off"]:t["off"] + len(packed)] = packed
        for pl in places[1:]:           # the copies must be the same file
            assert a.read(pl).rstrip(bytes(1)) == a.read(places[0]).rstrip(bytes(1)), pl
        for pl in places:
            a.replace(pl, bytes(d))
        for sub, dat in dats.items():
            if moves:
                a.replace(sub, bytes(dat))
    return n


def apply_shared(a):
    """script/pictures/shared.tsv: words on the button sheet that many .vrm files carry a copy of (GS 0x37C0,
    e.g. 次へ in vrm/sukippu.vrm, menyuu00-04, taitoru, omake00...). Every copy whose pixels there are the
    same as the first file's is redrawn. -> number of copies changed."""
    specs = load_specs("shared")
    if not specs:
        return 0
    want = {}
    ref = sheets(a.read(REF_SHARED))
    for tbp, rects, text, opts in specs:
        u0, v0, u1, v1 = rects[0]
        want[(tbp, rects[0])] = ref[tbp][1][v0:v1, u0:u1].copy()
    changed = 0
    for n in sorted(a.by_name):
        if not n.endswith(".vrm"):
            continue
        for place in copies(a, n):
            d = bytearray(a.read(place))
            try:
                sh = sheets(bytes(d))
            except Exception:  # noqa: BLE001
                continue
            hit = False
            for tbp, rects, text, opts in specs:
                u0, v0, u1, v1 = rects[0]
                if tbp not in sh or sh[tbp][1].shape[0] < v1 or sh[tbp][1].shape[1] < u1:
                    continue
                img = sh[tbp][1]
                if not (img[v0:v1, u0:u1] == want[(tbp, rects[0])]).all():
                    continue
                ink, _ = inker([img[v0:v1, u0:u1]])
                img[v0:v1, u0:u1] = ink(draw(text, u1 - u0, v1 - v0, opts))
                hit = True
            if hit:
                for t, img in sh.values():
                    raw = sheet_bytes(t, img)
                    d[t["off"]:t["off"] + len(raw)] = raw
                a.replace(place, bytes(d))
                changed += 1
    return changed


REF_SHARED = "vrm/sukippu.vrm@934"


def main(argv):
    from archive import Archives
    a = Archives()
    if argv[:1] == ["list"]:
        for screen in argv[1:] or SCREENS:
            list_screen(a, screen)
        return 0
    print(apply(a), "picture words drawn")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
