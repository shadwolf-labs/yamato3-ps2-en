#!/usr/bin/env python3
"""
Narration subtitles: voice clips the game plays with no text on screen. Game 3 (ported from game 1,
2026-12-13): the narrator of the chapters' short scenes (N02, file 94, one clip per scene, tools/narr_usage.py)
and the cast's messages (F00, file 25: played on the title screen and in the Extras). Game 1 found these from a
player's report; milestone 9 had assumed every story voice comes with a dialogue box.
Game 3 addresses (code-matched against game 1): voice start $17A300 (busy flag -0x5258(gp)), pool $21AE60,
free slot $14C7D0, zero fill $19D954, letter cache $14C838/$14CAE0.

While such a clip plays, its English is shown one line at a time near the top of the screen (user: the top,
so it never collides with the title menu or the dialogue box), timed from the clip's start.

How (same added program block as tools/moviesubs.py and tools/battlesubs.py):
- battlesubs.VOICE_HOOK (the game's voice start, a0 file, a1 sector) also looks the key (file << 16 | sector)
  up in NARKEYS; found: NSTART starts that clip's cue list, clock at 0.
- battlesubs.TICK (once per frame of the game's main loops) calls NTICK: the clock runs on the CPU's cycle
  counter (COP0 Count, 294.912 MHz), so cues follow real time whatever the loop's frame rate. A cue due:
  a text object of the game's pool (allocated with $14C7D0, filled from a copy of the system help line
  object, then placed) gets our message (records expanded into NBUF, letters loaded into the letter cache
  like script command 0x22 sub 3). Cue over: letters released, object freed (zeroed, as command 0x22 sub 1).
  If the game has reused or cleared the object meanwhile (scene change), ours is dropped without touching it.
  When the voice stops early (skipped), the line goes after HOLD frames.

Text: script/narration.json: clip -> {keys: [[file, sector], ...], y: top in pixels, cues: [[start, end,
English], ...]}. One line per cue (centred).
"""
import json
import os
import struct
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import entext  # noqa: E402

ROOT = os.path.join(HERE, "..")
JSON = os.path.join(ROOT, "script", "narration.json")
MAX_W = 624 * 16            # widest line (1/16 px): 8 px from each edge
SCREEN_W = 640 * 16
MAXREC = 90                 # letters in one line (NBUF)
HOLD = 20                   # frames a line stays after the voice stopped early
MS = 294912                 # COP0 Count cycles per millisecond
YUNIT = int(os.environ.get("YM_NARR_YUNIT", "16"))     # object y units per pixel
# game 1's system help line object, the template of ours: flags 3, scale 1.0, x 0x2E0, y 0x1840. Owner
# (+0x130): game 1 had its .data thread 0x1A1650; game 3 shows no such object in story scenes, and the drawing
# code ($109754) reads the owner only for flags 4/8 (objects attached to a model), so any lasting address
# does: the first scene thread of game 3's .data (0x1B87E8, owner of the Skip All bar's buttons).
TEMPLATE = bytes.fromhex(
    "03000000000000000000000000000000" "0000803f0000803f0000803f0000803f"
    "e0020000401800000100000000000000" "00000000000000000000000000000000"
    "0000803f0000803f0000803f0000803f" "68000000800000004200000000000000") + bytes(0x140 - 0x60)
TEMPLATE = TEMPLATE[:0x130] + struct.pack("<I", 0x1B87E8) + bytes(12)
assert len(TEMPLATE) == 0x140


def load():
    if not os.path.exists(JSON):
        return {}
    return {k: v for k, v in json.load(open(JSON, encoding="utf-8")).items() if not k.startswith("_")}


