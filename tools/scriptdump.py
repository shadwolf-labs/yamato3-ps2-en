#!/usr/bin/env python3
"""Distinct messages from work/messages.tsv (tools/textscan.py) -> work/script_ja.tsv:
id, copies, characters, first archive:offset, all places (archive:offset ...), text (" / " = new line).
Not in git (holds the game's Japanese).  python -X utf8 -I tools/scriptdump.py"""
import os

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
rows = [l.rstrip("\n").split("\t") for l in open(os.path.join(ROOT, "work", "messages.tsv"), encoding="utf-8")][1:]
seen = {}
for f, off, n, flags, ok, text in rows:
    seen.setdefault(text, []).append("%s:%s" % (f, off))
with open(os.path.join(ROOT, "work", "script_ja.tsv"), "w", encoding="utf-8") as out:
    out.write("id\tcopies\tchars\tfirst\tplaces\ttext\n")
    for i, (text, places) in enumerate(seen.items()):
        out.write("%d\t%d\t%d\t%s\t%s\t%s\n" % (i, len(places), len(text.replace(" / ", "")), places[0],
                                              " ".join(places), text))
other = [t for t in seen if "{off" in t]
print(len(seen), "distinct messages,", len(other), "use another texture;",
      sum(len(t.replace(" / ", "")) for t in seen if t not in other), "characters,",
      sum(t.count(" / ") + 1 for t in seen if t not in other), "lines")
