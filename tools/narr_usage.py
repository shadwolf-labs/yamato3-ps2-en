#!/usr/bin/env python3
"""
Which clips of a voice file the game can ever play (2026-12-13, ported from game 1's tool for the narration
voices: game 3's F00 = file 25 and N02 = file 94).

Voices start only through scene-script command 63 (63 00 FILE VAR | u32 clip-table offset in the same
sub-file); the program's voice start $17A300 has only the two callers of that command ($17A464/$17A54C).
The clip is a number in the command (title screens) or a variable set right before it (0B 00 VAR 00 value).
Every sub-file is scanned in every place it sits (also shared names such as dat/dummy.dat: Archives.refs,
not Archives.read); a play command whose clip is chosen at run time (the Extras' cast messages) is listed. Each
clip's table entry (start sector, sector count) = the key the subtitles use (file << 16 | sector).

  python -X utf8 -I tools/narr_usage.py [FILE ...]      (default: 25 94)
  --json       print {file: {clip: [sector, count, [scene, ...]]}} instead
"""
import json
import os
import struct
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(HERE, "ps2"))
from archive import Archives, SECTOR  # noqa: E402
import datamap  # noqa: E402
from game import STALE  # noqa: E402


def scan(files):
    """-> {file: {clip: [sector, count, set of sub-file names]}}, list of commands whose clip is not set
    right before"""
    a = Archives()
    out, loose, seen = {f: {} for f in files}, [], set()
    for arch, sec, cnt, name in sorted(a.refs):
        if (arch, sec) in seen or (arch, sec, cnt, name) in STALE:    # STALE: a leftover reference
            continue
        seen.add((arch, sec))
        d = bytes(a.blob(datamap.ARCH[arch])[sec * SECTOR:(sec + cnt) * SECTOR])
        for q in range(8, len(d) - 8, 4):
            if d[q] != 0x63 or d[q + 1] != 0 or d[q + 2] not in out:
                continue
            f, tab = d[q + 2], struct.unpack_from("<I", d, q + 4)[0]
            if tab + 8 > len(d):
                continue
            r = q - 8
            if d[q + 3] < 0x80:                     # a number, not a variable (title screens: 63 00 19 0C)
                clip = d[q + 3]
            elif d[r] == 0x0B and d[r + 1] == 0 and d[r + 2] == d[q + 3] and d[r + 3] == 0:
                clip = struct.unpack_from("<i", d, r + 4)[0]
            else:                                   # chosen at run time (the Extras' cast messages)
                loose.append("%s@%d:%x" % (name, sec, q))
                continue
            vs, vc = struct.unpack_from("<II", d, tab + 8 * clip)
            e = out[f].setdefault(clip, [vs, vc, set()])
            assert e[:2] == [vs, vc], (name, clip)
            e[2].add(name.split("/")[-1].rsplit(".", 1)[0])
    return out, loose


def main(argv):
    as_json = "--json" in argv
    files = [int(x) for x in argv if not x.startswith("-")] or [25, 94]
    out, loose = scan(files)
    if as_json:
        print(json.dumps({f: {c: [v[0], v[1], sorted(v[2])] for c, v in sorted(d.items())}
                          for f, d in out.items()}, indent=1))
        return
    print("play commands whose clip number is not set right before:", loose or "none")
    for f in files:
        print("file %d: %d clips played" % (f, len(out[f])))
        for c, (vs, vc, names) in sorted(out[f].items()):
            print("  clip %3d  sector %6d  %4d sectors  %s" % (c, vs, vc, " ".join(sorted(names))))


if __name__ == "__main__":
    main(sys.argv[1:])
