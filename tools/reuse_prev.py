#!/usr/bin/env python3
"""
Reuse the English of games 2 and 1 for game 3 (read only: ../Game 2, ../Game 1 work/catalog.json and
script/en/*.json). Most of game 3's menus, battle files, training and reinforcement scenes are byte-identical
to game 2's, so their English is already done and checked there.

Order, for each message of this game's work/catalog.json not translated in this game's own script/en files:
  1. same sub-file name and same offset in game 2, with the same Japanese (exact position: the sub-file is
     the same or the message didn't move) -> game 2's English for that message;
  2. identical Japanese anywhere in game 2 -> game 2's English;
  3. identical Japanese anywhere in game 1 -> game 1's English.
Writes script/en/game2.json (1 and 2) and script/en/game1.json (3), keys of this game.
  python -X utf8 -I tools/reuse_prev.py
"""
import glob
import json
import os

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PREV = {n: os.path.join(os.path.dirname(ROOT), "Game %d" % n) for n in (1, 2)}
OUT = {2: "game2.json", 1: "game1.json"}


def load(pattern, skip=()):
    en = {}
    for p in sorted(glob.glob(pattern)):
        if os.path.basename(p) in skip:
            continue
        for k, v in json.load(open(p, encoding="utf-8")).items():
            if not k.startswith("_") and v:
                en[k] = v
    return en


def main():
    own = load(os.path.join(ROOT, "script", "en", "*.json"), skip=set(OUT.values()))
    cat = json.load(open(os.path.join(ROOT, "work", "catalog.json"), encoding="utf-8"))["files"]
    by_pos, by_ja = {}, {1: {}, 2: {}}
    for n, d in PREV.items():
        en = load(os.path.join(d, "script", "en", "*.json"))
        for fname, f in json.load(open(os.path.join(d, "work", "catalog.json"), encoding="utf-8"))["files"].items():
            for m in f["messages"]:
                if m["key"] in en:
                    by_ja[n].setdefault(m["ja"], en[m["key"]])
                    if n == 2:
                        by_pos[fname.split("@")[0], m["off"], m["ja"]] = en[m["key"]]
    out = {n: {"_scene": "English reused from game %d where the Japanese is identical (tools/reuse_prev.py)." % n}
           for n in OUT}
    counts = {"pos": 0, "ja2": 0, "ja1": 0}
    for fname, f in cat.items():
        for m in f["messages"]:
            k = m["key"]
            if k in own or k in out[2] or k in out[1]:
                continue
            pos = by_pos.get((fname.split("@")[0], m["off"], m["ja"]))
            if pos is not None:
                out[2][k] = pos
                counts["pos"] += 1
            elif m["ja"] in by_ja[2]:
                out[2][k] = by_ja[2][m["ja"]]
                counts["ja2"] += 1
            elif m["ja"] in by_ja[1]:
                out[1][k] = by_ja[1][m["ja"]]
                counts["ja1"] += 1
    for n, name in OUT.items():
        path = os.path.join(ROOT, "script", "en", name)
        os.makedirs(os.path.dirname(path), exist_ok=True)
        json.dump(out[n], open(path, "w", encoding="utf-8"), ensure_ascii=False, indent=0)
        print(len(out[n]) - 1, "messages ->", path)
    print(counts)


if __name__ == "__main__":
    main()
