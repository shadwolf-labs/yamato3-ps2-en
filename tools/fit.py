#!/usr/bin/env python3
"""
Check that English fits where the game shows it, with the build's own layout rules (tools/build.py):
  - story scenes: at most 5 lines in the dialogue box (after the English speaker name);
  - menus and other screens: no more lines than the Japanese and no line wider than the widest Japanese line
    (a "\\n" in the English forces a line break; menus may then be narrowed a little by the build);
  - only letters the English font has (ASCII ! to ~, space, and the game's own glyphs such as {Circle}).
  python -X utf8 -I tools/fit.py script/en/b02.json [more.json ...]     -> problems, one per line
No disc is built; safe to run while other work goes on.
"""
import json
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import build  # noqa: E402
import entext  # noqa: E402


def main(argv):
    cat = json.load(open(build.CAT, encoding="utf-8"))
    en = {}
    for p in sorted(build.glob.glob(os.path.join(build.EN, "*.json"))):
        try:        # another translator may be writing a file right now: skip it rather than fail
            en.update({k: v for k, v in json.load(open(p, encoding="utf-8")).items() if not k.startswith("_") and v})
        except ValueError:
            pass
    build.expand_patterns(cat, en)
    where = {}
    for name, f in cat["files"].items():
        for m in f["messages"]:
            where.setdefault(m["key"], (name, f, m))
    problems = 0
    for path in argv:
        own = {k: v for k, v in json.load(open(path, encoding="utf-8")).items() if not k.startswith("_") and v}
        for k, text in own.items():
            if k not in where:
                print("%s: not a message key" % k)
                problems += 1
                continue
            bad = sorted({c for c in re.sub(r"\{[A-Za-z0-9]+\}", "", text) if c not in "\n\t" and c not in entext.FONT and c not in entext.GAME})
            if bad:
                print("%s: letters the font lacks: %s" % (k, " ".join(bad)))
                problems += 1
            name, f, m = where[k]
            scene = re.match(r"dat/(a01_|b\d\d_|c\d\d_|d0\d_|r00_)", name) is not None
            if build.is_name(m):
                continue
            name_x = {}
            for mm in f["messages"]:
                if build.is_name(mm) and mm["key"] in en:
                    jw = mm["lines"][0][1]
                    name_x[jw] = max(name_x.get(jw, 0), entext.width(en[mm["key"]]) * entext.UNIT + build.NAME_GAP)
            first, indent, max_x, y0, step = build.plan(m, name_x, en, scene)
            if not scene:
                c = build.centred(m["lines"])
                if c:
                    first, indent, max_x = c[0], c[0], c[1]
                parts = text.split("\n")
                if len(parts) == len(m["lines"]) and not c:
                    for t, l in zip(parts, m["lines"]):
                        w = max(entext.width(p) for p in t.split("\t")) * entext.UNIT
                        if l[0] + w * 0.85 > max_x + 1:
                            print("%s: line too wide for the screen (%d px over): %s"
                                  % (k, (l[0] + w * 0.85 - max_x) // 16, t))
                            problems += 1
                    continue
            wrapped = entext.wrap(text, first, indent, max_x)
            limit = max(5, len(m["lines"])) if scene else len(m["lines"])
            if len(wrapped) > limit:
                print("%s: %d lines (at most %d): %s" % (k, len(wrapped), limit, text))
                problems += 1
            elif not scene and max(x + entext.width(t) * entext.UNIT for x, t in wrapped) > max_x:
                print("%s: wider than the Japanese: %s" % (k, text))
                problems += 1
    print("%d problem(s)" % problems)
    return 1 if problems else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
