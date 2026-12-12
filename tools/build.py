#!/usr/bin/env python3
"""
Build a test disc with all English written so far.

  python -X utf8 tools/build.py OUT.iso [--jump SCENE] [--files-only]     (needs Pillow + numpy: no -I)

English lives in script/en/*.json: {"_scene": "note", "<key>": "English", ...}; keys are the message ids of
work/catalog.json (tools/catalog.py): "file:offset" of the first place a Japanese text appears; every copy of
that text gets the English. "\\n" in the English forces a new line; otherwise words wrap.

For each sub-file with English: each translated message's records (tools/entext.py) are appended after the
file's data (identical record lists shared) and the file's offset-table word repointed; the sub-file then
grows and moves if needed (tools/archive.py). The font with English letters (work/fonto00_en.fnt from
tools/enfont.py) replaces vrm/fonto00.fnt; the title screen gets its English subtitle (tools/title.py), the prologue its crew captions (tools/captions.py). The disc is written by tools/ps2/isopatch.py.

Layout follows the Japanese message: same first-line y and line step; the first line starts where the
Japanese one did, except dialogue after a "Name:" message, which starts after the English name (the speaker
read from the scene script, tools/catalog.py; if unknown, after the widest English name of that Japanese width); next lines start where the Japanese second line did (or one cell in); lines wrap at the wider
of the Japanese lines and the dialogue box (MAX_X).
"""
import glob
import json
import os
import re
import struct
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(HERE, "ps2"))
import entext  # noqa: E402
from archive import Archives, ROOT  # noqa: E402

EN = os.path.join(ROOT, "script", "en")
CAT = os.path.join(ROOT, "work", "catalog.json")
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from game import ORIGINAL, PAD
NAME_GAP = 5 * entext.UNIT      # pixels between "Name:" and the dialogue


def load_en(tolerant=False):
    """TOLERANT (dumps and checks only, never the build): skip a file another translator is writing."""
    en = {}
    for path in sorted(glob.glob(os.path.join(EN, "*.json"))):
        try:
            items = json.load(open(path, encoding="utf-8")).items()
        except ValueError:
            if not tolerant:
                raise
            continue
        for k, v in items:
            if not k.startswith("_") and v:
                if k in en and en[k] != v:
                    print("warning: %s translated differently in %s" % (k, os.path.basename(path)))
                en[k] = v
    return en


def is_name(m):
    return m["ja"].endswith("：") and len(m["lines"]) == 1 and m["lines"][0][0] == 0


def plan(m, name_x, en, scene=True):
    """(first_x, indent, max_x, y0, line_step) for a message. Story scenes wrap at the dialogue box; other
    screens (menus, save/load...) at the widest Japanese line of the message."""
    lines = m["lines"]
    j0, y0 = lines[0][0], lines[0][2]
    step = (lines[1][2] - lines[0][2]) if len(lines) > 1 else entext.LINE_Y
    sp = [k for k in m.get("speaker", []) if k]
    if j0 > 0 and sp and all(k in en for k in sp):   # known speaker(s): start after the English name
        first = max(entext.width(en[k]) * entext.UNIT + NAME_GAP for k in sp)
    else:
        first = name_x.get(j0, j0)
    if len(lines) > 1:
        indent = lines[1][0]
    else:
        indent = entext.INDENT if j0 > 0 else 0
    max_x = max(max(l[1] for l in lines), entext.MAX_X if scene else 0)
    return first, indent, max_x, y0, step


def log_rows(logmap, msgs, en):
    """English for the dialogue-log pieces of a chapter file (tools/logmap.py). The log shows a speaker's
    lines as one-row pieces; each scene line's English is wrapped to the log's row width and the rows of all
    lines of one speaker block are poured into that block's pieces in order (spare pieces at the end left
    empty; if a block has too few pieces, its last piece takes the rest, narrowed to fit). Names lose the
    colon. Returns {piece offset: text}."""
    if not logmap:
        return {}
    by_off = {m["off"]: m for m in msgs}
    width = max(l[1] for m in msgs for l in m["lines"])
    out = {}
    for off, key in logmap["names"].items():
        if key in en:
            out[off] = (en[key].rstrip(":"), 1.0)
    group_of = {}
    for offs, key in logmap["rows"]:
        for o in offs:
            group_of[o] = (tuple(offs), key)
    blocks, cur = [], []
    for m in msgs:          # file order = display order; a name piece starts a new block
        if m["off"] in logmap["names"]:
            blocks.append(cur)
            cur = []
        elif m["off"] in group_of and group_of[m["off"]] not in cur:
            cur.append(group_of[m["off"]])
    blocks.append(cur)
    for block in blocks:
        if not block or not all(k in en for _, k in block):
            continue
        pieces = [o for offs, _ in block for o in offs]
        x0 = by_off[pieces[0]]["lines"][0][0]
        for f in (1.0, 0.95, 0.9, 0.85, 0.8, 0.75):   # too few pieces: narrow the whole block evenly
            rows = []
            for _, key in block:
                rows += [t for _, t in entext.wrap(en[key].replace("\n", " "), x0, x0, x0 + (width - x0) / f)]
            if len(rows) <= len(pieces):
                break
        if len(rows) > len(pieces):
            rows[len(pieces) - 1:] = [" ".join(rows[len(pieces) - 1:])]
        rows += [""] * (len(pieces) - len(rows))
        for off, t in zip(pieces, rows):
            out[off] = (t, f)
    return out


