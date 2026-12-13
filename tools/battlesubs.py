#!/usr/bin/env python3
"""
Battle radio subtitles (milestone 11): the "comm report" voices of the space battles (voice files E00-E03,
2,215 clips) mostly have no text in the game (orders, formation changes, "enemy sunk"...). While one plays,
its English is shown in the battle's help line (the line at the bottom of the screen); the help line comes
back when the voice ends. Built into the same added program block as the movie subtitles (tools/moviesubs.py).

How (NOTES.md "Voice clips" and "Battle subtitles"):
- VOICE_HOOK replaces the two calls of the voice start ($17A200: a0 file, a1 sector, a2 sector count) in the
  script command 0x63. For an E file (26..29) it looks up (file, sector) in BKEYS. If found and the help
  line exists (the message object of the pool at $21AD60 with flags 3 at x 0x2E0, y 0x1840), it releases
  the help line's letters from the letter cache, expands our message into BBUF (80-byte records, as the
  game's), loads its letters ($14C838, like script command 0x22 sub 3) and points the object at it.
- TICK runs once per frame (replacing the load of the packet pointer just before the frame's END tag in the
  three main loops). When the voice has ended (busy flag -0x5258(gp) = 0) for HOLD frames and the subtitle has
  been up MINF frames, it puts the help line back (letters released and reloaded). If the game changed the
  help line meanwhile it has already released ours: nothing to do.
- Messages: u16 per letter (glyph number; 0x8000|px = a space of px pixels; 0xFFFE new line; 0xFFFF end),
  letter widths in WIDTHS (pixels, one byte per glyph).

Text: script/battlevoices.tsv: clip (E00_012) <tab> keys <tab> event <tab> English. keys = the (voice file
: start sector) pairs the battle script plays the clip with, e.g. "27:10866" (voice tables of
dat/sbattle.dat, NOTES.md); event = kind of event (0-73, docs/battlevoices.md). Clips not listed get no
subtitle (the reports, already shown as battle messages).
Test discs: YM_BSUBTEST=1 shows a test line for every voice (also story voices).
"""
import json
import os
import struct
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import entext  # noqa: E402

ROOT = os.path.join(HERE, "..")
TSV = os.path.join(ROOT, "script", "battlevoices.tsv")
BTABLE = os.path.join(ROOT, "work", "btable.json")
FIRST_FILE = 26              # voice file number of E00 (E01 27, E02 28, E03 29)
MAX_X = 0x2200               # help line width (1/16 px; ~544 px)
MAXREC = 160                 # letters in one subtitle (BBUF)
HOLD = 40                    # frames the line stays after the voice ends (the loop ticks ~60 times a second)
MINF = 150                   # shortest time on screen (frames)
TEST = os.environ.get("YM_BSUBTEST") == "1"
# hooks: address -> (original word, our label)
# game 2 (found by code matching against game 1: tools/re/codematch.py): voice start $17A200 (game 1 $1609C8),
# one main loop (game 1 had three copies), packet pointer -0x5368(gp) (game 1 -0x5A28), voice busy
# -0x5258(gp) (-0x5928), message pool $21AD60 (game 1 $1FFBA0), letter cache $14C838/$14CAE0 ($148250/$1484F8),
# upload list $1ACA40 ($191A00)
# game 3 (matched against game 2): voice start $17A300, calls at $17A464/$17A54C, main loop $173B00; data +0x100
# (pool $21AE60, upload list $1ACB40); gp $654CF0 (+0x100), so gp offsets are unchanged; letter cache unchanged.
HOOKS = {0x17A464: (0x0C05E8C0, "VOICE_HOOK"), 0x17A54C: (0x0C05E8C0, "VOICE_HOOK"),
         0x173B00: (0x8F82AC98, "TICK")}


def load():
    """-> {clip: (set of (file, sector), English)}"""
    rows = {}
    if os.path.exists(TSV):
        for line in open(TSV, encoding="utf-8"):
            if not line.strip() or line.startswith("#"):
                continue
            f = line.rstrip("\n").split("\t")
            if len(f) >= 4 and f[3].strip():
                keys = {tuple(int(x) for x in k.split(":")) for k in f[1].split(",")}
                rows[f[0]] = (keys, f[3].strip())
    return rows


