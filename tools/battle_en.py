#!/usr/bin/env python3
"""
Battle text (dat/spa01.dat, copied into every spaNN/spdNN battle file) -> script/en/battle.json.

The ~1,000 battle messages reduce to ~630 patterns once unit/ship numbers are replaced by # (第#部隊#番艦...).
  python -X utf8 -I tools/battle_en.py list        -> work/battle_templates.txt: number, key, copies,
                                                      width, lines, x, pattern (the translator's sheet)
  python -X utf8 -I tools/battle_en.py             -> script/en/battle.json from script/battle_src/*.tsv
                                                      ("number<TAB>English"; {1} {2} = the numbers)
The build fills every numbered copy from the pattern (build.expand_patterns).
"""
import collections
import glob
import json
import os
import re
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
NUM = re.compile("[０-９]+")


def patterns():
    cat = json.load(open(os.path.join(ROOT, "work", "catalog.json"), encoding="utf-8"))
    seen = collections.OrderedDict()
    for m in cat["files"]["dat/spa01.dat"]["messages"]:
        if not m["key"].startswith("spa01:"):
            continue
        t = NUM.sub("#", m["ja"])
        if t not in seen:
            w = max((l[1] - l[0]) // 16 for l in m["lines"])
            seen[t] = [0, m["key"], w, len(m["lines"]), m["lines"][0][0] // 16]
        seen[t][0] += 1
    return seen


def main(argv):
    pats = list(patterns().items())
    if argv[:1] == ["list"]:
        with open(os.path.join(ROOT, "work", "battle_templates.txt"), "w", encoding="utf-8") as o:
            for i, (t, (n, k, w, nl, x)) in enumerate(pats):
                o.write("%d\t%s\t%d\t%dpx\t%dL\tx%d\t%s\n" % (i, k, n, w, nl, x, t))
        print(len(pats), "patterns")
        return 0
    out = collections.OrderedDict()
    out["_scene"] = ("Space battle text (dat/spa01.dat, the same in every battle file): enemy names, items, "
                     "radio reports. Made by tools/battle_en.py from script/battle_src/*.tsv; {1} {2} = the "
                     "numbers in the Japanese (unit, ship). Katakana robot voices in capitals.")
    for path in sorted(glob.glob(os.path.join(ROOT, "script", "battle_src", "*.tsv"))):
        for line in open(path, encoding="utf-8"):
            if not line.strip() or line.startswith("#"):
                continue
            i, en = line.rstrip("\n").split("\t", 1)
            en = en.replace("\\n", "\n")        # a written \n = line break
            t, (n, k, w, nl, x) = pats[int(i)]
            if "#" in t and "{1}" not in en and "#" not in en:
                print("warning: %s has numbers but no {1}: %s" % (i, en))
            out[k] = en
    json.dump(out, open(os.path.join(ROOT, "script", "en", "battle.json"), "w", encoding="utf-8"),
              ensure_ascii=False, indent=0)
    print(len(out) - 1, "battle patterns translated of", len(pats))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