def translate_file(data, msgs, en, report, logmap=None, scene=True):
    """Append English for translated messages of one sub-file; returns new bytes or None if unchanged."""
    inst = log_rows(logmap, msgs, en)
    todo = [m for m in msgs if m["key"] in en or m["off"] in inst]
    if not todo:
        return None
    # dialogue start positions: Japanese name width -> English name width (widest English name of that width)
    name_x = {}
    for m in msgs:
        if is_name(m) and m["key"] in en:
            jw = m["lines"][0][1]
            name_x[jw] = max(name_x.get(jw, 0), entext.width(en[m["key"]]) * entext.UNIT + NAME_GAP)
    data = bytearray(data)
    end = (len(data.rstrip(b"\0")) + 16 + 15) & ~15
    placed = {}
    for m in todo:
        if m["off"] in inst:    # a dialogue-log row: one line, as placed
            x0, y0 = m["lines"][0][0], m["lines"][0][2]
            right = max(l[1] for mm in msgs for l in mm["lines"])
            text, f = inst[m["off"]]
            rec = records(text, x0, x0, 1 << 20, y0, entext.LINE_Y, squeeze=right, scale=f)
            if (entext.width(text) * entext.UNIT * f + x0 > right) or f < 0.85:
                report["log row narrowed a lot"].append("%s(%s)" % (m["key"], m["off"]))
        else:
            first, indent, max_x, y0, step = plan(m, name_x, en, scene)
            center = None if scene else centred(m["lines"])
            if center:
                first, indent, max_x = center[0], center[0], center[1]
            parts = en[m["key"]].split("\n")
            old_spaces = entext.SPACES
            if SHORT_SPACES and len(en[m["key"]]) <= SHORT_SPACES and "\n" not in en[m["key"]]:
                entext.SPACES = True    # short battle labels: spaces as blank records (game 1's HARD_SHORT)
            if not scene and not center and len(parts) == len(m["lines"]):
                # hand-broken menu text, one English line per Japanese line: each starts where its
                # Japanese line did (quiz answers, lists), narrowed if wider than the message
                segs = line_segments(data, int(m["off"], 16)) if "\t" in en[m["key"]] else None
                rec, over = per_line(parts, m["lines"], max_x, step, segs=segs)
                if over:
                    report["menu text wider/longer than the Japanese"].append(m["key"])
            else:
                try:
                    rec = records(en[m["key"]], first, indent, max_x, y0, step, center=center)
                except Exception:
                    print("cannot lay out", m["key"], repr(en[m["key"]]), m["lines"])
                    raise
                wrapped = entext.wrap(en[m["key"]], first, indent, max_x)
                nlines = len(wrapped)
                if nlines > max(5, len(m["lines"])):   # the dialogue box holds 5 lines (checked)
                    report["too many lines"].append("%s (%d)" % (m["key"], nlines))
                if not scene and (nlines > len(m["lines"]) or
                                  max(x + entext.width(t) * entext.UNIT for x, t in wrapped) > max_x):
                    report["menu text wider/longer than the Japanese"].append(m["key"])
            entext.SPACES = old_spaces
        if m["ptr"] is None:    # no pointer found: write over the Japanese if it fits (in_place)
            if not in_place(data, m, rec):
                report["no pointer"].append("%s(%s)" % (m["key"], m["off"]))
            continue
        if rec not in placed:
            placed[rec] = end
            data[end:end + len(rec)] = rec
            end += len(rec)
        if m.get("ptrs"):       # offsets from a block inside the file (tools/catalog.relative_tables)
            for p, base in m["ptrs"]:
                struct.pack_into("<I", data, int(p, 16), placed[rec] - int(base, 16))
        else:
            struct.pack_into("<I", data, int(m["ptr"], 16), placed[rec])
    return bytes(data)


