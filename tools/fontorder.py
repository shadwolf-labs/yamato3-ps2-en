#!/usr/bin/env python3
"""
Second pass of the glyph identification (after tools/fontmatch.py): the font's kanji are stored in
runs sorted by Shift-JIS code, so from glyph FIRST on we pick, among each glyph's top candidates,
the sequence with the best total score whose codes increase (a new run may start anywhere at a cost).
Writes work/glyphs_ordered.tsv: index, character, score, how it was chosen.

  python -X utf8 -I tools/fontorder.py work/glyphs.tsv.top work/glyphs_ordered.tsv [FIRST]
"""
import sys

BREAK = 0.35   # cost of starting a new sorted run


def sj(c):
    try:
        b = c.encode("shift_jis")
    except UnicodeEncodeError:
        return None
    return b[0] << 8 | b[1] if len(b) == 2 else None


def main(top_path, out, first=296):
    tops = []
    for line in open(top_path, encoding="utf-8"):
        k, _, rest = line.rstrip("\n").partition("\t")
        opts = []
        for item in rest.split(" "):
            c, _, s = item.rpartition(":")
            if c:
                opts.append((c, float(s)))
        tops.append(opts)
    res = [(t[0][0] if t else "?", t[0][1] if t else 0, "best") for t in tops]
    idx = list(range(first, len(tops)))
    # options: kanji (Shift-JIS >= 0x889F) and 々 ヶ 〇
    opts = []
    for i in idx:
        o = [(c, s, sj(c)) for c, s in tops[i] if sj(c) and (sj(c) >= 0x889F or c in "々ヶ〇")]
        blank = tops[i] and tops[i][0][0] == " "
        opts.append([(" ", 0.0, None)] if blank or not o else o)
    V = [[0.0] * len(o) for o in opts]
    P = [[None] * len(o) for o in opts]
    last_code = [[None] * len(o) for o in opts]
    for n, o in enumerate(opts):
        for a, (c, s, code) in enumerate(o):
            if n == 0:
                V[n][a] = s
                last_code[n][a] = code
                continue
            best, arg, lc = -1e9, None, None
            for b, _ in enumerate(opts[n - 1]):
                pc = last_code[n - 1][b]
                if code is None:      # blank glyph: carries the previous code on
                    v, ncode = V[n - 1][b], pc
                elif pc is None or code > pc:
                    v, ncode = V[n - 1][b] + s, code
                else:
                    v, ncode = V[n - 1][b] + s - BREAK, code
                if v > best:
                    best, arg, lc = v, b, ncode
            V[n][a], P[n][a], last_code[n][a] = best, arg, lc
    a = max(range(len(V[-1])), key=lambda x: V[-1][x])
    choice = [None] * len(opts)
    for n in range(len(opts) - 1, -1, -1):
        choice[n] = a
        a = P[n][a]
    for n, i in enumerate(idx):
        c, s, _ = opts[n][choice[n]]
        how = "best" if c == res[i][0] else "order"
        res[i] = (c, s, how)
    with open(out, "w", encoding="utf-8") as f:
        f.write("index\tchar\tscore\thow\n")
        for i, (c, s, how) in enumerate(res):
            f.write("%d\t%s\t%.3f\t%s\n" % (i, c, s, how))
    changed = sum(1 for c, s, h in res if h == "order")
    print(out, "changed by order:", changed)


if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2], int(sys.argv[3]) if len(sys.argv) > 3 else 296)
