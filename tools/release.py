#!/usr/bin/env python3
"""Release: build the translated disc without test hooks, make the xdelta (VCDIFF) patch against the Redump
image, check it by applying it to the original, and write work/release/ (patch + README.txt with checksums).

  python -X utf8 tools/release.py VERSION [--no-build]      (Pillow + numpy: no -I)
      builds test_j.iso (the reusable test disc file) as the release disc unless --no-build

Adapted from the PS1 project's tools/release.py (Yamato PSX Game 2) for a PS2 DVD image: plain 2048-byte
sectors, 4.7 GB. The patch is made with tools/vcdiff.py windows (xdelta3-compatible, Adler-32 of each window so a
wrong source file is refused). Archives that the build moved sit elsewhere on the patched disc, so each window of
WSEC sectors takes its source from wherever the same data was on the original (found by the MD5 of each
sector); unchanged windows are a single COPY. Changed windows are encoded with numpy run finding.
"""
import hashlib
import os
import subprocess
import sys
import zlib

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, HERE)
import game  # noqa: E402
import vcdiff  # noqa: E402

SECTOR = 2048
WSEC = 16
TITLE = "Uchuu Senkan Yamato - Nijuu Ginga no Houkai (Japan)"
SRC_MD5 = "3d78f403bdaaea0fc16fbcdfd5670392"           # Redump, NOTES.md
DISC = os.path.join(ROOT, "test_j.iso")


def window_np(src, tgt, s0):
    """vcdiff.window with the same output rules (COPY runs of >= 8 equal bytes, ADD the rest), using numpy."""
    n = len(tgt)
    if src[:n] == tgt:
        return vcdiff.window(src, tgt, s0)
    a = np.frombuffer(src, np.uint8)
    b = np.frombuffer(tgt, np.uint8)
    m = min(len(a), n)
    eq = np.zeros(n, bool)
    eq[:m] = a[:m] == b[:m]
    # runs of equal / different bytes
    edges = np.flatnonzero(np.diff(eq.astype(np.int8))) + 1
    starts = np.concatenate(([0], edges))
    ends = np.concatenate((edges, [n]))
    data, inst, addr = bytearray(), bytearray(), bytearray()
    add0 = None
    for s, e in zip(starts.tolist(), ends.tolist()):
        if eq[s] and (e - s >= 8 or e == n and add0 is None):
            if add0 is not None:
                inst += bytes([1]) + vcdiff.vint(s - add0); data += tgt[add0:s]; add0 = None
            inst += bytes([19]) + vcdiff.vint(e - s); addr += vcdiff.vint(s)
        elif add0 is None:
            add0 = s
    if add0 is not None:
        inst += bytes([1]) + vcdiff.vint(n - add0); data += tgt[add0:n]
    body = vcdiff.vint(n) + b'\x00' + vcdiff.vint(len(data)) + vcdiff.vint(len(inst)) + vcdiff.vint(len(addr)) + \
        zlib.adler32(tgt).to_bytes(4, 'big') + data + inst + addr
    return bytes([0x01 | 0x04]) + vcdiff.vint(len(src)) + vcdiff.vint(s0) + vcdiff.vint(len(body)) + body


def make(src, tgt, log=print):
    nsrc = len(src) // SECTOR
    index = {}
    for s in range(nsrc):
        index.setdefault(hashlib.md5(src[s * SECTOR:(s + 1) * SECTOR]).digest(), s)
    zero = bytes(SECTOR)
    z0 = None                       # first WSEC all-zero sectors in a row on the original (for blanked areas)
    run = 0
    for s in range(nsrc):
        run = run + 1 if src[s * SECTOR:(s + 1) * SECTOR] == zero else 0
        if run == WSEC:
            z0 = s - WSEC + 1
            break
    out = bytearray(b"\xd6\xc3\xc4\x00\x00")
    nsec = len(tgt) // SECTOR
    moved = changed = 0
    for t0 in range(0, nsec, WSEC):
        n = min(WSEC, nsec - t0)
        tw = tgt[t0 * SECTOR:(t0 + n) * SECTOR]
        s0 = t0 if t0 + n <= nsrc else max(0, nsrc - n)
        if src[s0 * SECTOR:(s0 + n) * SECTOR] != tw:
            changed += 1
            same = sum(src[(t0 + k) * SECTOR:(t0 + k + 1) * SECTOR] == tgt[(t0 + k) * SECTOR:(t0 + k + 1) * SECTOR]
                       for k in range(0, n) if t0 + k < nsrc)
            if same < n:
                votes = {}
                for k in range(n):
                    sec = tgt[(t0 + k) * SECTOR:(t0 + k + 1) * SECTOR]
                    s = index.get(hashlib.md5(sec).digest())
                    if s is not None and sec != zero:
                        votes[s - k] = votes.get(s - k, 0) + 1
                if not votes and z0 is not None and tw == zero * n:
                    s0 = z0
                    moved += 1
                elif votes:
                    best = max(votes, key=votes.get)
                    if votes[best] > same and 0 <= best and best + n <= nsrc:
                        s0 = best
                        moved += 1
        out += window_np(src[s0 * SECTOR:(s0 + n) * SECTOR], tw, s0 * SECTOR)
    log("%d windows, %d changed, %d taken from another place on the original" % ((nsec + WSEC - 1) // WSEC,
                                                                                   changed, moved))
    return bytes(out)


def sums(b):
    return "%d bytes, CRC32 %08X, MD5 %s, SHA-1 %s" % (len(b), zlib.crc32(b), hashlib.md5(b).hexdigest(),
                                                        hashlib.sha1(b).hexdigest())


def main(argv):
    version = argv[0]
    out = os.path.join(ROOT, "work", "release")
    os.makedirs(out, exist_ok=True)
    if "--no-build" not in argv:
        env = {k: v for k, v in os.environ.items() if not k.startswith("YM_")}   # no test switches
        r = subprocess.run([sys.executable, "-X", "utf8", os.path.join(HERE, "build.py"), DISC], env=env,
                           capture_output=True, text=True, errors="replace")
        if r.returncode:
            raise SystemExit(r.stdout[-3000:] + r.stderr[-3000:])
        print("release disc built:", DISC, flush=True)
    src = open(game.ORIGINAL, "rb").read()
    assert hashlib.md5(src).hexdigest() == SRC_MD5, "not the Redump image: " + game.ORIGINAL
    tgt = open(DISC, "rb").read()
    print("translated disc:", sums(tgt), flush=True)
    patch = make(src, tgt)
    del src
    src = open(game.ORIGINAL, "rb").read()
    assert vcdiff.apply(src, patch) == tgt, "patch does not reproduce the disc"
    pname = "%s [English %s].xdelta" % (TITLE, version)
    open(os.path.join(out, pname), "wb").write(patch)
    print("patch %s: %.1f MB; applied to the Redump image it gives the translated disc" % (pname, len(patch) / 1e6))
    open(os.path.join(out, "README.txt"), "w", encoding="utf-8", newline="\r\n").write(
        "Space Battleship Yamato: Collapse of the Double Galaxies (PS2) - English translation %s by shadwolf-labs\n"
        "\n"
        "Apply \"%s\" with Delta Patcher or another xdelta patcher to the Redump image:\n"
        "  %s.iso\n  %s\n\n"
        "Patched image:\n  %s\n" % (version, pname, TITLE, sums(src), sums(tgt)))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