def in_place(data, m, rec):
    """Write English records over a message the catalogue found no pointer for (the game reaches some by
    walking past the message before, so the size must not change): the letters, then blank zero-width
    records of glyph 0 up to the Japanese record count, then the end mark where it was. False if the English
    has more letters than the Japanese has records."""
    k = (len(rec) - 16) // 80
    if k > m["n"] or k == 0:
        return False
    last = struct.unpack_from("<20I", rec, (k - 1) * 80)
    x, y = last[16], last[13]
    blank = struct.pack("<20I", 0, 0, 0, 0, 0x120, 0x120, 0, 0, *entext.CONST, x, y, 0, 1, x, last[17], 0, 1)
    off = int(m["off"], 16)
    assert entext.message_end(data, off) == off + m["n"] * 80 + 16
    data[off:off + m["n"] * 80 + 16] = rec[:-16] + blank * (m["n"] - k) + rec[-16:]
    return True


def line_segments(data, off):
    """Start x of each run of letters on each line of a Japanese message (a gap wider than a letter
    starts a new run: two columns on one line), lines in order of y."""
    rows = {}
    p = off
    while struct.unpack_from("<I", data, p)[0] != 0xFFFFFFFF:
        w = struct.unpack_from("<20I", data, p)
        rows.setdefault(w[13], []).append((w[12], w[16]))
        p += 80
    out = []
    for y in sorted(rows):
        xs = sorted(rows[y])
        starts = [xs[0][0]]
        for (a0, a1), (b0, b1) in zip(xs, xs[1:]):
            if b0 - a1 > 0x120:
                starts.append(b0)
        out.append(starts)
    return out


def per_line(parts, lines, max_x, step, min_scale=0.85, segs=None):
    """One English line per Japanese line, each where its Japanese line was; a line wider than the
    message is drawn narrower (down to MIN_SCALE, then it runs over). A tab in a line splits it into
    pieces placed at the Japanese line's runs (SEGS, from line_segments). Returns (records, ran over)."""
    out, over = b"", False
    for i, (t, l) in enumerate(zip(parts, lines)):
        pieces = t.split("\t")
        xs = segs[i] if segs and len(segs[i]) == len(pieces) else [l[0]] * len(pieces)
        if len(pieces) > 1 and xs[1:] == xs[:1] * (len(pieces) - 1):
            pieces, xs = [" ".join(pieces)], [l[0]]
        first = True
        for k, (piece, x) in enumerate(zip(pieces, xs)):
            right = xs[k + 1] - 0x90 if k + 1 < len(xs) else max_x
            w = entext.width(piece) * entext.UNIT
            f = 1.0 if x + w <= right or not w else max(min_scale, (right - x) / w)
            over |= x + w * f > right + 1
            r = bytearray(records(piece, x, x, 1 << 20, l[2], step, scale=f)[:-16])
            if i and first and r:
                struct.pack_into("<I", r, 0, struct.unpack_from("<I", r, 0)[0] | 0x10)   # new line mark
            if r:
                first = False
            out += r
    return out + struct.pack("<I", 0xFFFFFFFF) + bytes(12), over


def centred(lines):
    """(left, right) if the Japanese lines of a menu message are centred on one point (not all starting at
    the same x), else None."""
    if len(lines) < 2 or len({l[0] for l in lines}) == 1:
        return None
    mids = [(l[0] + l[1]) / 2 for l in lines]
    if max(mids) - min(mids) > 0x120:
        return None
    return min(l[0] for l in lines), max(l[1] for l in lines)


# Battle containers (dat/sp[a-d]NN.dat): the Comm Report sender line packs its pieces ("Unit {1}", "Flagship",
# the ship name) by letter widths and drops space records, so labels of up to HARD_SHORT characters get their
# spaces as blank glyph-0 records (game 1, NOTES.md "Comm Report sender line"); {_} forces one anywhere.
HARD_SHORT = 24
SHORT_SPACES = 0           # set per file in build(): HARD_SHORT for battle containers
PACKED = {"dat/organize.dat"}      # files with menus that pack letters by width (entext.SPACES)
# Picture and movie steps: (module, what it reports). Game 2's, switched on for game 3 one by one as each is
# checked against game 3's files (many screens are byte-identical to game 2's: NOTES.md "Shared with game 2").
STEPS_GAME2 = [("title2", "title packets changed"), ("picwords", "picture words drawn"),
               ("goglow", "game over glow drawn"),
               ("picwords:apply_shared", "button-sheet copies changed"),
               ("tutopages", "training pages drawn"),
               ("banners2", "mission banners drawn"),
               ("cards", "story cards drawn"),
               ("engu", "reinforcement cards drawn"),
               ("recaps", "recap pages drawn"), ("trpcaps", "story captions drawn"),
               ("hmmpages", "ground-combat pages drawn"), ("prevdata", "carry-over screen drawn"),
               ("moviesubs", "movie subtitles")]
STEPS = [s for s in STEPS_GAME2 if s[0] in      # checked on game 3's files 2026-12-05 (cards, hmmpages:
         ("title2", "picwords", "goglow", "picwords:apply_shared", "tutopages", "banners2", "engu", "recaps", "trpcaps",
          "hmmpages", "prevdata", "moviesubs")]                         # game 2 story pictures, not on this disc; moviesubs: to port)