def clip_keys():
    """clip name -> set of (file, sector) the battle script plays it with (work/btable.json: for making
    the tsv only)."""
    out = {}
    for ev in json.load(open(BTABLE)):
        for sec, cnt, hits in ev:
            for e, k in hits[:1]:
                out.setdefault("%s_%03d" % (e, k), set()).add((FIRST_FILE + int(e[1:]), sec))
    return out


def encode(text):
    """English -> u16 list (see module notes); at most 2 lines of MAX_X."""
    lines = entext.wrap(text, 0, 0, MAX_X)
    if len(lines) > 2:
        raise SystemExit("battlesubs: more than 2 lines: %r" % text)
    out, used = [], {}
    for n, (x, line) in enumerate(lines):
        if n:
            out.append(0xFFFE)
        for tok in entext.tokens(line):
            glyph, px = entext.info(tok)
            if glyph is None:
                out.append(0x8000 | px)
            else:
                out.append(glyph)
                used[glyph] = px
    out.append(0xFFFF)
    if sum(1 for v in out if v < 0x8000) > MAXREC:
        raise SystemExit("battlesubs: too long: %r" % text)
    return out, used


def build(extra_widths=None):
    """-> dict: blob (data block), offs (label -> offset in the block), consts. extra_widths: glyph -> px
    of other users of EXPAND (narrsubs.py)."""
    rows = load()
    if TEST:
        rows = {"_test": (set(), "Test: battle radio subtitle. All ships, wing formation!")}
    msgs, index, widths = [], {}, {}
    entries = []
    for clip, (keys, text) in sorted(rows.items()):
        if text not in index:
            enc, used = encode(text)
            widths.update(used)
            index[text] = sum(len(m) for m in msgs) * 2
            msgs.append(enc)
        for f, sec in sorted(keys):
            assert sec < 0x10000
            entries.append((f << 16 | sec, index[text]))
    entries.sort()
    assert len({k for k, _ in entries}) == len(entries), "a clip key twice"
    widths.update(extra_widths or {})
    nglyph = max(widths) + 1 if widths else 1
    offs = {"BSTATE": 0}
    a = 32
    offs["BKEYS"] = a
    a += 8 * len(entries)
    offs["BMSG"] = a
    a += 2 * sum(len(m) for m in msgs)
    offs["WIDTHS"] = a
    a += nglyph
    a = (a + 15) & ~15
    offs["BBUF"] = a
    a += 80 * MAXREC + 16
    blob = bytearray(a)
    for i, (k, o) in enumerate(entries):
        struct.pack_into("<II", blob, offs["BKEYS"] + 8 * i, k, o)
    p = offs["BMSG"]
    for m in msgs:
        struct.pack_into("<%dH" % len(m), blob, p, *m)
        p += 2 * len(m)
    for g, px in widths.items():
        blob[offs["WIDTHS"] + g] = px
    consts = {"NKEYS": len(entries), "BTEST": int(TEST), "HOLD": HOLD, "MINF": MINF}
    return {"blob": bytes(blob), "offs": offs, "consts": consts, "count": len(entries)}


