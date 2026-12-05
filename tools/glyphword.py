#!/usr/bin/env python3
"""Which glyph number a character of a word really is (the font has look-alike duplicates):
  python -X utf8 -I tools/glyphword.py WORD:INDEX [WORD:INDEX ...]   e.g. 幸遭:1 -> glyph(s) of 遭 in 幸遭"""
import collections
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import glyphmap  # noqa: E402
import textscan  # noqa: E402
from game import ARCH, local_path  # noqa: E402

table = glyphmap.load()
want = [(w, int(i)) for w, _, i in (a.rpartition(":") for a in sys.argv[1:])]
hits = collections.defaultdict(collections.Counter)
for n in ARCH.values():
    d = open(local_path(n), "rb").read()
    for off, recs, ok in textscan.scan(d):
        gs = [w[1] // 180 for w in recs]
        s = "".join(table[g] if g < len(table) else "?" for g in gs)
        for w, i in want:
            p = s.find(w)
            while p >= 0:
                hits[w, i][gs[p + i]] += 1
                p = s.find(w, p + 1)
for (w, i), c in hits.items():
    print(w, i, dict(c))
