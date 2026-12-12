#!/usr/bin/env python3
"""
Message catalogue: every message (record list) by sub-file, with its layout, and which messages are the same.

Reads work/messages.tsv (tools/textscan.py) and work/datamap.tsv (tools/datamap.py); writes work/catalog.json:
  {"files": {sub-file name: {"arch": tag, "sector": n, "messages": [
        {"off": hex offset in the sub-file, "n": records, "ja": text, "key": id of its text,
         "lines": [[x0, x1, y0], ...], "ptr": hex offset of the table word pointing at it or null}]}},
   "keys": {id: [first place "file:off", copies]}}
A message's id ("key") is "file:offset" (file = sub-file name without dat/ and extension) of the first place its
Japanese text (with line breaks) appears, so every identical copy (e.g. the battle messages repeated in each
chapter file) shares one id and one translation.
Also checks that each message is pointed at by exactly one word of its sub-file (the offset table).

  python -X utf8 -I tools/catalog.py
"""
import bisect
import collections
import json
import os
import struct
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
GLYPH = 180
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import game  # noqa: E402


def load_spans():
    spans = collections.defaultdict(list)
    for l in open(os.path.join(ROOT, "work", "datamap.tsv"), encoding="utf-8").readlines()[1:]:
        a, s, c, n = l.split("\t")[:4]
        spans[a].append((int(s), int(c), n))
    for a in spans:
        spans[a] = sorted(set(spans[a]))
    return spans


def owner(spans, arch, sec):
    """Smallest named span holding this sector."""
    best = None
    for s, c, n in spans[arch]:
        if s > sec:
            break
        if sec < s + c and (best is None or c < best[1]):
            best = (s, c, n)
    return best


def layout(data, off):
    lines, recs = [], []
    p = off
    while struct.unpack_from("<I", data, p)[0] != 0xFFFFFFFF:
        w = struct.unpack_from("<20I", data, p)
        recs.append(w)
        if not lines or w[0] & 0x10 or w[13] != lines[-1][2]:
            lines.append([w[12], w[16], w[13]])
        else:
            lines[-1][1] = max(lines[-1][1], w[16])
        p += 80
    return lines, recs


def speakers(d, msgs):
    """Story scenes show a line by setting script variable 0x82 = text number and 0x87 = name number (-1: none)
    ("0B 00 82 00 t", then "0B 00 87 00 n" a few instructions on); numbers index a message table whose address is in the
    show-message instruction "28 02 vv 00 table". Adds "speaker": [keys of name messages] to each line found."""
    bases = set()
    for p in range(0, len(d) - 8, 4):
        if d[p] == 0x28 and d[p + 1] == 2 and d[p + 3] == 0:
            b = struct.unpack_from("<I", d, p + 4)[0]
            if b < len(d):
                bases.add(b)
    byptr = {int(m["ptr"], 16): m for m in msgs if m["ptr"]}
    for p in range(0, len(d) - 16, 4):
        if d[p:p + 4] != b"\x0b\x00\x82\x00":
            continue
        t = struct.unpack_from("<i", d, p + 4)[0]
        n = None
        for q in range(p + 8, p + 64, 8):
            if d[q:q + 4] == b"\x0b\x00\x87\x00":
                n = struct.unpack_from("<i", d, q + 4)[0]
                break
        for b in bases:
            m = byptr.get(b + 4 * t)
            if m is None:
                continue
            nm = byptr.get(b + 4 * n) if n is not None and n >= 0 else None
            sp = m.setdefault("speaker", [])
            k = nm["key"] if nm else None
            if k not in sp:
                sp.append(k)


EMPTY = {"key": None}        # stands for an empty message in table runs


