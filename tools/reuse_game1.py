#!/usr/bin/env python3
"""
Reuse game 1's English for game 2 messages whose Japanese is identical (menus, battle messages, training,
fleet screen). Reads ../Game 1/work/catalog.json + ../Game 1/script/en/*.json (read only) and this game's
work/catalog.json; writes script/en/game1.json (keys of this game). A key already translated in another
script/en file is left to that file.
  python -X utf8 -I tools/reuse_game1.py
"""
import glob
import json
import os

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
G1 = os.path.join(os.path.dirname(ROOT), "Game 1")


def load(pattern, skip=None):
    en = {}
    for p in sorted(glob.glob(pattern)):
        if skip and os.path.basename(p) == skip:
            continue
        for k, v in json.load(open(p, encoding="utf-8")).items():
            if not k.startswith("_") and v:
                en[k] = v
    return en


def main():
    en1 = load(os.path.join(G1, "script", "en", "*.json"))
    cat1 = json.load(open(os.path.join(G1, "work", "catalog.json"), encoding="utf-8"))["files"]
    ja2en = {}
    for f in cat1.values():
        for m in f["messages"]:
            if m["key"] in en1:
                ja2en.setdefault(m["ja"], en1[m["key"]])
    own = load(os.path.join(ROOT, "script", "en", "*.json"), skip="game1.json")
    cat2 = json.load(open(os.path.join(ROOT, "work", "catalog.json"), encoding="utf-8"))["files"]
    out = {"_scene": "English reused from game 1 where the Japanese is identical (tools/reuse_game1.py)."}
    for f in cat2.values():
        for m in f["messages"]:
            k = m["key"]
            if k not in own and m["ja"] in ja2en and k not in out:
                out[k] = ja2en[m["ja"]]
    path = os.path.join(ROOT, "script", "en", "game1.json")
    json.dump(out, open(path, "w", encoding="utf-8"), ensure_ascii=False, indent=0)
    print(len(out) - 1, "messages ->", path)


if __name__ == "__main__":
    main()
