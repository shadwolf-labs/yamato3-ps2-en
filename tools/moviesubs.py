#!/usr/bin/env python3
r"""
Movie subtitles (milestone 9), drawn by the game over each movie frame (decision 2: not re-encoded).

The movie player (Sony PsIIlibmpeg, FUN_00161f30, NOTES.md "Movie player") decodes each 640 x 480 frame and
builds a DMA packet that uploads it into one of two frame buffers (A: GS page 0, B: page 150; 640 wide, CT32);
the screen shows rows 16..463 of each (DISPFB DBY 16, 448 lines). Two hooks:

  SUB_INIT  replaces `jal 0x17c838` at 0x17BA2C (movie start; game 2: jal 0x17c720 at 0x17B92C; game 1: jal 0x162d18
            at 0x161F80): frame counter 0, picks this movie's subtitle list by its number (DAT_0064fc4c, index in
            the path table at 0x63F620).
  SUB_KICK  replaces `jal 0x17b9a8` at 0x17BCFC (game 2: jal 0x17b8a8 at 0x17BBFC; game 1: jal 0x161ef8 at 0x162248; the DMA kick of a frame's packet, a0 = packet): counts the
            frame; if a subtitle is due, replaces the packet's END tag with a NEXT to our packet, which
            1. uploads our font (4-bit, 64 x up to 1024) and its 16 colours into rows of the same frame buffer the TV
               never shows (font: blocks 8-15 and 24-31 of pages 140..147, i.e. rows 464..479, columns 0..63 of
               a 128-wide texture; colours: block 0 = rows 0..7): the movie overwrites them every frame anyway,
               and nothing else in video memory is touched;
            2. sets up drawing into that frame buffer (context 1, all registers it uses are written: the movie
               player resets the GS at start and the game sets its own up again after the movie);
            3. draws one sprite per letter (white with a black outline, blended).
            No subtitle due: the END tag is put back.

Our code and data are an extra program block loaded just after the game's own data (at 0x605D00: the
start-up code's clearing loop overshoots its end, 0x605CC0, by 16 bytes); the heap
(newlib sbrk, start 0x605CC0 in the start-up code and at DAT_005ee3cc) starts after it instead. The heap's
highest end seen in any memory dump is 0x1DFB000 (during a movie), its limit 0x1F00000 (1 MB stack below
the top of memory), so the block's size comes off a margin of ~1 MB.

Subtitles: script/movies.json {"REM_00": [[start, end, "English"], ...]}, times in seconds (or "m:ss.s");
30 frames a second (all movies are 640 x 480, 30 fps). Lines wrap at WRAP pixels, at most 2 lines.

  python -X utf8 tools/moviesubs.py [--preview DIR]      (Pillow + numpy: no -I)
  from moviesubs import apply; apply(archives)           in tools/build.py
"""
import json
import math
import os
import re
import struct
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(HERE, "ps2"))
import mipsasm  # noqa: E402
import battlesubs  # noqa: E402
import narrsubs  # noqa: E402

SUBS = os.path.join(HERE, "..", "script", "movies.json")
CREDITS = os.path.join(HERE, "..", "script", "credits.json")
TTF = os.path.join(HERE, "from_ps1", "fonts", "DejaVuSans-Bold.ttf")
ENABLED = os.environ.get("YM_MOVIESUBS") != "0"     # YM_MOVIESUBS=0 builds without movie subtitles
BATTLE = os.environ.get("YM_BATTLESUBS") != "0"     # battle radio subtitles share our block (battlesubs.py;
                                                    # game 2 addresses ported 2026-12-05; YM_BATTLESUBS=0 leaves them out)
NARR = os.environ.get("YM_NARRSUBS") != "0"         # narration subtitles (narrsubs.py; needs battlesubs' code)
NARR_STUB = "\nNLOOKUP:\nNTICK:\n    jr    ra\n    nop\n"

# movie numbers (index in the path table at 0x63F620; game 2 0x63F520, game 1 0x5E8658)
MOVIES = ["SCEN_OPB", "SCEN_G", "SCEN_H", "SCEN_I", "SCEN_J", "SCEN_K", "REM_08", "REM_09", "REM_10", "REM_11",
          "REM_12", "REM_15", "SCEN_Y02",    # game 2's (0-12: not on game 3's disc)
          "SCEN_OPC", "SCEN_L", "SCEN_M", "SCEN_N", "SCEN_O", "SCEN_P", "SCEN_Q", "SCEN_R"]   # game 3 (13-20)
FPS = 30
OPENING = "SCEN_OPC"  # the movie the game plays at start-up (game 2: SCEN_OPB)

PX = 18             # letter size (pixels)
OUT = 2             # outline width
GH = 30             # glyph cell height in the font texture
ADV_EXTRA = 0       # extra spacing between letters
LINE = 24           # line step on screen
BOTTOM = 404        # top of the last line's cell (frame buffer rows; the TV shows 16..463)
BOTTOM_LB = 432     # same for 640 x 360 movies (picture rows 60..419): the bottom black bar
BAR = (420, 464)    # rows of that bar cleared every frame (the movie never redraws it)
TOPBAR = (16, 60)   # the top bar, cleared too: English for burned-in Japanese titles goes there
TOP = 26            # top of a caption's cell in the top bar
WRAP = 576          # widest line
CENTRE = 320
MAXG = 640          # sprites (letters and boxes) per frame

GAME_END = 0x65B800 # end of the game's data (.bss end) = old heap start (game 2: 0x65B700, game 1: 0x605CC0)
ORG = 0x65B840      # our block: the start-up code's clearing loop also writes the 16 bytes at GAME_END
ELF_BASE = 0x100000 - 0x1000      # file offset = address - ELF_BASE in the game's block
# game 3 (code matching against game 2, tools/re/codematch.py): game 2 0x17B92C/0x17c720, 0x17BBFC/0x17b8a8
HOOKS = {0x17BA2C: (0x0C000000 | 0x17c838 >> 2, "SUB_INIT"), 0x17BCFC: (0x0C000000 | 0x17b9a8 >> 2, "SUB_KICK")}
HEAP_LUI, HEAP_ADDIU, HEAP_PTR = 0x10006C, 0x100074, 0x64428C     # game 2 0x64418C, game 1 0x5EE3CC
FONT_W, FONT_H = 64, 1024       # the GS allows textures up to 1024 (TW/TH 10)
# GS addresses (blocks of 256 bytes; a page = 32 blocks) for frame buffer A (page 0) and B (page 150)
BUF_PAGE = (0, 150)