def relative_tables(sub, msgs):
    """Messages whose table holds offsets from the start of a block inside the file (e.g. title.dat's
    options menu: table word + 0x1C60 = message). Found from two neighbouring table words whose difference
    equals the distance between two messages without a pointer; the best-supported bases are then tried
    on the whole file: a run of 3+ consecutive words that all land on messages is a table. Where bases
    compete for a word, the longer run wins, then the one whose messages lie nearer the table.
    Sets m["ptr"] (first table word) and m["ptrs"] = [[hex word offset, hex base], ...]."""
    missing = sorted((int(m["off"], 16), m) for m in msgs if m["ptr"] is None)
    if len(missing) < 2:
        return
    n = len(sub) // 4
    W = struct.unpack_from("<%dI" % n, sub, 0)
    diffs = collections.defaultdict(list)
    for i in range(n - 1):
        d = (W[i + 1] - W[i]) & 0xFFFFFFFF
        if 0 < d < 0x100000:
            diffs[d].append(i)
    bases = collections.Counter()
    for (o1, _), (o2, _) in zip(missing, missing[1:]):
        cand = diffs.get(o2 - o1, ())
        if len(cand) > 256:     # a spacing seen everywhere (record sizes etc.) says nothing
            continue
        for i in cand:
            base = o1 - W[i]
            if 0 < base < o1:
                bases[base] += 1
    # a real table: at least three messages agree; chance matches in big files give thousands of weak bases
    bases = [b for b, k in bases.most_common(16) if k >= 2]
    # runs may pass through messages that already have a pointer: a chance absolute match can sit in
    # the middle of a relative table (sbattle.dat: 0x9930 is both a message and a table word)
    by_off = {int(m["off"], 16): m for m in msgs}
    # a table entry may point at an empty message (only the end mark, FFFFFFFF + 12 zero bytes; the
    # catalogue doesn't list those): a run passes over it but nothing is assigned to it
    tgt = {4 * i: EMPTY for i in range(n - 3) if W[i] == 0xFFFFFFFF and not (W[i + 1] | W[i + 2] | W[i + 3])}
    tgt.update(by_off)
    # small tables the votes miss (battle files: the options menu copy, 6 words, base 0x225420): a run of
    # words ending right before the message it points at first. Such a table must lie near its messages
    local = set()
    for o, _ in missing:
        for i in range(max(0, (o - 0x200) // 4), o // 4):
            b = (o - W[i]) & 0xFFFFFFFF
            if not 0 < b < o or b in bases or b in by_off:
                continue        # a base is the start of a block, never a message (word 0 = chance)
            k = 0
            while i + k < n and (W[i + k] + b) & 0xFFFFFFFF in tgt and not (k and W[i + k] == W[i + k - 1]):
                k += 1
            if k >= 2 and 0 <= o - 4 * (i + k) <= 0x20:
                bases.append(b)
                local.add(b)
    if not bases:
        return
    try:
        import numpy as np
        Wa = np.frombuffer(sub, dtype="<u4", count=n).astype(np.int64)
        offs = np.array(sorted(tgt), dtype=np.int64)
    except ImportError:
        np = None
    best = {}       # table word index -> (run length, base, message)

    def score(run, base):
        if len({id(mm) for _, mm in run if mm is not EMPTY}) < 3:
            return
        # a real table sits beside its messages; a copy of the same layout elsewhere in the file lines up
        # as well, but points far away
        dist = sum(abs(W[j] + base - 4 * j) for j, _ in run) // len(run)
        if base in local and dist > 0x40000:
            return
        for j, mm in run:
            if mm is not EMPTY and (len(run), -dist) > best.get(j, (0, 0))[:2]:
                best[j] = (len(run), -dist, base, mm)

    for base in bases:
        # a table: a run of at least 3 consecutive words, each one (word + base) a message
        if np is not None:      # only the words that land on a message (fast)
            idx = np.nonzero(np.isin((Wa + base) & 0xFFFFFFFF, offs))[0].tolist() + [n]
        else:
            idx = range(n + 1)
        run = []
        prev = -2
        for i in idx:
            if run and i != prev + 1:       # a gap ends the run
                score(run, base)
                run = []
            prev = i
            m = tgt.get((W[i] + base) & 0xFFFFFFFF) if i < n else None
            if m is not None and not (run and W[i] == W[i - 1]):   # repeated words (colours...) aren't a table
                run.append((i, m))
                continue
            score(run, base)
            run = [(i, m)] if m is not None else []
    # evenly spaced messages also line up under a base shifted by the spacing, over a shorter run: the
    # longest run decides each word
    won = collections.Counter(v[2] for v in best.values())
    best = {j: v for j, v in best.items() if won[v[2]] >= 5}   # a base left with a few words: chance
    # a real table read one entry off gives a base a message spacing away: keep the stronger of two close
    for b1 in list(won):
        for b2 in won:
            if b1 != b2 and abs(b1 - b2) < 0x1000 and (b1 in local or b2 in local) and won[b2] > won[b1]:
                best = {j: v for j, v in best.items() if v[2] != b1}
                break
    # a single word next to an entry of a well-established table (20+ words) is an entry too (runs broken
    # by messages the catalogue splits differently: battle files' damage reports, base 0x2490D0)
    won = collections.Counter(v[2] for v in best.values())
    for base in [b for b, k in won.items() if k >= 20]:
        want = {(o - base) & 0xFFFFFFFF: mm for o, mm in missing if not mm.get("ptrs") and mm["ptr"] is None}
        sides = {jj for j, v in best.items() if v[2] == base for jj in (j - 1, j + 1)} - set(best)
        for j in sides:
            if 0 <= j < n and W[j] in want:
                best[j] = (1, 0, base, want[W[j]])
    for j in sorted(best):
        k, _, base, mm = best[j]
        if mm["ptr"] is not None and not mm.get("ptrs"):
            a = int(mm["ptr"], 16) // 4
            if a not in best and {W[a - 1], W[a + 1]} & set(by_off):
                continue        # a real absolute pointer, in a table of them: keep it
            mm["ptr"] = None    # its 'pointer' was a lone word that happened to match (or in this table)
        mm.setdefault("ptrs", []).append(["%x" % (j * 4), "%x" % base])
    for m in msgs:
        if m.get("ptrs"):
            m["ptr"] = m["ptrs"][0][0]


def lone_relative(sub, msgs):
    """Messages still without a pointer: look for one word in the file that reaches the message from a base
    this file's relative tables already use (tables of 1-6 words sit just before some battle-menu messages,
    too short for relative_tables: the formation lists at +0x3cb3e0, the unit labels 3-5 at +0x414508).
    Several hits: keep the one whose neighbour word reaches another message from the same base."""
    bases = {int(b, 16) for m in msgs for _, b in (m.get("ptrs") or [])}
    if not bases:
        return
    offs = {int(m["off"], 16) for m in msgs}
    words = collections.defaultdict(list)
    for p in range(0, len(sub) - 3, 4):
        words[struct.unpack_from("<I", sub, p)[0]].append(p)
    for m in msgs:
        if m["ptr"] is not None:
            continue
        o = int(m["off"], 16)
        hits = [(p, b) for b in bases if o > b for p in words.get(o - b, [])]
        if len(hits) > 1:
            hits = [(p, b) for p, b in hits
                    if {struct.unpack_from("<I", sub, p + d)[0] + b for d in (-4, 4) if 0 <= p + d < len(sub) - 3} & offs]
        if len(hits) == 1:
            p, b = hits[0]
            m["ptr"] = "%x" % p
            m["ptrs"] = [["%x" % p, "%x" % b]]


def main():
    spans = load_spans()
    places = collections.Counter(n for a in spans for s, c, n in set(spans[a]))
    def fname(name, s):  # noqa: E306
        return name if places[name] == 1 else "%s@%d" % (name, s)
    blobs = {}
    files = collections.OrderedDict()
    keys = collections.OrderedDict()
    by_bytes = {}
    rows = [l.rstrip("\n").split("\t") for l in open(os.path.join(ROOT, "work", "messages.tsv"), encoding="utf-8")][1:]
    for arch, offs, n, flags, ended, text in rows:
        off = int(offs, 16)
        o = owner(spans, arch, off // 2048)
        if o is None:
            continue
        s, c, name = o
        name = fname(name, s)
        if arch not in blobs:
            blobs[arch] = open(game.local_path(arch, ROOT), "rb").read()
        data = blobs[arch]
        lines, recs = layout(data, off)
        if any(w[1] % GLYPH or w[4] != 0x120 for w in recs):
            continue        # another texture (pictures, not font letters): handled separately
        rel = off - s * 2048
        f = files.setdefault(name, {"arch": arch, "sector": s, "count": c, "messages": []})
        key = by_bytes.setdefault(text, "%s:%x" % (name[4:].replace(".dat", ""), rel))
        keys.setdefault(key, [key, 0])[1] += 1
        f["messages"].append({"off": "%x" % rel, "n": len(recs), "ja": text, "key": key,
                              "lines": lines, "ptr": None})
    bad = collections.Counter()
    for name, f in files.items():
        sub = blobs[f["arch"]][f["sector"] * 2048:(f["sector"] + f["count"]) * 2048]
        words = collections.defaultdict(list)
        for p in range(0, len(sub) - 3, 4):
            words[struct.unpack_from("<I", sub, p)[0]].append(p)
        offs = {int(m["off"], 16) for m in f["messages"]}
        for m in f["messages"]:
            hits = [p for p in words.get(int(m["off"], 16), []) if p < int(m["off"], 16)]
            if len(hits) > 1:   # keep the one inside the offset table: a neighbour is another message
                hits = [p for p in hits if {struct.unpack_from("<I", sub, p + d)[0] for d in (-4, 4)} & offs]
            if len(hits) == 1:
                m["ptr"] = "%x" % hits[0]
        relative_tables(sub, f["messages"])
        lone_relative(sub, f["messages"])
        bad[name] += sum(1 for m in f["messages"] if m["ptr"] is None)
        if not bad[name]:
            del bad[name]
        speakers(sub, f["messages"])
    out = os.path.join(ROOT, "work", "catalog.json")
    json.dump({"files": files, "keys": keys}, open(out, "w", encoding="utf-8"), ensure_ascii=False)
    nmsg = sum(len(f["messages"]) for f in files.values())
    print("%d sub-files, %d messages, %d distinct; messages without a single table pointer: %d in %d files"
          % (len(files), nmsg, len(keys), sum(bad.values()), len(bad)))
    for name, k in bad.most_common(15):
        print("  ", name, k, "of", len(files[name]["messages"]))
    print("->", out)


if __name__ == "__main__":
    main()