def records(text, first, indent, max_x, y0, step, squeeze=None, scale=1.0, center=None):
    old = entext.LINE_Y
    entext.LINE_Y = step
    try:
        return entext.records(text, first, indent, max_x, y0, squeeze, scale, center)
    finally:
        entext.LINE_Y = old


NUM = re.compile("[０-９]+")      # full-width digits


def expand_patterns(cat, en):
    """English with {1}, {2}... stands for every message whose Japanese differs only in its numbers
    (第１部隊２番艦... = "Unit 1, ship 2..."): {N} = the Nth number of that message's Japanese."""
    ja = {m["key"]: m["ja"] for f in cat["files"].values() for m in f["messages"]}
    pats = {NUM.sub("#", ja[k]): v for k, v in en.items() if "{1}" in v and k in ja}
    n = 0
    for k, t in ja.items():
        p = NUM.sub("#", t)
        if p in pats and (k not in en or "{1}" in en[k]):
            v = pats[p]
            for i, d in enumerate(NUM.findall(t), 1):
                v = v.replace("{%d}" % i, str(int(d.translate({c: 0x30 + c - 0xFF10 for c in range(0xFF10, 0xFF1A)}))))
            en[k] = v
            n += 1
    return n


def build(out, jump=None, files_only=False):
    global SHORT_SPACES
    cat = json.load(open(CAT, encoding="utf-8"))
    for f in cat["files"].values():      # positions are signed words (a line can start left of its box)
        for m in f["messages"]:
            m["lines"] = [[l[0] - (1 << 32) if l[0] >= 1 << 31 else l[0]] + l[1:] for l in m["lines"]]
    en = load_en()
    print("%d messages filled from number patterns" % expand_patterns(cat, en))
    a = Archives()
    font = open(os.path.join(ROOT, "work", "fonto00_en.fnt"), "rb").read()
    a.replace("vrm/fonto00.fnt", font)
    # Picture and movie steps (game 1's title, captions, picture words, banners, cards, reinforcement
    # cards, recaps, manual pages, movie subtitles) are switched on here one by one as each is ported to
    # game 2 (their pictures and addresses differ): STEPS = [(module, label), ...]
    import importlib
    for mod, label in STEPS:
        mod, _, fn = mod.partition(":")
        print(getattr(importlib.import_module(mod), fn or "apply")(a), label)
    report = {"no pointer": [], "too many lines": [], "log row narrowed a lot": [],
              "menu text wider/longer than the Japanese": []}
    logmap = json.load(open(os.path.join(ROOT, "work", "logmap.json"), encoding="utf-8"))
    changed = 0
    for name, f in cat["files"].items():
        # battle containers (spa/spd, ~6.6 MB each) are loaded whole into the heap, which had 13.5 MB free
        # in the training battle (NOTES.md "Battle files in memory"): English is appended like elsewhere
        # story scenes and reinforcement scenes (r00_*, most catalogued as dat/dummy.dat@sector: same place)
        scene = re.match(r"dat/(a01_|b\d\d_|c\d\d_|d0\d_|r00_)", name) is not None
        entext.SPACES = name in PACKED
        SHORT_SPACES = HARD_SHORT if re.match(r"dat/sp[a-d]\d\d\.dat$", name) else 0
        new = translate_file(a.read(name), f["messages"], en, report, logmap.get(name), scene)
        entext.SPACES = False
        SHORT_SPACES = 0
        if new is not None:
            a.replace(name, new)
            changed += 1
    used = {m["key"] for f in cat["files"].values() for m in f["messages"]}
    unknown = [k for k in en if k not in used]
    print("%d English messages, %d sub-files changed" % (len(en), changed))
    for k, v in report.items():
        if v:
            print("  %s: %d  %s" % (k, len(v), " ".join(v[:8])))
    if unknown:
        print("  keys not in the catalogue: %d  %s" % (len(unknown), " ".join(unknown[:8])))
    if jump is not None:
        import jump as jmp
        idx, nm = jmp.apply(a, int(jump) if str(jump).isdigit() else jump)
        print("  jump to scene %d (%s)" % (idx, nm))
    files = a.save(os.path.join(ROOT, "work", "build"))
    if files_only:
        return files
    import isopatch
    isopatch.build(ORIGINAL, out, {p: open(l, "rb").read() for p, l in files.items()}, pad=PAD)
    return files


def main(argv):
    if not argv:
        print(__doc__)
        return 2
    jump = None
    if "--jump" in argv:
        i = argv.index("--jump")
        jump = argv[i + 1]
        del argv[i:i + 2]
    build(argv[0], jump, "--files-only" in argv)
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
