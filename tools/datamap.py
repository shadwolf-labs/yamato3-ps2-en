#!/usr/bin/env python3
"""
Map the sub-files of the DATA archives from the references the game itself uses:
    u32 (archive << 24) | sector count,  u32 start sector,  name\\0
(found inside scripts and tables in all archives and in the program). Writes work/datamap.tsv:
archive, start sector, sector count, name, number of references, where referenced (first 5).
Also prints how much of each archive is covered.
  python -X utf8 -I tools/datamap.py
"""
import collections
import os
import sys
import re
import struct

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from game import ARCH, local_path  # noqa: E402
NAME = re.compile(rb"[a-z0-9_]+(?:/[a-zA-Z0-9_]+)+\.[a-z0-9]{2,4}\x00")


def sizes():
    return {a: os.path.getsize(local_path(n, ROOT)) // 2048
            for a, n in ARCH.items()}


def refs():
    """Yield (archive, sector, count, name, where)."""
    srcs = [(n, local_path(n, ROOT)) for n in ARCH.values()]
    srcs.append(("ELF", local_path("ELF", ROOT)))
    sz = sizes()
    for tag, path in srcs:
        d = open(path, "rb").read()
        for m in NAME.finditer(d):
            p = m.start()
            if p < 8:
                continue
            w0, sec = struct.unpack_from("<II", d, p - 8)
            arch, cnt = w0 >> 24, w0 & 0xFFFFFF
            if arch in sz and 0 < cnt and sec + cnt <= sz[arch]:
                yield arch, sec, cnt, m.group()[:-1].decode(), "%s:%x" % (tag, p - 8)


def main():
    table = collections.defaultdict(list)
    for arch, sec, cnt, name, where in refs():
        table[arch, sec, cnt, name].append(where)
    out = os.path.join(ROOT, "work", "datamap.tsv")
    with open(out, "w", encoding="utf-8") as f:
        f.write("archive\tsector\tcount\tname\trefs\twhere\n")
        for (arch, sec, cnt, name), w in sorted(table.items()):
            f.write("%s\t%d\t%d\t%s\t%d\t%s\n" % (ARCH[arch], sec, cnt, name, len(w), " ".join(w[:5])))
    sz = sizes()
    for arch, n in ARCH.items():
        cov = bytearray(sz[arch])
        names = set()
        for (a, sec, cnt, name) in table:
            if a == arch:
                cov[sec:sec + cnt] = b"\1" * cnt
                names.add((sec, cnt))
        print("%s: %d sub-files referenced, %d of %d sectors covered (%.1f%%)" % (
            n, len(names), sum(cov), sz[arch], 100 * sum(cov) / max(1, sz[arch])))
    print("->", out)


if __name__ == "__main__":
    main()