def encode(text):
    """one line -> (u16 list, width in 1/16 px, used glyph widths)"""
    lines = entext.wrap(text, 0, 0, 10 ** 6)
    assert len(lines) == 1, text
    out, used, w = [], {}, 0
    for tok in entext.tokens(lines[0][1]):
        glyph, px = entext.info(tok)
        if glyph is None:
            out.append(0x8000 | px)
        else:
            out.append(glyph)
            used[glyph] = px
        w += px * 16
    out.append(0xFFFF)
    if w > MAX_W:
        raise SystemExit("narrsubs: line too wide (%d px): %r" % (w // 16, text))
    if sum(1 for v in out if v < 0x8000) > MAXREC:
        raise SystemExit("narrsubs: too many letters: %r" % text)
    return out, w, used


def build():
    """-> dict: blob, offs (label -> offset), consts, widths (glyph -> px, merged into battlesubs' WIDTHS)."""
    rows = load()
    msgs, msg_at, widths = [], {}, {}
    lists, entries = [], []
    nbytes = 0
    for clip, v in sorted(rows.items()):
        cues = []
        for start, end, text in v["cues"]:
            if text not in msg_at:
                enc, w, used = encode(text)
                widths.update(used)
                msg_at[text] = (nbytes, w)
                msgs.append(enc)
                nbytes += 2 * len(enc)
            off, w = msg_at[text]
            x = max(0, (SCREEN_W - w) // 2)
            cues.append((int(round(start * 1000)), int(round(end * 1000)), x, int(v["y"]) * YUNIT, off))
        lists.append((clip, cues, v["keys"]))
    offs = {"NSTATE": 0, "NTEMPLATE": 64}
    a = 64 + 0x140
    offs["NARKEYS"] = a
    nkeys = sum(len(k) for _, _, k in lists)
    a += 8 * nkeys
    cue_at = {}
    offs["NCUES"] = a
    for clip, cues, _ in lists:
        cue_at[clip] = a - offs["NCUES"]
        a += 20 * len(cues) + 20
    offs["NMSG"] = a
    a += nbytes
    a = (a + 15) & ~15
    offs["NBUF"] = a
    a += 80 * MAXREC + 16
    blob = bytearray(a)
    blob[offs["NTEMPLATE"]:offs["NTEMPLATE"] + 0x140] = TEMPLATE
    keys = sorted((f << 16 | sec, cue_at[clip]) for clip, _, ks in lists for f, sec in ks)
    assert len({k for k, _ in keys}) == len(keys), "narrsubs: a key twice"
    for i, (k, o) in enumerate(keys):
        struct.pack_into("<II", blob, offs["NARKEYS"] + 8 * i, k, o)
    for clip, cues, _ in lists:
        p = offs["NCUES"] + cue_at[clip]
        for c in cues:
            struct.pack_into("<5I", blob, p, *c)
            p += 20
        struct.pack_into("<5I", blob, p, 0xFFFFFFFF, 0xFFFFFFFF, 0, 0, 0)
    p = offs["NMSG"]
    for m in msgs:
        struct.pack_into("<%dH" % len(m), blob, p, *m)
        p += 2 * len(m)
    consts = {"NNKEYS": nkeys, "NHOLD": HOLD, "NMS": MS}
    return {"blob": bytes(blob), "offs": offs, "consts": consts, "widths": widths, "count": nkeys}


CODE = r"""
# ---- narration subtitles (tools/narrsubs.py). NSTATE: 0 active, 4 object (0: none), 8 next cue,
# 12 clock (ms), 16 last COP0 Count, 20 leftover cycles, 24 cue on screen (its end ms; 0: none),
# 28 frames since the voice stopped, 32 cue list start
NLOOKUP:                         # a0 file, a1 sector: start the clip's cues if it has any (keeps a0-a2)
    sll   t0, a0, 16
    or    t0, t0, a1
    la    t1, NARKEYS
    li    t2, NNKEYS
nl_find:
    beq   t2, zero, nl_out
    nop
    lw    t3, 0(t1)
    beq   t3, t0, nl_found
    addiu t2, t2, -1
    b     nl_find
    addiu t1, t1, 8
nl_found:
    addiu sp, sp, -0x50
    sq    ra, 0(sp)
    sq    a0, 0x10(sp)
    sq    a1, 0x20(sp)
    sq    a2, 0x30(sp)
    lw    t3, 4(t1)
    la    t4, NCUES
    addu  t3, t3, t4
    sw    t3, 0x40(sp)
    jal   NHIDE                  # a line still up from an earlier clip: off first
    nop
    la    t0, NSTATE
    lw    t3, 0x40(sp)
    sw    t3, 8(t0)
    sw    t3, 32(t0)
    sw    zero, 12(t0)
    .word 0x40094800             # mfc0 t1, Count
    sw    t1, 16(t0)
    sw    zero, 20(t0)
    sw    zero, 28(t0)
    addiu t1, zero, 1
    sw    t1, 0(t0)
    lq    ra, 0(sp)
    lq    a0, 0x10(sp)
    lq    a1, 0x20(sp)
    lq    a2, 0x30(sp)
    addiu sp, sp, 0x50
nl_out:
    jr    ra
    nop

NTICK:                           # once per frame
    addiu sp, sp, -0x30
    sq    ra, 0(sp)
    sq    s0, 0x10(sp)
    sq    s1, 0x20(sp)
    la    s0, NSTATE
    lw    t0, 0(s0)
    beq   t0, zero, nt_out
    nop
    lw    t1, 4(s0)              # our object still ours? (scene change: the game cleared or reused it)
    beq   t1, zero, nt_clock
    nop
    lw    t2, 0x134(t1)
    la    t3, NBUF
    beq   t2, t3, nt_clock
    nop
    sw    zero, 4(s0)            # lost: forget it (the game released its letters)
    sw    zero, 24(s0)
nt_clock:
    .word 0x40094800             # mfc0 t1, Count
    lw    t2, 16(s0)
    sw    t1, 16(s0)
    subu  t2, t1, t2             # cycles since the last tick
    lw    t3, 20(s0)
    addu  t2, t2, t3
    li    t3, NMS
    divu  t2, t3
    mflo  t4
    mfhi  t5
    sw    t5, 20(s0)
    lw    t6, 12(s0)
    addu  t6, t6, t4
    sw    t6, 12(s0)             # clock, ms
    lw    t7, -0x5258(gp)        # voice playing?
    bne   t7, zero, nt_play
    lw    t8, 28(s0)
    addiu t8, t8, 1
    sw    t8, 28(s0)
    slti  t9, t8, NHOLD
    bne   t9, zero, nt_cues
    nop
    jal   NHIDE                  # voice over (or skipped): line off, clip done
    nop
    b     nt_out
    sw    zero, 0(s0)
nt_play:
    sw    zero, 28(s0)
nt_cues:
    lw    t0, 24(s0)             # a line up: its end reached?
    beq   t0, zero, nt_next
    lw    t6, 12(s0)
    sltu  t1, t6, t0
    bne   t1, zero, nt_next
    nop
    jal   NHIDE
    nop
nt_next:
    lw    s1, 8(s0)              # next cue due?
    lw    t0, 0(s1)
    addiu t1, zero, -1
    beq   t0, t1, nt_out
    lw    t6, 12(s0)
    sltu  t1, t6, t0
    bne   t1, zero, nt_out
    nop
    addiu t2, s1, 20
    sw    t2, 8(s0)
    lw    t3, 4(s1)              # already over (late tick): skip it
    sltu  t1, t6, t3
    beq   t1, zero, nt_out
    nop
    jal   NSHOW
    move  a0, s1
nt_out:
    lq    ra, 0(sp)
    lq    s0, 0x10(sp)
    lq    s1, 0x20(sp)
    jr    ra
    addiu sp, sp, 0x30

NSHOW:                           # a0 = cue (start, end, x, y, message offset)
    addiu sp, sp, -0x30
    sq    ra, 0(sp)
    sq    s0, 0x10(sp)
    sq    s1, 0x20(sp)
    move  s1, a0
    jal   NHIDE
    nop
    jal   0x14c7d0               # a free object of the pool
    nop
    beq   v0, zero, ns_out
    move  s0, v0
    la    t0, NTEMPLATE          # fill it from the template
    move  t1, s0
    addiu t2, zero, 0x14
ns_copy:
    lq    t3, 0(t0)
    sq    t3, 0(t1)
    addiu t0, t0, 16
    addiu t2, t2, -1
    bne   t2, zero, ns_copy
    addiu t1, t1, 16
    lw    t0, 8(s1)
    sw    t0, 0x20(s0)
    lw    t0, 12(s1)
    sw    t0, 0x24(s0)
    lw    a0, 16(s1)
    la    t0, NMSG
    addu  a0, a0, t0
    la    a1, NBUF
    jal   EXPAND
    nop
    sw    v0, 8(s0)
    la    a0, NBUF
    sw    a0, 0x134(s0)
    jal   ACQUIRE
    nop
    la    t0, NSTATE
    sw    s0, 4(t0)
    lw    t1, 4(s1)
    sw    t1, 24(t0)
ns_out:
    lq    ra, 0(sp)
    lq    s0, 0x10(sp)
    lq    s1, 0x20(sp)
    jr    ra
    addiu sp, sp, 0x30

NHIDE:                           # our line off (if up and still ours): letters released, object freed
    addiu sp, sp, -0x20
    sq    ra, 0(sp)
    sq    s0, 0x10(sp)
    la    t0, NSTATE
    lw    s0, 4(t0)
    sw    zero, 4(t0)
    beq   s0, zero, nh_out
    sw    zero, 24(t0)
    lw    t1, 0x134(s0)
    la    t2, NBUF
    bne   t1, t2, nh_out         # not ours any more: leave it alone
    nop
    jal   RELEASE
    move  a0, t2
    move  a0, s0                 # free: zeroed, as script command 0x22 sub 1
    move  a1, zero
    jal   0x19d954
    addiu a2, zero, 0x140
nh_out:
    lq    ra, 0(sp)
    lq    s0, 0x10(sp)
    jr    ra
    addiu sp, sp, 0x20
"""