def font_tbp(buf):
    return (BUF_PAGE[buf] + 140) * 32 + 8


def clut_cbp(buf):
    return BUF_PAGE[buf] * 32


# ---------------------------------------------------------------------------------------------- the font
def palette():
    """15 (brightness, opacity) pairs: index 0 see-through, 1-4 black at 1/4..1 opacity, 5-15 grey..white."""
    pal = [(0.0, 0.0)] + [(0.0, a / 4) for a in range(1, 5)] + [(l / 10, 1.0) for l in range(0, 11)]
    return pal


def render_glyph(ch, font):
    from PIL import Image, ImageDraw, ImageFilter
    S = 8
    box = font.getbbox(ch)
    adv = font.getlength(ch) / S
    w = max(1, int(np.ceil(max(adv, box[2] / S))) + 2 * OUT + 2)
    big = Image.new("L", (w * S, GH * S), 0)
    ImageDraw.Draw(big).text(((OUT + 1) * S, int((OUT + PX * 1.05) * S)), ch, font=font, fill=255, anchor="ls")
    fill = np.asarray(big.resize((w, GH), Image.LANCZOS), dtype=np.float32) / 255
    ring = big.filter(ImageFilter.MaxFilter(2 * OUT * S + 1))
    edge = np.asarray(ring.resize((w, GH), Image.LANCZOS), dtype=np.float32) / 255
    alpha = np.maximum(edge, fill)
    lum = np.where(alpha > 0.01, fill / np.maximum(alpha, 0.01), 0)
    pal = palette()
    pa = np.array([p[1] for p in pal]), np.array([p[0] * p[1] for p in pal])
    d = (alpha[..., None] - pa[0]) ** 2 + (lum[..., None] * alpha[..., None] - pa[1]) ** 2
    idx = d.argmin(axis=2).astype(np.uint8)
    cols = np.nonzero(idx.any(axis=0))[0]
    if len(cols) == 0:
        return np.zeros((GH, 0), np.uint8), int(round(adv)), 0
    x0 = int(cols.min())
    return idx[:, x0:cols.max() + 1], int(round(adv)) + ADV_EXTRA, x0 - (OUT + 1)


def build_font():
    """-> font texture (FONT_H x FONT_W indices), glyph table {code: (u, v, w, adv, xoff)}."""
    from PIL import ImageFont
    font = ImageFont.truetype(TTF, PX * 8)
    tex = np.zeros((FONT_H, FONT_W), np.uint8)
    table = {}
    u = v = 0
    for code in range(32, 127):
        img, adv, xoff = render_glyph(chr(code), font)
        w = img.shape[1]
        if w == 0:
            table[code] = (0, 0, 0, adv, 0)
            continue
        if u + w > FONT_W:
            u, v = 0, v + GH
        assert v + GH <= FONT_H, "font texture full"
        tex[v:v + GH, u:u + w] = img
        table[code] = (u, v, w, adv, xoff)
        u += w + 1
    if u + 4 > FONT_W:
        u, v = 0, v + GH
    tex[v:v + 4, u:u + 4] = 4                  # solid black (index 4: black, opaque) for boxes
    table[BOX_CODE] = (u + 1, v + 1, 0, 0, 0)
    return tex, table, v + GH


# ---------------------------------------------------------------------------------------------- the text
BIAS = 1024         # x coordinates are stored + BIAS (XYOFFSET_1 = BIAS): letters may scroll off the left
BOX_CODE = 127      # glyph entry of a solid black block (black boxes)


def seconds(t):
    if isinstance(t, (int, float)):
        return float(t)
    m = re.match(r"^(\d+):(\d+(?:\.\d+)?)$", t)
    return int(m.group(1)) * 60 + float(m.group(2)) if m else float(t)


def clean(text):
    for a, b in (("’", "'"), ("‘", "'"), ("“", '"'), ("”", '"'), ("…", "..."),
                 ("—", "--"), ("–", "-"), ("é", "e")):
        text = text.replace(a, b)
    bad = [c for c in text if not (32 <= ord(c) < 127 or c == "\n")]
    if bad:
        raise SystemExit("moviesubs: letters not in the font: %r in %r" % (bad, text))
    return text


def width(line, table):
    return sum(table[ord(c)][3] for c in line)


def wrap(text, table, limit=WRAP, max_lines=2):
    lines = []
    for para in clean(text).split("\n"):
        cur = ""
        for word in para.split():
            t = (cur + " " + word).strip()
            if cur and width(t, table) > limit:
                lines.append(cur)
                cur = word
            else:
                cur = t
        lines.append(cur)
    if len(lines) > max_lines:
        raise SystemExit("moviesubs: more than %d lines: %r" % (max_lines, text))
    return lines


def movie_height(name):
    """640 x 480 movies fill the frame; 640 x 360 ones are drawn at rows 60..419 (black bars never redrawn)."""
    path = os.path.join(HERE, "..", "work", "disc", "MOVIE", name + ".PSS")
    d = open(path, "rb").read(1 << 16)
    i = d.find(b"\x00\x00\x01\xb3")
    return ((d[i + 5] & 15) << 8) | d[i + 6]


def layout(item, table, letterbox):
    """One subtitle -> (start frame, end frame, scroll, [("box", x0, y0, x1, y1) | ("text", x, y, line)])."""
    start, end, text = item[:3]
    opt = item[3] if len(item) > 3 else {}
    f0, f1 = int(round(seconds(start) * FPS)), int(round(seconds(end) * FPS))
    assert f1 > f0, item
    if "parts" in opt:                      # ready-made parts (ending roll blocks)
        return f0, f1, (opt.get("scroll", 0), opt.get("vscroll", 0)), [tuple(p) for p in opt["parts"]]
    parts = []
    if "box" in opt:
        parts.append(("box",) + tuple(opt["box"]))
    lines = wrap(text, table, opt.get("wrap", WRAP), opt.get("lines", 2))
    step = opt.get("line", LINE)
    bottom = opt.get("y", BOTTOM_LB if letterbox else BOTTOM)
    if opt.get("top"):
        bottom = TOP + step * (len(wrap(text, table, opt.get("wrap", WRAP), opt.get("lines", 2))) - 1)
    y = bottom - step * (len(lines) - 1)
    for line in lines:
        w = width(line, table)
        x = opt["x"] if opt.get("align") == "left" else opt.get("x", CENTRE) - w // 2
        parts.append(("text", x, y, line))
        y += step
    return f0, f1, (opt.get("scroll", 0), opt.get("vscroll", 0)), parts


