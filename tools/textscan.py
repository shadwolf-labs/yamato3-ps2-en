#!/usr/bin/env python3
"""
Find every message in the DATA archives and decode it.

A message is a list of 80-byte character records (little-endian 32-bit words) ended by a word
0xFFFFFFFF (found 2026-12-03 from the text routine at $148580 and the glyph cache at $148250):
  w0  flags        0 = character; 0x10 / 0x20 seen (meaning to confirm: line / page marks?)
  w1  glyph        byte offset of the glyph in vrm/fonto00.fnt = glyph number x 180
  w2,w3            0
  w4,w5            0x120, 0x120 (18.0 in 1/16 pixel units: glyph cell)
  w6,w7            u, v of the glyph in the 144-cell cache: filled in at run time (0 on disc)
  w8..w11          GS packet words (0x21411A40, 0x20070806, 6, 0): sprite drawing setup
  w12,w13 x0,y0    top-left on screen, 1/16 pixel
  w14,w15          0, 1
  w16,w17 x1,y1    bottom-right on screen, 1/16 pixel
  w18,w19          0, 1
Writes work/messages.tsv: file, offset, records, flags seen, lines (" / " between lines), text.

  python -X utf8 -I tools/textscan.py
"""
import collections
import os
import struct
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import glyphmap  # noqa: E402

ROOT = os.path.dirname(HERE)
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import game  # noqa: E402
from game import ARCH  # noqa: E402
FILES = list(ARCH.values())
MAGIC = struct.pack("<I", 0x21411A40)
REC = 80


def is_record(d, p):
    if p < 0 or p + REC > len(d):
        return False
    w = struct.unpack_from("<20I", d, p)
    return w[8] == 0x21411A40 and w[4] == 0x120 and w[5] == 0x120


def scan(d):
    """Yield (offset, [record words...]) for each message."""
    seen = set()
    i = d.find(MAGIC)
    while i >= 0:
        p = i - 32
        if p % 4 == 0 and p not in seen and is_record(d, p):
            start = p
            while is_record(d, start - REC):
                start -= REC
            recs = []
            q = start
            while is_record(d, q):
                seen.add(q)
                recs.append(struct.unpack_from("<20I", d, q))
                q += REC
            end_ok = q + 4 <= len(d) and struct.unpack_from("<I", d, q)[0] == 0xFFFFFFFF
            yield start, recs, end_ok
        i = d.find(MAGIC, i + 1)


def decode(recs, table):
    lines, cur, last_y = [], [], None
    for w in recs:
        g, rem = divmod(w[1], 180)
        ch = table[g] if rem == 0 and g < len(table) else "{off%x}" % w[1]
        y = w[13]
        if last_y is not None and y != last_y:
            lines.append("".join(cur))
            cur = []
        last_y = y
        cur.append(ch)
    lines.append("".join(cur))
    return lines


def main():
    table = glyphmap.load()
    out = os.path.join(ROOT, "work", "messages.tsv")
    total = collections.Counter()
    with open(out, "w", encoding="utf-8") as f:
        f.write("file\toffset\trecords\tflags\tended\ttext\n")
        for name in FILES:
            d = open(game.local_path(name, ROOT), "rb").read()
            for off, recs, ok in scan(d):
                flags = sorted({w[0] for w in recs})
                text = " / ".join(decode(recs, table))
                f.write("%s\t%x\t%d\t%s\t%d\t%s\n" % (name, off, len(recs), ",".join("%x" % x for x in flags),
                                                      ok, text))
                total[name, "msgs"] += 1
                total[name, "chars"] += len(recs)
    for name in FILES:
        print(name, total[name, "msgs"], "messages,", total[name, "chars"], "characters")
    print("->", out)


if __name__ == "__main__":
    main()