CODE = r"""
# ---- battle radio subtitles (tools/battlesubs.py). BSTATE: 0 active, 4 object, 8 its message, 12 its
# letter count, 16 frames shown, 20 frames since the voice ended, 24 test trigger (test discs), 28 our count
VOICE_HOOK:                      # a0 voice file, a1 sector, a2 sectors: then on to 0x17a200
    addiu sp, sp, -0x80
    sq    ra, 0(sp)
    sq    s0, 0x10(sp)
    sq    s1, 0x20(sp)
    sq    s2, 0x30(sp)
    sq    a0, 0x50(sp)
    sq    a1, 0x60(sp)
    sq    a2, 0x70(sp)
    lw    t0, -0x5258(gp)        # a voice is playing: the game refuses this one
    bne   t0, zero, vh_out
    slti  t0, a2, 4              # so does it for clips under 4 sectors
    bne   t0, zero, vh_out
    nop
    jal   NLOOKUP                # narration subtitles (narrsubs.py)
    nop
    sll   t0, a0, 16
    or    t0, t0, a1             # key = file << 16 | sector
    la    t1, BKEYS
    li    t2, NKEYS
vh_find:
    beq   t2, zero, vh_none
    nop
    lw    t3, 0(t1)
    beq   t3, t0, vh_found
    addiu t2, t2, -1
    b     vh_find
    addiu t1, t1, 8
vh_none:
    li    t0, BTEST
    beq   t0, zero, vh_out
    nop
    la    s0, BMSG               # test discs: the test line for any voice
    b     vh_go
    nop
vh_found:
    lw    s0, 4(t1)
    la    t0, BMSG
    addu  s0, s0, t0
vh_go:
    jal   SHOW
    move  a0, s0
vh_out:
    lq    ra, 0(sp)
    lq    s0, 0x10(sp)
    lq    s1, 0x20(sp)
    lq    s2, 0x30(sp)
    lq    a0, 0x50(sp)
    lq    a1, 0x60(sp)
    lq    a2, 0x70(sp)
    j     0x17a300
    addiu sp, sp, 0x80

SHOW:                            # a0 = compact message: shown in the help line (if there is one)
    addiu sp, sp, -0x40
    sq    ra, 0(sp)
    sq    s0, 0x10(sp)
    sq    s1, 0x20(sp)
    sq    s2, 0x30(sp)
    move  s0, a0
    la    s2, BSTATE
    lw    t0, 0(s2)
    beq   t0, zero, sh_new
    nop
    jal   RESTORE                # a subtitle is still up: put the help line back first
    nop
sh_new:
    jal   FIND_HELP
    nop
    beq   v0, zero, sh_out
    move  s1, v0
    lw    t0, 0x134(s1)          # the help line's message and letter count, kept
    sw    t0, 8(s2)
    lw    t1, 8(s1)
    sw    t1, 12(s2)
    beq   t0, zero, sh_show
    nop
    jal   RELEASE
    move  a0, t0
sh_show:
    la    a1, BBUF
    jal   EXPAND
    move  a0, s0
    sw    v0, 8(s1)
    sw    v0, 28(s2)             # our letter count, for KEEP
    la    a0, BBUF
    jal   ACQUIRE
    sw    a0, 0x134(s1)
    addiu t0, zero, 1
    sw    t0, 0(s2)
    sw    s1, 4(s2)
    sw    zero, 16(s2)
    sw    zero, 20(s2)
sh_out:
    lq    ra, 0(sp)
    lq    s0, 0x10(sp)
    lq    s1, 0x20(sp)
    lq    s2, 0x30(sp)
    jr    ra
    addiu sp, sp, 0x40

TICK:                            # replaces `lw v0, -0x5368(gp)` (packet pointer) before the END tag
    addiu sp, sp, -0x20
    sq    ra, 0(sp)
    la    t0, BSTATE
    li    t1, BTEST              # test discs: a non-zero word at BSTATE+24 (poked) shows the test line
    beq   t1, zero, tk_run
    nop
    lw    t1, 24(t0)
    beq   t1, zero, tk_run
    nop
    sw    zero, 24(t0)
    la    a0, BMSG
    jal   SHOW
    nop
    la    t0, BSTATE
tk_run:
    lw    t1, 0(t0)
    beq   t1, zero, tk_out
    nop
    jal   KEEP                   # the game set new help text over ours: ours back on top
    nop
    la    t0, BSTATE
    lw    t1, 0(t0)
    beq   t1, zero, tk_out
    lw    t2, 16(t0)
    addiu t2, t2, 1
    sw    t2, 16(t0)
    lw    t3, -0x5258(gp)        # voice still playing?
    beq   t3, zero, tk_quiet
    lw    t4, 20(t0)
    b     tk_out
    sw    zero, 20(t0)
tk_quiet:
    addiu t4, t4, 1
    sw    t4, 20(t0)
    slti  t5, t4, HOLD
    bne   t5, zero, tk_out
    slti  t5, t2, MINF
    bne   t5, zero, tk_out
    nop
    jal   RESTORE
    nop
tk_out:
    jal   NTICK                  # narration subtitles (narrsubs.py)
    nop
    lq    ra, 0(sp)
    addiu sp, sp, 0x20
    .word 0x70002CA9             # por a1, zero, zero: the replaced delay slot's work, redone
    jr    ra
    lw    v0, -0x5368(gp)

KEEP:                            # subtitle up, but the game has changed the help line's message (it
    addiu sp, sp, -0x30          # released ours then): keep its new one for later and show ours again;
    sq    ra, 0(sp)              # if the object is no longer the help line, drop the subtitle
    sq    s0, 0x10(sp)
    sq    s1, 0x20(sp)
    la    s0, BSTATE
    lw    s1, 4(s0)
    lw    t1, 0x134(s1)
    la    t2, BBUF
    beq   t1, t2, kp_out
    nop
    beq   t1, zero, kp_out       # cleared (ours released): wait for the game's next text
    lw    t3, 0(s1)
    addiu t4, zero, 3
    bne   t3, t4, kp_drop
    lw    t3, 0x20(s1)
    addiu t4, zero, 0x2E0
    bne   t3, t4, kp_drop
    lw    t3, 0x24(s1)
    addiu t4, zero, 0x1840
    bne   t3, t4, kp_drop
    nop
    sw    t1, 8(s0)              # the game's new message, to restore later
    lw    t3, 8(s1)
    sw    t3, 12(s0)
    jal   RELEASE
    move  a0, t1
    lw    t3, 28(s0)
    sw    t3, 8(s1)
    la    a0, BBUF
    jal   ACQUIRE
    sw    a0, 0x134(s1)
    b     kp_out
    nop
kp_drop:
    sw    zero, 0(s0)
kp_out:
    lq    ra, 0(sp)
    lq    s0, 0x10(sp)
    lq    s1, 0x20(sp)
    jr    ra
    addiu sp, sp, 0x30

RESTORE:                         # help line back (if it still shows ours); BSTATE.active = 0
    addiu sp, sp, -0x20
    sq    ra, 0(sp)
    sq    s0, 0x10(sp)
    la    s0, BSTATE
    sw    zero, 0(s0)
    lw    t0, 4(s0)
    lw    t1, 0x134(t0)
    la    t2, BBUF
    bne   t1, t2, rs_done        # the game changed the help line: it released ours itself
    nop
    jal   RELEASE
    move  a0, t2
    lw    t0, 4(s0)
    lw    t1, 8(s0)
    sw    t1, 0x134(t0)
    lw    t2, 12(s0)
    beq   t1, zero, rs_done
    sw    t2, 8(t0)
    jal   ACQUIRE
    move  a0, t1
rs_done:
    lq    ra, 0(sp)
    lq    s0, 0x10(sp)
    jr    ra
    addiu sp, sp, 0x20

FIND_HELP:                       # -> v0 = the help line: the last shown (flags 3) message object at
    li    t0, 0x21AE60           # x 0x2E0, y 0x1840 (slot 1 is the system help line; a battle's own
    addiu t1, zero, 128          # comes later), or 0
    move  v0, zero
fh_loop:
    lw    t2, 0(t0)
    addiu t3, zero, 3
    bne   t2, t3, fh_next
    lw    t2, 0x20(t0)
    addiu t3, zero, 0x2E0
    bne   t2, t3, fh_next
    lw    t2, 0x24(t0)
    addiu t3, zero, 0x1840
    bne   t2, t3, fh_next
    nop
    move  v0, t0
fh_next:
    addiu t1, t1, -1
    bne   t1, zero, fh_loop
    addiu t0, t0, 0x140
    jr    ra
    nop

RELEASE:                         # a0 = message: its letters out of the cache (0x14cae0 each)
    addiu sp, sp, -0x20
    sq    ra, 0(sp)
    sq    s0, 0x10(sp)
    move  s0, a0
rl_loop:
    lw    t0, 0(s0)
    bltz  t0, rl_done
    andi  t1, t0, 3
    bne   t1, zero, rl_next
    nop
    jal   0x14cae0
    lw    a0, 4(s0)
rl_next:
    b     rl_loop
    addiu s0, s0, 80
rl_done:
    lq    ra, 0(sp)
    lq    s0, 0x10(sp)
    jr    ra
    addiu sp, sp, 0x20

ACQUIRE:                         # a0 = message: letters into the cache (0x14c838), as script cmd 0x22/3
    addiu sp, sp, -0x20
    sq    ra, 0(sp)
    sq    s0, 0x10(sp)
    move  s0, a0
aq_loop:
    lw    t0, 0(s0)
    bltz  t0, aq_done
    andi  t1, t0, 3
    bne   t1, zero, aq_next
    addiu a1, s0, 24
    jal   0x14c838
    lw    a0, 4(s0)
aq_next:
    b     aq_loop
    addiu s0, s0, 80
aq_done:
    lw    t0, -0x5368(gp)        # packet: call the game's 0x1aca40 list, as the game does after uploads
    lui   t1, 0x5000
    sw    t1, 0(t0)
    li    t1, 0x1ACB40
    sw    t1, 4(t0)
    sw    zero, 8(t0)
    sw    zero, 12(t0)
    addiu t0, t0, 16
    sw    t0, -0x5368(gp)
    lq    ra, 0(sp)
    lq    s0, 0x10(sp)
    jr    ra
    addiu sp, sp, 0x20

EXPAND:                          # a0 = compact message -> records in a1 (BBUF, NBUF); v0 = letters
    move  t0, a1
    move  t1, zero               # x
    move  t2, zero               # y
    move  v0, zero
    move  t9, zero               # flags of the next letter (0x10: first of a new line)
ex_loop:
    lhu   t3, 0(a0)
    addiu a0, a0, 2
    ori   t4, zero, 0xFFFF
    beq   t3, t4, ex_end
    ori   t4, zero, 0xFFFE
    bne   t3, t4, ex_notnl
    nop
    move  t1, zero
    addiu t2, t2, 0x90
    b     ex_loop
    addiu t9, zero, 0x10
ex_notnl:
    andi  t4, t3, 0x8000
    beq   t4, zero, ex_glyph
    andi  t4, t3, 0x7FFF
    sll   t4, t4, 4
    b     ex_loop
    addu  t1, t1, t4
ex_glyph:
    la    t5, WIDTHS
    addu  t5, t5, t3
    lbu   t5, 0(t5)
    sll   t5, t5, 4              # width, 1/16 px
    sw    t9, 0(t0)
    move  t9, zero
    sll   t6, t3, 7              # glyph * 180
    sll   t7, t3, 5
    addu  t6, t6, t7
    sll   t7, t3, 4
    addu  t6, t6, t7
    sll   t7, t3, 2
    addu  t6, t6, t7
    sw    t6, 4(t0)
    sw    zero, 8(t0)
    sw    zero, 12(t0)
    slti  t7, t5, 0x121
    bne   t7, zero, ex_tw
    move  t8, t5
    addiu t8, zero, 0x120
ex_tw:
    sw    t8, 16(t0)
    addiu t7, zero, 0x120
    sw    t7, 20(t0)
    sw    zero, 24(t0)
    sw    zero, 28(t0)
    li    t7, 0x21411A40
    sw    t7, 32(t0)
    li    t7, 0x20070806
    sw    t7, 36(t0)
    addiu t7, zero, 6
    sw    t7, 40(t0)
    sw    zero, 44(t0)
    sw    t1, 48(t0)
    sw    t2, 52(t0)
    sw    zero, 56(t0)
    addiu t7, zero, 1
    sw    t7, 60(t0)
    addu  t8, t1, t5
    sw    t8, 64(t0)
    addiu t8, t2, 0x90
    sw    t8, 68(t0)
    sw    zero, 72(t0)
    sw    t7, 76(t0)
    addu  t1, t1, t5
    addiu t0, t0, 80
    b     ex_loop
    addiu v0, v0, 1
ex_end:
    addiu t4, zero, -1
    sw    t4, 0(t0)
    sw    zero, 4(t0)
    sw    zero, 8(t0)
    jr    ra
    sw    zero, 12(t0)
"""