def records(subs, table, letterbox):
    """One movie's list -> bytes. Header (10 x u16): flags (3 = clear both black bars every frame), bottom
    bar x0, y0, x1, y1, top bar x0, y0, x1, y1, 0. Then per subtitle (6 x u16) start, end, size, parts, scroll left, scroll up (1/16 px per frame; scrolling up clips to rows 60..419), and
    its parts: box = x0, y0, 0x8000, x1, y1; text = x, y, letters, letters (padded to even). x are + BIAS.
    Ends with start 0xFFFF. Subtitles may overlap in time (all due ones are drawn)."""
    out = bytearray(struct.pack("<10H", 3 if letterbox else 0, BIAS, BAR[0], BIAS + 640, BAR[1],
                                BIAS, TOPBAR[0], BIAS + 640, TOPBAR[1], 0))
    items = sorted((layout(it, table, letterbox) for it in subs), key=lambda r: r[0])
    for f0, f1, scroll, parts in items:
        body = bytearray()
        for p in parts:
            if p[0] == "box":
                body += struct.pack("<5H", p[1] + BIAS, p[2], 0x8000, p[3] + BIAS, p[4])
            else:
                chars = p[3].encode("ascii")
                body += struct.pack("<3H", p[1] + BIAS, p[2], len(chars)) + chars + (b"\0" if len(chars) % 2 else b"")
        out += struct.pack("<6H", f0, f1, 12 + len(body), len(parts), int(round(scroll[0] * 16)),
                           int(round(scroll[1] * 16))) + body
    return bytes(out + struct.pack("<6H", 0xFFFF, 0xFFFF, 12, 0, 0, 0))


def load():
    if not os.path.exists(SUBS):
        return {}
    data = json.load(open(SUBS, encoding="utf-8"))
    return {k: v for k, v in data.items() if not k.startswith("_") and v}


