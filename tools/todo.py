#!/usr/bin/env python3
"""
What is still untranslated: distinct messages (catalogue keys) without English after number patterns are
expanded (as the build does), by group (chapter bNN / a01 / d0N / r00 / battle / screen file).
  python -X utf8 -I tools/todo.py [GROUP]      GROUP: list that group's untranslated keys and Japanese
Dialogue-log rows of the chapter files (bNN_m) are filled from the scenes at build time and not counted.
"""
import collections
import json
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from build import CAT, load_en, expand_patterns  # noqa: E402


ICONS = {"{L}{1}", "{R}{1}", "{1}", "▶", "－－", "－－－－－", "Ａ"}


def group(name):
    m = re.match(r"dat/([abcdr]\d\d)_", name)
    if m:
        return m.group(1)
    if name.startswith("dat/sp"):
        return "battle"
    return name[4:].split(".")[0]


def main(argv):
    cat = json.load(open(CAT, encoding="utf-8"))
    en = load_en(tolerant=True)
    expand_patterns(cat, en)
    logrows = set()
    lm = os.path.join(os.path.dirname(HERE), "work", "logmap.json")
    if os.path.exists(lm):
        for f, v in json.load(open(lm, encoding="utf-8")).items():
            for offs, key in v["rows"]:
                logrows.update("%s:%s" % (f, o) for o in offs)
            logrows.update("%s:%s" % (f, o) for o in v["names"])
    todo = collections.defaultdict(dict)
    total = collections.Counter()
    for name, f in cat["files"].items():
        g = group(name)
        for m in f["messages"]:
            if m["key"] in total:
                continue
            total[m["key"]] = 1
            if "%s:%s" % (name, m["off"]) in logrows or re.match(r"dat/[bcd]\d\d_m", name) and m["key"].startswith(name[4:9] + "_m"):
                continue
            if m["ja"] in ICONS or re.fullmatch(r"([０-９]+( / )?)+|.", m["ja"]) or m["ja"].startswith("{i258}") or m["ja"].startswith("{i266}"):
                continue        # the game's own icons, digit strings and lone glyphs: nothing to translate
            if m["key"] not in en and m["key"] not in todo[g]:
                todo[g][m["key"]] = m["ja"]
    if argv:
        for k, v in todo[argv[0]].items():
            print("%s\t%s" % (k, v))
        return
    n = sum(len(v) for v in todo.values())
    print("untranslated distinct messages: %d (characters %d)" % (n, sum(len(t.replace(" / ", "")) for v in todo.values() for t in v.values())))
    for g, v in sorted(todo.items(), key=lambda kv: -len(kv[1])):
        if v:
            print("  %-12s %4d  %6d chars" % (g, len(v), sum(len(t.replace(" / ", "")) for t in v.values())))


if __name__ == "__main__":
    main(sys.argv[1:])
