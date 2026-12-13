#!/usr/bin/env python3
"""
Dialogue log ("全セリフを読む", read all lines) of each chapter file aNN_m / dNN_m: every scene line again, cut
into one-row pieces, with speaker names (no colon) in front. This links the pieces back to the scene lines so
the build can pour the English of a scene line into its rows (no second translation).

Pieces are matched in order against the chapter's scene lines (scene files aNN_NN_x in name order): the
pieces after a name are joined until they cover a scene line's text (fuzzy: the log sometimes uses another
kanji). Writes work/logmap.json: {file: {"rows": [[piece off, ...], scene key], ...],
                                        "names": {piece off: name key}}}
and prints how many pieces were matched.

  python -X utf8 -I tools/logmap.py
"""
import difflib
import json
import os
import re

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
CAT = os.path.join(ROOT, "work", "catalog.json")


def flat(t):
    return t.replace(" / ", "")


def far_match(pieces, i, lines, used, names, done):
    """-> (last piece, line index) of the best match >= 0.85 for unmatched pieces from i among the unused
    lines, or None (ported from game 1, 2026-12-13)"""
    if len(pieces[i]["ja"]) < 4:
        return None
    best = None
    for jj, line in enumerate(lines):
        if jj in used:
            continue
        target = flat(line["ja"])
        if difflib.SequenceMatcher(None, pieces[i]["ja"], target[:len(pieces[i]["ja"])]).ratio() < 0.7:
            continue
        acc = ""
        for k in range(i, min(i + 8, len(pieces))):
            if pieces[k]["ja"] in names or pieces[k]["off"] in done:
                break
            acc += pieces[k]["ja"]
            r = difflib.SequenceMatcher(None, acc, target).ratio()
            if r >= 0.85 and (best is None or r > best[0]):
                best = (r, k, jj)
            if len(acc) >= len(target) + 2:
                break
    return best and (best[1], best[2])


def main():
    cat = json.load(open(CAT, encoding="utf-8"))["files"]
    out = {}
    total = matched = 0
    for logf in sorted(n for n in cat if re.match(r"dat/[abcd]\d\d_m\.dat$", n)):
        ch = logf[4:7]
        scene_files = sorted(n for n in cat if re.match(r"dat/%s_\d\d_[hfsb]\.dat$" % ch, n))
        lines, names = [], {}
        for sf in scene_files:
            for m in cat[sf]["messages"]:
                if m["ja"].endswith("："):
                    names[m["ja"][:-1]] = m["key"]
                elif m["lines"][0][0] > 0 and m.get("speaker"):
                    lines.append(m)
        pieces = cat[logf]["messages"]
        rows, pnames = [], {}
        used = set()
        i, j = 0, 0
        while i < len(pieces) and j < len(lines):
            p = pieces[i]
            if p["ja"] in names:
                pnames[p["off"]] = names[p["ja"]]
                i += 1
                continue
            target = flat(lines[j]["ja"])
            best = None
            acc = ""
            for k in range(i, min(i + 8, len(pieces))):
                if pieces[k]["ja"] in names:
                    break
                acc += pieces[k]["ja"]
                r = difflib.SequenceMatcher(None, acc, target).ratio()
                if best is None or r > best[0]:
                    best = (r, k)
                if len(acc) >= len(target) + 2:
                    break
            if best and best[0] >= 0.8:
                rows.append([[q["off"] for q in pieces[i:best[1] + 1]], lines[j]["key"]])
                used.add(j)
                i, j = best[1] + 1, j + 1
                continue
            # no match here: is the piece a later line (scene line not in the log), or a stray piece?
            ahead = next((jj for jj in range(j + 1, min(j + 4, len(lines)))
                          if flat(lines[jj]["ja"]).startswith(p["ja"][:6])), None)
            if ahead is not None:
                j = ahead
            else:
                i += 1
        # second pass (game 1, 2026-12-13): pieces still unmatched (where the log's order leaves the scene
        # files' order the walk above loses its place): each run of them is matched against all of the
        # chapter's lines not used yet. Only adds rows.
        done = {o for r in rows for o in r[0]} | set(pnames)
        i = 0
        while i < len(pieces):
            if pieces[i]["off"] in done or pieces[i]["ja"] in names:
                i += 1
                continue
            found = far_match(pieces, i, lines, used, names, done)
            if found:
                k, jj = found
                rows.append([[q["off"] for q in pieces[i:k + 1]], lines[jj]["key"]])
                used.add(jj)
                i = k + 1
            else:
                i += 1
        n = sum(len(r[0]) for r in rows)
        cand = sum(1 for p in pieces if p["ja"] not in names and p["lines"][0][0] >= 0)
        total += cand
        matched += n
        out[logf] = {"rows": rows, "names": pnames}
        print("%s: %d scene lines, %d log pieces, %d matched to %d lines" % (logf[4:-4], len(lines), cand, n, len(rows)))
    json.dump(out, open(os.path.join(ROOT, "work", "logmap.json"), "w", encoding="utf-8"), ensure_ascii=False)
    print("total: %d of %d pieces matched" % (matched, total))


if __name__ == "__main__":
    main()
