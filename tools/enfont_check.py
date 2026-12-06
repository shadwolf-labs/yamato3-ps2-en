#!/usr/bin/env python3
"""Check that no Japanese message of this disc uses a font cell taken by an English letter (tools/enfont.json).
  python -X utf8 -I tools/enfont_check.py      -> 0 uses expected"""
import collections
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import game  # noqa: E402
import textscan  # noqa: E402

en = json.load(open(os.path.join(HERE, "enfont.json"), encoding="utf-8"))
cells = {v["glyph"] for v in en.values() if v.get("glyph") is not None}
hit = collections.Counter()
for name in game.ARCH.values():
    d = open(game.local_path(name), "rb").read()
    for off, recs, ok in textscan.scan(d):
        for w in recs:
            if w[1] % 180 == 0 and w[1] // 180 in cells:
                hit[name, w[1] // 180] += 1
print(len(cells), "English cells;", sum(hit.values()), "uses by Japanese text", sorted(hit.items()))