def credit_items(table):
    """script/credits.json -> {movie: [subtitle items]}: one item per piece of text, timed so the English
    moves with the Japanese credits (see the _note there)."""
    if not os.path.exists(CREDITS):
        return {}
    data = json.load(open(CREDITS, encoding="utf-8"))
    out = {}
    op = data.get(OPENING)
    if op:                                  # crawl to the left: x on screen at movie frame m = s - v * (m + 1)
        v, step = op["speed"], round(op["speed"] * 16) / 16
        items = []
        op_drift = [0]

        def piece(sx, y, text):
            words, cur = text.split(" "), ""
            for wd in words:                # a piece must stay under 384 px (letters past x 1023 wrap)
                t = (cur + " " + wd) if cur else wd
                if cur and width(t, table) > 360:
                    piece1(sx, y, cur)
                    sx += width(cur + " ", table)
                    cur = wd
                else:
                    cur = t
            if cur:
                piece1(sx, y, cur)

        def piece1(sx, y, text):
            m0 = int(math.ceil((sx - 640) / v - 1))
            x0 = int(round(sx - v * (m0 + 1)))
            m1 = m0 + int(math.ceil((x0 + width(text, table) + 4) / step)) + 1
            items.append([m0 / FPS, m1 / FPS, text, {"x": x0, "align": "left", "y": y, "lines": 1,
                                                     "wrap": 4000, "scroll": step}])

        last = -10 ** 6
        for sx, rows in op["blocks"]:
            # side by side (role, then its names) or, for one role, stacked (role over the names): the
            # narrower; a block that would touch the one before moves right (the drift is printed)
            side = [(0, r[0], 0, r[1]) for r in rows]
            roles = [r[0] for r in rows if r[0]]
            if len(roles) == 1 and len(rows) == 2:
                stacked = [(0, roles[0], 0, ""), (0, "", 0, ", ".join(r[1] for r in rows))]
            elif len(roles) == 1:
                stacked = [(0, roles[0], 0, ""), (0, "", 0, rows[0][1])]
            else:
                stacked = None
            nx = [width(r[0], table) + 14 if r[0] else None for r in rows]
            nx = [n if n is not None else (nx[0] or 0) for n in nx]
            w_side = max(n + width(r[1], table) for n, r in zip(nx, rows))
            w_st = max(width(roles[0], table), max(width(t[3], table) for t in stacked)) if stacked else 10 ** 6
            x = max(sx, last + 28)
            op_drift[0] = max(op_drift[0], x - sx)
            if os.environ.get("YM_CREDDEBUG"):
                print(sx, x - sx, min(w_side, w_st), rows[0][0])
            if w_st < w_side:
                for (_, role, _, names), y in zip(stacked, op["rows"]):
                    if role:
                        piece(x, y, role)
                    if names:
                        piece(x, y, names)
                last = x + w_st
            else:
                for (_, role, _, names), y, n in zip(side, op["rows"], nx):
                    if role:
                        piece(x, y, role)
                    piece(x + n, y, names)
                last = x + w_side
        out[OPENING] = items
        if op_drift[0] > 150:
            print("credits: opening English up to %d px behind the Japanese" % op_drift[0])
    fr = data.get("SCEN_F")
    if fr:                                  # roll upwards: a line at roll row r is at buffer row
        v, m00 = fr["speed"], fr["first_frame"]   # r + 60 - v * (m - first_frame) at movie frame m
        stop, end = fr["stop"], fr["end"]
        ystop = lambda r: r + 60 - v * (stop - m00)
        items = []
        bx0, br0, bx1, br1 = fr["box"]
        m0 = int(math.floor(m00 + (br0 - 360) / v))
        y0 = int(round(br0 + 60 - v * (m0 - m00)))
        items.append([m0 / FPS, stop / FPS, "", {"box": [bx0, y0, bx1, y0 + br1 - br0], "vscroll": v}])
        items.append([stop / FPS, end / FPS, "", {"box": [bx0, max(60, int(ystop(br0))), bx1,
                                                         int(ystop(br1))]}])
        for r, kind, *texts in fr["lines"]:
            if kind == "c":
                parts = [(320 - width(texts[0], table) // 2, texts[0])]
            elif kind == "pair":
                parts = [(300 - width(texts[0], table), texts[0]), (340, texts[1])]
            else:
                parts = [(100, texts[0]), (552 - width(texts[1], table), texts[1])]
                assert 100 + width(texts[0], table) + 16 < parts[1][0], "credits: cast line too long: %s" % texts
            r -= 4                               # our letters sit lower in their box than the Japanese
            m0 = int(math.floor(m00 + (r - 360) / v))
            if m0 >= stop:
                continue
            y = int(round(r + 60 - v * (m0 - m00)))
            m1 = min(stop, m0 + int(math.ceil((y + GH - 60) / v)) + 1)
            for x, t in parts:
                items.append([m0 / FPS, m1 / FPS, t, {"x": x, "align": "left", "y": y, "lines": 1,
                                                      "wrap": 4000, "vscroll": v}])
                if m1 == stop and ystop(r) >= 60:
                    items.append([stop / FPS, end / FPS, t, {"x": x, "align": "left", "y": int(round(ystop(r))),
                                                             "lines": 1, "wrap": 4000}])
        out["SCEN_F"] = items
    for name, fr in data.items():
        if isinstance(fr, dict) and "jlines" in fr:
            out[name] = roll_blocks(fr, table)
    return out


def roll_blocks(fr, table):
    """Ending roll hidden line by line (game 2's SCEN_K: pictures sit beside the cast list, so no big box).
    jlines = the Japanese lines [row, height, x0, x1] in the stitched roll; lines close together (gap under
    10 rows) form a block. Each block is ONE item: a black box over its Japanese and its English (so no
    later box can cover earlier English), scrolling up with the roll; blocks still on screen when the roll
    stops get a still copy until `end`. Measured in PCSX2: the picture runs 3 frames ahead of the frame
    counter our code reads, so first_frame and stop are 3 frames earlier than in the decoded movie."""
    v, m00, stop, end = fr["speed"], fr["first_frame"], fr["stop"], fr["end"]
    blocks = []
    for t, h, x0, x1 in sorted(fr["jlines"]):
        if blocks and t - blocks[-1]["b"] < 10:
            b = blocks[-1]
            b["b"], b["x0"], b["x1"] = max(b["b"], t + h), min(b["x0"], x0), max(b["x1"], x1)
        else:
            blocks.append({"t": t, "b": t + h, "x0": x0, "x1": x1, "texts": []})
    for r, kind, *texts in fr["lines"]:
        if kind == "c":
            parts = [(320 - width(texts[0], table) // 2, texts[0])]
        elif kind == "pair":
            parts = [(300 - width(texts[0], table), texts[0]), (340, texts[1])]
        else:
            parts = [(100, texts[0]), (552 - width(texts[1], table), texts[1])]
            assert 100 + width(texts[0], table) + 16 < parts[1][0], "credits: cast line too long: %s" % texts
        b = next(b for b in blocks if b["t"] - 2 <= r <= b["b"])
        for x, t in parts:
            if t:
                assert 0 <= x and x + width(t, table) <= 640, "credits: line too wide: %s" % t
                b["texts"].append((x, r - 4, t))
    items = []
    for b in blocks:
        ys = sorted({y for _, y, _ in b["texts"]})
        move = {ys[-1]: ys[-1]}                      # English lines at least 20 rows apart (the Japanese
        for y in reversed(ys[:-1]):                  # role lines are small): spread them upwards
            move[y] = min(y, min(move.values()) - 20)
        b["texts"] = [(x, move[y], t) for x, y, t in b["texts"]]
        x0 = min([b["x0"]] + [x for x, _, _ in b["texts"]]) - 6
        x1 = max([b["x1"]] + [x + width(t, table) for x, _, t in b["texts"]]) + 6
        top = min(b["t"] - 5, min(move.values()) + 2)
        bot = max(b["b"] + 5, max(y for _, y, _ in b["texts"]) + 24)
        m0 = int(math.floor(m00 + (top - 360) / v))
        if m0 >= stop:
            continue
        dy = int(round(60 - v * (m0 - m00)))          # roll row -> buffer row at m0
        m1 = min(stop, m0 + int(math.ceil((bot + dy - 60) / v)) + 1)
        parts = [("box", max(0, x0), top + dy, min(640, x1), bot + dy)]
        parts += [("text", x, y + dy, t) for x, y, t in b["texts"]]
        items.append([m0 / FPS, m1 / FPS, "", {"parts": parts, "vscroll": v}])
        sy = int(round(60 - v * (stop - m00)))
        if m1 == stop and bot + sy > 60:
            items.append([stop / FPS, end / FPS, "", {"parts": [
                ("box", max(0, x0), max(60, top + sy), min(640, x1), bot + sy)] +
                [("text", x, y + sy, t) for x, y, t in b["texts"]]}])
    return items


def simulate(rec, frame, table, tex, img):
    """Draw what SUB_KICK draws for `frame` from one movie's record bytes into img (480 x 640 x 3 float)."""
    pal = palette()
    al_t = np.array([p[1] for p in pal])
    lu_t = np.array([p[0] for p in pal]) * 255
    flags, bx0, by0, bx1, by1, tx0, ty0, tx1, ty1, _ = struct.unpack_from("<10H", rec, 0)

    def box(x0, y0, x1, y1):
        x0, x1 = max(0, x0 - BIAS), min(640, x1 - BIAS)
        img[max(0, y0):min(480, y1), x0:x1] = 0

    if flags:
        box(bx0, by0, bx1, by1)
        box(tx0, ty0, tx1, ty1)
    p = 20
    while True:
        f0, f1, size, n, scroll, vscroll = struct.unpack_from("<6H", rec, p)
        if f0 == 0xFFFF or frame < f0:
            break
        if frame < f1:
            shift = ((frame - f0) * scroll) >> 4
            vshift = ((frame - f0) * vscroll) >> 4
            top, bot = (60, 420) if vscroll else (0, 480)
            q = p + 12
            for _ in range(n):
                x, y, k = struct.unpack_from("<3H", rec, q)
                if k & 0x8000:
                    x1, y1 = struct.unpack_from("<2H", rec, q + 6)
                    y0, y1 = max(top, y - vshift), min(bot, y1 - vshift)
                    if y0 < y1:
                        box(x, y0, x1, y1)
                    q += 10
                    continue
                pen = x - shift
                y -= vshift
                c0, c1 = max(0, top - y), min(GH, bot - y)
                for c in rec[q + 6:q + 6 + k]:
                    u, v, w, adv, xoff = table[c]
                    sx = (pen + xoff) - BIAS
                    if w and -w < sx < 640 and c0 < c1:
                        g = tex[v + c0:v + c1, u:u + w]
                        a, l = al_t[g][..., None], lu_t[g][..., None]
                        lo, hi = max(0, -sx), min(w, 640 - sx)
                        reg = img[y + c0:y + c1, sx + lo:sx + hi]
                        reg[:] = reg * (1 - a[:, lo:hi]) + l[:, lo:hi] * a[:, lo:hi]
                    pen += adv
                q += 6 + k + (k & 1)
        p += size


# ---------------------------------------------------------------------------------------------- GS packets
def gif_tag(nloop, eop, flg, nreg, regs):
    lo = nloop | (eop << 15) | (flg << 58) | (nreg << 60)
    return struct.pack("<QQ", lo, regs)


def ad(reg, value):
    return struct.pack("<QQ", value, reg)


def dma_tag(qwc, tid, addr=0):
    return struct.pack("<IIQ", qwc | (tid << 28), addr, 0)


BITBLTBUF, TRXPOS, TRXREG, TRXDIR = 0x50, 0x51, 0x52, 0x53


def upload(dbp, dbw, psm, w, h):
    return (gif_tag(4, 0, 0, 1, 0xE) + ad(BITBLTBUF, (dbp << 32) | (dbw << 48) | (psm << 56)) + ad(TRXPOS, 0)
            + ad(TRXREG, w | (h << 32)) + ad(TRXDIR, 0))


def static_packet(buf, font_addr, font_qwc, font_rows, dyn_addr):
    """Upload font + colours, set up drawing into frame buffer `buf`; ends with NEXT -> dyn."""
    head = upload(font_tbp(buf), 2, 0x14, FONT_W, font_rows) + gif_tag(font_qwc, 0, 2, 0, 0)
    out = dma_tag(len(head) // 16, 1) + head
    out += dma_tag(font_qwc, 3, font_addr)
    clut = b"".join(struct.pack("<4B", int(round(l * 255)), int(round(l * 255)), int(round(l * 255)),
                                int(round(a * 128))) for l, a in palette())
    fbp = BUF_PAGE[buf]
    tex0 = (font_tbp(buf) | (2 << 14) | (0x14 << 20) | (6 << 26) | (10 << 30) | (1 << 34) | (1 << 35)
            | (clut_cbp(buf) << 37) | (0 << 51) | (0 << 55) | (0 << 56) | (1 << 61))
    env = [(0x4C, fbp | (10 << 16)),               # FRAME_1: FBP, FBW 10 (640), CT32, no mask
           (0x4E, (1 << 32)),                      # ZBUF_1: ZMSK
           (0x18, BIAS << 4),                      # XYOFFSET_1: x - BIAS
           (0x40, 639 << 16 | (479 << 48)),        # SCISSOR_1 0..639, 0..479
           (0x47, (1 << 16) | (1 << 17)),          # TEST_1: ZTE, ZTST always
           (0x42, 0x44),                           # ALPHA_1: (Cs - Cd) * As + Cd
           (0x49, 0), (0x4A, 0),                   # PABE, FBA_1
           (0x45, 0), (0x46, 1), (0x1A, 1),        # DTHE off, COLCLAMP, PRMODECONT
           (0x3F, 0),                              # TEXFLUSH
           (0x14, 0),                              # TEX1_1: nearest
           (0x08, 1 | (1 << 2)),                   # CLAMP_1: clamp
           (0x06, tex0),                           # TEX0_1 (loads the colours)
           (0x00, 6 | (1 << 4) | (1 << 6) | (1 << 8))]   # PRIM: sprite, textured, blended, UV
    if os.environ.get("YM_SUBDEBUG"):                  # plain red boxes instead of letters
        env[-1] = (0x00, 6)
        env.insert(-1, (0x01, 0xFF | (0x80 << 24)))
    body = (upload(clut_cbp(buf), 1, 0, 8, 2) + gif_tag(4, 0, 2, 0, 0) + clut
            + gif_tag(len(env), 0, 0, 1, 0xE) + b"".join(ad(r, v) for r, v in env))
    out += dma_tag(len(body) // 16, 2, dyn_addr) + body
    return out


# ---------------------------------------------------------------------------------------------- code
CODE = r"""
# STATE: 0 frame, 4 record pointer, 8/12 END tag of packet A/B (uncached), 16 scroll shift, 20 a0, 24 flags,
# 28..35 bottom bar box (u16 x0 y0 x1 y1), 36 ra, 40..56 s0..s4, 60..67 top bar box,
# 68 vertical shift, 72/76 rows drawn (clip top, bottom)
SUB_INIT:
    la    t0, STATE
    sw    zero, 0(t0)            # frame counter
    sw    zero, 4(t0)            # records (none)
    sw    zero, 8(t0)
    sw    zero, 12(t0)
    lui   t1, 0x65
    lw    t1, -0x3b4(t1)         # DAT_0064fc4c: movie number (game 2 DAT_0064fb4c, game 1 DAT_005f8ef8)
    sltiu t2, t1, NMOVIES
    beq   t2, zero, init_done
    sll   t1, t1, 2
    la    t2, TABLE
    addu  t2, t2, t1
    lw    t2, 0(t2)
    beq   t2, zero, init_done
    nop
    lhu   t1, 0(t2)              # header: flags, bar box
    sw    t1, 24(t0)
    lhu   t1, 2(t2)
    sh    t1, 28(t0)
    lhu   t1, 4(t2)
    sh    t1, 30(t0)
    lhu   t1, 6(t2)
    sh    t1, 32(t0)
    lhu   t1, 8(t2)
    sh    t1, 34(t0)
    lhu   t1, 10(t2)
    sh    t1, 60(t0)
    lhu   t1, 12(t2)
    sh    t1, 62(t0)
    lhu   t1, 14(t2)
    sh    t1, 64(t0)
    lhu   t1, 16(t2)
    sh    t1, 66(t0)
    addiu t2, t2, 20
    sw    t2, 4(t0)
init_done:
    j     0x17c838
    nop

SUB_KICK:                        # a0 = packet (passed on to 0x161ef8)
    la    t0, STATE
    sw    a0, 20(t0)
    sw    ra, 36(t0)
    sw    s0, 40(t0)
    sw    s1, 44(t0)
    sw    s2, 48(t0)
    sw    s3, 52(t0)
    sw    s4, 56(t0)
    lw    s0, 0(t0)              # s0 = this frame's number
    addiu t1, s0, 1
    sw    t1, 0(t0)
    lw    s1, 4(t0)              # s1 = records
    beq   s1, zero, out
    nop
    lui   t4, 0x65
    lw    t4, -0x3a0(t4)         # DAT_0064fc60: packet A (game 2 DAT_0064fb60, game 1 DAT_005f8f08)
    addiu t5, zero, 0
    beq   a0, t4, have_buf
    nop
    addiu t5, zero, 1
have_buf:                        # t5 = buffer (0 A, 1 B)
    sll   t6, t5, 2
    addu  t6, t6, t0
    lw    t7, 8(t6)              # saved END tag address (uncached) or 0
    bne   t7, zero, have_tag
    nop
    lui   t7, 0x2000
    or    t7, t7, a0             # walk the chain (uncached)
    li    t8, 30000
walk:
    lw    t9, 0(t7)
    srl   v0, t9, 28
    andi  v0, v0, 7
    addiu v1, zero, 7
    beq   v0, v1, found
    addiu v1, zero, 2
    beq   v0, v1, found
    addiu v1, zero, 1
    beq   v0, v1, w_cnt
    addiu v1, zero, 3
    beq   v0, v1, w_ref
    addiu v1, zero, 4
    beq   v0, v1, w_ref
    nop
    b     out                    # unexpected tag: leave the packet alone
    nop
w_cnt:
    andi  v0, t9, 0xffff
    sll   v0, v0, 4
    addu  t7, t7, v0
w_ref:
    addiu t8, t8, -1
    beq   t8, zero, out
    nop
    b     walk
    addiu t7, t7, 16
found:
    sw    t7, 8(t6)
have_tag:                        # t7 = END/NEXT tag of the movie packet (uncached)
    la    s2, DYN                # s2 = our sprite packet for this buffer (uncached)
    beq   t5, zero, dyn_a
    nop
    li    v1, DYNSIZE
    addu  s2, s2, v1
dyn_a:
    lui   v1, 0x2000
    or    s2, s2, v1
    addiu s3, s2, 32             # s3 = write pointer
    addiu s4, zero, 0            # s4 = sprites
    sw    zero, 68(t0)           # bars: no vertical shift, rows 0..479
    sw    zero, 72(t0)
    addiu v0, zero, 480
    sw    v0, 76(t0)
    lw    v0, 24(t0)
    beq   v0, zero, adv
    nop
    lhu   a1, 28(t0)             # clear the bottom bar
    lhu   a2, 30(t0)
    lhu   t8, 32(t0)
    jal   emit_box
    lhu   t9, 34(t0)
    lhu   a1, 60(t0)             # and the top bar
    lhu   a2, 62(t0)
    lhu   t8, 64(t0)
    jal   emit_box
    lhu   t9, 66(t0)
adv:                             # move the record pointer past subtitles that are over
    lhu   v0, 0(s1)
    li    v1, 0xffff
    beq   v0, v1, draw
    lhu   v1, 2(s1)
    sltu  v1, s0, v1
    bne   v1, zero, draw
    nop
    lhu   v1, 4(s1)
    addu  s1, s1, v1
    b     adv
    sw    s1, 4(t0)
draw:                            # every subtitle from there that has started and not ended
rec:
    lhu   v0, 0(s1)
    li    v1, 0xffff
    beq   v0, v1, built
    sltu  v1, s0, v0
    bne   v1, zero, built        # sorted by start: the rest start later
    nop
    lhu   v1, 2(s1)
    sltu  v1, s0, v1
    beq   v1, zero, rec_next
    nop
    subu  v1, s0, v0             # scroll shift = (frame - start) * scroll / 16
    lhu   t2, 8(s1)
    mult  v1, t2
    mflo  v1
    sra   v1, v1, 4
    sw    v1, 16(t0)
    subu  v1, s0, v0             # vertical shift, same way
    lhu   t2, 10(s1)
    mult  v1, t2
    mflo  v1
    sra   v1, v1, 4
    sw    v1, 68(t0)
    addiu v1, zero, 0            # rows drawn: 0..479, or 60..419 (the picture) when scrolling up
    addiu t8, zero, 480
    beq   t2, zero, rc_set
    nop
    addiu v1, zero, 60
    addiu t8, zero, 420
rc_set:
    sw    v1, 72(t0)
    sw    t8, 76(t0)
    lhu   t6, 6(s1)              # parts
    addiu t3, s1, 12
part:
    beq   t6, zero, rec_next
    nop
    lhu   a1, 0(t3)
    lhu   a2, 2(t3)
    lhu   a3, 4(t3)
    andi  v0, a3, 0x8000
    beq   v0, zero, text
    nop
    lhu   t8, 6(t3)              # box
    jal   emit_box
    lhu   t9, 8(t3)
    addiu t3, t3, 10
    b     part
    addiu t6, t6, -1
text:
    lw    v0, 16(t0)
    subu  a1, a1, v0
    lw    v0, 68(t0)
    subu  a2, a2, v0
    addiu t3, t3, 6
chr:
    beq   a3, zero, part_end
    nop
    lbu   v0, 0(t3)
    addiu t3, t3, 1
    jal   emit_glyph
    addiu a3, a3, -1
    b     chr
    nop
part_end:
    andi  v0, t3, 1
    addu  t3, t3, v0
    b     part
    addiu t6, t6, -1
rec_next:
    lhu   v1, 4(s1)
    b     rec
    addu  s1, s1, v1
built:
    beq   s4, zero, none
    nop
    sll   v0, s4, 1              # END tag: qwc = 1 + 2 * sprites
    addiu v0, v0, 1
    lui   v1, 0x7000
    or    v0, v0, v1
    sw    v0, 0(s2)
    sw    zero, 4(s2)
    li    v0, 0x8000             # GIF tag: REGLIST, 4 regs (UV XYZ2 UV XYZ2), EOP
    or    v0, v0, s4
    sw    v0, 16(s2)
    li    v0, 0x44000000
    sw    v0, 20(s2)
    li    v0, 0x5353
    sw    v0, 24(s2)
    sw    zero, 28(s2)
    la    v0, STATIC_A           # movie END tag -> NEXT to the static packet of this buffer
    beq   t5, zero, link
    nop
    la    v0, STATIC_B
link:
    lui   v1, 0x2000
    sw    v1, 0(t7)
    b     out
    sw    v0, 4(t7)
none:                            # nothing to draw: plain END tag
    lui   v1, 0x7000
    sw    v1, 0(t7)
    sw    zero, 4(t7)
out:
    lw    a0, 20(t0)             # the packet, as it came
    lw    ra, 36(t0)
    lw    s0, 40(t0)
    lw    s1, 44(t0)
    lw    s2, 48(t0)
    lw    s3, 52(t0)
    j     0x17b9a8
    lw    s4, 56(t0)

emit_glyph:                      # v0 = letter, a1 = pen x (+BIAS), a2 = y; uses v1 t1 t2 t4; a1 += advance
    sll   v0, v0, 4              # glyph entry: u, v, w, advance, x offset (16 bytes)
    la    v1, GLYPHS
    addu  v0, v0, v1
    lhu   t2, 4(v0)              # w
    beq   t2, zero, g_adv
    sltiu v1, s4, MAXG
    beq   v1, zero, g_adv
    nop
    lw    t8, 72(t0)             # glyph rows t8..t9 are inside the clip rows
    subu  t8, t8, a2
    bgez  t8, g_top
    nop
    addiu t8, zero, 0
g_top:
    lw    t9, 76(t0)
    subu  t9, t9, a2
    slti  v1, t9, GH
    bne   v1, zero, g_bot
    nop
    addiu t9, zero, GH
g_bot:
    slt   v1, t8, t9
    beq   v1, zero, g_adv
    nop
    lhu   v1, 0(v0)              # UV (u, v + t8)
    sll   v1, v1, 4
    lhu   t1, 2(v0)
    addu  t1, t1, t8
    sll   t1, t1, 20
    or    v1, v1, t1
    sw    v1, 0(s3)
    sw    zero, 4(s3)
    lh    t1, 8(v0)              # XYZ2 (pen + x offset, y + t8)
    addu  t1, t1, a1
    andi  t1, t1, 0x7ff          # off the left: wraps far right, outside the scissor
    sll   t1, t1, 4
    addu  t4, a2, t8
    sll   t4, t4, 20
    or    t1, t1, t4
    sw    t1, 8(s3)
    sw    zero, 12(s3)
    sll   t4, t2, 4              # (w, t9 - t8) in 12.4
    subu  t2, t9, t8
    sll   t2, t2, 20
    addu  t4, t4, t2
    addu  v1, v1, t4
    sw    v1, 16(s3)             # UV (u + w, v + t9)
    sw    zero, 20(s3)
    addu  t1, t1, t4
    sw    t1, 24(s3)             # XYZ2 (x + w, y + GH)
    sw    zero, 28(s3)
    addiu s3, s3, 32
    addiu s4, s4, 1
g_adv:
    lhu   v1, 6(v0)
    jr    ra
    addu  a1, a1, v1

emit_box:                        # a1, a2 = x0 (+BIAS), y0; t8, t9 = x1 (+BIAS), y1; uses v0 v1 t2 t4
    lw    v0, 68(t0)             # vertical shift, then clip to the rows drawn
    subu  a2, a2, v0
    subu  t9, t9, v0
    lw    v0, 72(t0)
    slt   v1, a2, v0
    beq   v1, zero, b_top
    nop
    or    a2, v0, zero
b_top:
    lw    v0, 76(t0)
    slt   v1, v0, t9
    beq   v1, zero, b_bot
    nop
    or    t9, v0, zero
b_bot:
    slt   v1, a2, t9
    beq   v1, zero, b_done
    nop
    sltiu v1, s4, MAXG
    beq   v1, zero, b_done
    nop
    la    v0, BOXGLYPH
    lhu   v1, 0(v0)              # UV: one texel of the solid black block
    sll   v1, v1, 4
    lhu   t2, 2(v0)
    sll   t2, t2, 20
    or    v1, v1, t2
    sw    v1, 0(s3)
    sw    zero, 4(s3)
    lui   t4, 0x10
    addiu t4, t4, 0x10
    addu  v1, v1, t4
    sw    v1, 16(s3)
    sw    zero, 20(s3)
    sll   t2, a1, 4
    sll   t4, a2, 20
    or    t2, t2, t4
    sw    t2, 8(s3)
    sw    zero, 12(s3)
    sll   t2, t8, 4
    sll   t4, t9, 20
    or    t2, t2, t4
    sw    t2, 24(s3)
    sw    zero, 28(s3)
    addiu s3, s3, 32
    addiu s4, s4, 1
b_done:
    jr    ra
    nop
"""


def build_blob(subs):
    tex, table, rows = build_font()
    rows = (rows + 7) // 8 * 8
    font_bytes = (tex[:rows, 0::2] | (tex[:rows, 1::2] << 4)).astype(np.uint8).tobytes()
    font_qwc = len(font_bytes) // 16
    subs = dict(subs)
    for k, items in credit_items(table).items():
        subs[k] = subs.get(k, []) + items
    lists = {MOVIES.index(k): records(v, table, movie_height(k) == 360) for k, v in subs.items()}
    for pair in filter(None, os.environ.get("YM_SUBTEST", "").split(",")):   # test discs only: FROM=TO
        src, dst = pair.split("=")                # shows FROM's subtitles on movie TO (e.g. one in Extras)
        lists[MOVIES.index(dst)] = lists.pop(MOVIES.index(src))
    g8 = bytearray(128 * 16)
    for code, (u, v, w, adv, xoff) in table.items():
        struct.pack_into("<5h", g8, code * 16, u, v, w, adv, xoff)
    dynsize = 32 + 32 * MAXG
    ns = narrsubs.build() if BATTLE and NARR else None
    bs = battlesubs.build(ns["widths"] if ns else None) if BATTLE else None
    ext = {"NMOVIES": len(MOVIES), "MAXG": MAXG, "DYNSIZE": dynsize, "GH16": GH << 4, "GH": GH}

    def layout(code_len):
        a = (ORG + code_len + 15) & ~15
        pos = {"STATE": a}
        a += 80
        pos["TABLE"] = a
        a += 4 * len(MOVIES)
        a = (a + 15) & ~15
        pos["GLYPHS"] = a
        pos["BOXGLYPH"] = a + 16 * BOX_CODE
        a += len(g8)
        for n in sorted(lists):
            pos["L%d" % n] = a
            a += (len(lists[n]) + 3) & ~3
        a = (a + 63) & ~63
        pos["FONT"] = a
        a += len(font_bytes)
        a = (a + 15) & ~15
        st = len(static_packet(0, 0, font_qwc, rows, 0))
        pos["STATIC_A"] = a
        a += st
        pos["STATIC_B"] = a
        a += st
        pos["DYN"] = a
        a += 2 * dynsize
        if bs:
            a = (a + 15) & ~15
            for k, v in bs["offs"].items():
                pos[k] = a + v
            pos["BDATA"] = a
            a += len(bs["blob"])
        if ns:
            a = (a + 15) & ~15
            for k, v in ns["offs"].items():
                pos[k] = a + v
            pos["NDATA"] = a
            a += len(ns["blob"])
        pos["END"] = (a + 255) & ~255
        return pos

    src = CODE + (battlesubs.CODE + (narrsubs.CODE if ns else NARR_STUB) if bs else "")
    if bs:
        ext.update(bs["consts"])
    if ns:
        ext.update(ns["consts"])
    names = [set(ext)] + [set(x["offs"]) for x in (bs, ns) if x]
    for i, n1 in enumerate(names):
        for n2 in names[i + 1:]:
            assert not n1 & n2, "moviesubs: a name used twice: %s" % (n1 & n2)
    code, _ = mipsasm.assemble(src, ORG, dict(ext, **layout(0x1000)), ee=True)
    pos = layout(len(code))
    code, sym = mipsasm.assemble(src, ORG, dict(ext, **pos), ee=True)
    assert layout(len(code)) == pos
    blob = bytearray(pos["END"] - ORG)
    blob[0:len(code)] = code
    for n in range(len(MOVIES)):
        if n in lists:
            struct.pack_into("<I", blob, pos["TABLE"] - ORG + 4 * n, pos["L%d" % n])
            blob[pos["L%d" % n] - ORG:pos["L%d" % n] - ORG + len(lists[n])] = lists[n]
    blob[pos["GLYPHS"] - ORG:pos["GLYPHS"] - ORG + len(g8)] = g8
    blob[pos["FONT"] - ORG:pos["FONT"] - ORG + len(font_bytes)] = font_bytes
    for buf, key in ((0, "STATIC_A"), (1, "STATIC_B")):
        p = static_packet(buf, pos["FONT"], font_qwc, rows, pos["DYN"] + buf * dynsize)
        blob[pos[key] - ORG:pos[key] - ORG + len(p)] = p
    if bs:
        blob[pos["BDATA"] - ORG:pos["BDATA"] - ORG + len(bs["blob"])] = bs["blob"]
    if ns:
        blob[pos["NDATA"] - ORG:pos["NDATA"] - ORG + len(ns["blob"])] = ns["blob"]
    return bytes(blob), sym, pos, tex[:rows], table, lists


def patch_elf(elf, blob, sym, end):
    """Add the blob as a second loaded block at ORG and move the heap start to `end`."""
    e = bytearray(elf)
    phoff, = struct.unpack_from("<I", e, 0x1C)
    phnum, = struct.unpack_from("<H", e, 0x2C)
    assert phnum == 1, "program already patched"
    t, off, va, pa, fs, ms, fl, al = struct.unpack_from("<8I", e, phoff)
    assert va + ms == GAME_END, hex(va + ms)

    def word(addr):
        return struct.unpack_from("<I", e, addr - ELF_BASE)[0]

    def put(addr, value):
        struct.pack_into("<I", e, addr - ELF_BASE, value & 0xFFFFFFFF)

    hooks = {**HOOKS, **(battlesubs.HOOKS if BATTLE else {})}
    for addr, (orig, label) in hooks.items():
        assert word(addr) == orig, "%x: %08x" % (addr, word(addr))
        put(addr, 0x0C000000 | (sym[label] >> 2) & 0x3FFFFFF)
    assert word(HEAP_LUI) == 0x3C040000 | (GAME_END + 0x8000) >> 16 and word(HEAP_ADDIU) == 0x24840000 | GAME_END & 0xFFFF, "heap start code"
    assert word(HEAP_PTR) == GAME_END, "heap pointer"
    put(HEAP_LUI, 0x3C040000 | ((end + 0x8000) >> 16))
    put(HEAP_ADDIU, 0x24840000 | (end & 0xFFFF))
    put(HEAP_PTR, end)
    pos = (len(e) + 63) & ~63
    e += bytes(pos - len(e)) + blob
    struct.pack_into("<8I", e, phoff + 32, 1, pos, ORG, ORG, len(blob), len(blob), 7, 0x10)
    struct.pack_into("<H", e, 0x2C, 2)
    return bytes(e)


def apply(a, preview=None):
    subs = load()
    if not ENABLED or not subs:
        return 0
    blob, sym, pos, tex, table, lists = build_blob(subs)
    elf = a.blob("ELF")
    new = patch_elf(bytes(elf), blob, sym, pos["END"])
    swap = os.environ.get("YM_MOVIESWAP")          # test discs only: the opening plays this movie instead
    if swap:                                       # (use with YM_SUBTEST=SWAP=SCEN_OPC)
        new = bytearray(new)
        s = ("cdrom0:\\MOVIE\\%s.PSS;1" % swap).encode().ljust(0x40, b"\0")
        at = 0x63F620 + 0x40 * MOVIES.index(OPENING) - ELF_BASE
        new[at:at + 0x40] = s
        print("  TEST: opening movie replaced by", swap)
    elf[:] = new
    a.dirty.add("ELF")
    if preview:
        os.makedirs(preview, exist_ok=True)
        save_preview(lists, tex, table, preview)
    return sum(len(v) for v in subs.values())


def save_preview(lists, tex, table, outdir):
    """Each subtitle as the game draws it (simulate() on the record bytes), on grey: one frame per subtitle
    start (+ 1 s for scrolling ones)."""
    from PIL import Image
    for n, rec in lists.items():
        frames, p = [], 20
        while True:
            f0, f1, size, _, scroll, _ = struct.unpack_from("<6H", rec, p)
            if f0 == 0xFFFF:
                break
            img = np.full((480, 640, 3), 90, np.float32)
            simulate(rec, f0 + (30 if scroll else 0), table, tex, img)
            frames.append(img[16:464])
            p += size
        Image.fromarray(np.vstack(frames).astype(np.uint8)).save(os.path.join(outdir, MOVIES[n] + ".png"))


def main(argv):
    from archive import Archives
    prev = argv[argv.index("--preview") + 1] if "--preview" in argv else None
    a = Archives()
    n = apply(a, prev)
    blob, sym, pos, tex, table, lists = build_blob(load())
    print(n, "movie subtitles; block %x-%x (%d bytes), heap now starts at %x" % (ORG, pos["END"], pos["END"] - ORG,
                                                                              pos["END"]))
    print("  code: SUB_INIT %x SUB_KICK %x; font %d rows" % (sym["SUB_INIT"], sym["SUB_KICK"], tex.shape[0]))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
