#!/usr/bin/env python3
"""Show a few messages that use a glyph (to settle look-alike kanji from context).
  python -X utf8 -I tools/glyphctx.py GLYPH [GLYPH ...]"""
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import glyphmap  # noqa: E402

table = glyphmap.load()
rows = [l.rstrip("\n").split("\t") for l in open(os.path.join(os.path.dirname(HERE), "work", "messages.tsv"),
                                                   encoding="utf-8").readlines()[1:]]
texts = sorted({r[5] for r in rows})
for g in map(int, sys.argv[1:]):
    ch = table[g]
    hits = [t for t in texts if ch in t][:4]
    print("%d %s:" % (g, ch), " | ".join(t.replace(" / ", "")[:40] for t in hits))
