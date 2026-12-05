#!/usr/bin/env python3
"""
Change sub-files of the DATA archives and keep every reference to them right.

Sub-files are referenced as  u32 (archive << 24 | sector count), u32 start sector, name  (tools/datamap.py)
from tables and scripts in all archives and the program. A changed sub-file that still fits in its sectors
is written in place (count unchanged); a bigger one is appended at the end of its archive and every reference
to it (same archive, sector, count and name) is rewritten; its old sectors are zero-filled so nothing can
read the stale copy. Changed archives (and the program, if it held a reference) are written to OUTDIR and
can then go on a disc with tools/ps2/isopatch.py.

  from archive import Archives
  a = Archives(); a.replace("dat/a00_02_h.dat", data); a.save(OUTDIR)  -> {disc path: local file}
"""
import os
import struct
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import datamap
from game import STALE, local_path, disc_path, BOOT  # noqa: E402

ROOT = os.path.dirname(HERE)
SECTOR = 2048
NUM = {v: k for k, v in datamap.ARCH.items()}


class Archives:
    def __init__(self, root=ROOT):
        self.root = root
        self.data = {}
        self.dirty = set()
        self.refs = {}   # (arch, sector, count, name) -> [(holder tag, offset of the 8-byte entry)]
        for arch, sec, cnt, name, where in datamap.refs():
            tag, off = where.split(":")
            self.refs.setdefault((arch, sec, cnt, name), []).append((tag, int(off, 16)))
        self.moved = {}  # (name, original sector) -> new sector
        self.by_name = {}
        for key in self.refs:
            self.by_name.setdefault(key[3], set()).add(key[:3])

    def blob(self, tag):
        if tag not in self.data:
            path = local_path(tag, self.root)
            self.data[tag] = bytearray(open(path, "rb").read())
        return self.data[tag]

    def locate(self, name):
        """Name, or "name@sector" (or "name@archive:sector", game 2: the same sector in two archives) for names
        used by several sub-files (e.g. dat/dummy.dat)."""
        if "@" in name:
            name, sec = name.split("@")
            arch = None
            if ":" in sec:
                arch, sec = sec.split(":")
                arch = int(arch)
            spans = {s for s in self.by_name.get(name, ()) if s[1] == int(sec) and arch in (None, s[0])}
            if not spans:   # the sub-file moved in this build: follow it
                spans = {s for s in self.by_name.get(name, ()) if self.moved.get((name, int(sec))) == s[1]}
        else:
            spans = self.by_name.get(name)
        if not spans:
            raise KeyError(name)
        if len(spans) > 1:
            raise ValueError("%s has several places: %s" % (name, sorted(spans)))
        return next(iter(spans))

    def read(self, name):
        arch, sec, cnt = self.locate(name)
        return bytes(self.blob(datamap.ARCH[arch])[sec * SECTOR:(sec + cnt) * SECTOR])

    def replace(self, name, new):
        arch, sec, cnt = self.locate(name)
        name = name.split("@")[0]
        tag = datamap.ARCH[arch]
        buf = self.blob(tag)
        need = (len(new) + SECTOR - 1) // SECTOR
        padded = new + bytes(need * SECTOR - len(new))
        if need <= cnt:
            buf[sec * SECTOR:sec * SECTOR + len(padded)] = padded
            buf[sec * SECTOR + len(padded):(sec + cnt) * SECTOR] = bytes((cnt - need) * SECTOR)
            self.dirty.add(tag)
            return sec, cnt
        overlap = [k for k in self.refs if k[0] == arch and k[1] < sec + cnt and sec < k[1] + k[2]
                   and k[1:3] != (sec, cnt) and k[:4] not in STALE]
        if overlap:  # another name covers part of these sectors: moving would break it
            raise ValueError("%s overlaps %s" % (name, overlap[:5]))
        new_sec = len(buf) // SECTOR
        buf += padded
        buf[sec * SECTOR:(sec + cnt) * SECTOR] = bytes(cnt * SECTOR)
        self.dirty.add(tag)
        # references to other files held inside this one moved with it
        lo, hi, shift = sec * SECTOR, (sec + cnt) * SECTOR, (new_sec - sec) * SECTOR
        for k, holders in self.refs.items():
            for i, (holder, off) in enumerate(holders):
                if holder == tag and lo <= off < hi:
                    holders[i] = (holder, off + shift)
        for key in [k for k in self.refs if k[:3] == (arch, sec, cnt)]:   # every name for this span
            holders = self.refs.pop(key)
            for holder, off in holders:
                hb = self.blob(holder)
                w0, s0 = struct.unpack_from("<II", hb, off)
                assert (w0, s0) == ((arch << 24) | cnt, sec), (holder, hex(off))
                struct.pack_into("<II", hb, off, (arch << 24) | need, new_sec)
                self.dirty.add(holder)
            self.refs[(arch, new_sec, need, key[3])] = holders    # kept: the file may move again
            spans = self.by_name[key[3]]
            spans.discard((arch, sec, cnt))
            spans.add((arch, new_sec, need))
            first = next((o for (n, o), v in self.moved.items() if n == key[3] and v == sec), sec)
            self.moved[(key[3], first)] = new_sec
        return new_sec, need

    def save(self, outdir):
        os.makedirs(outdir, exist_ok=True)
        files = {}
        for tag in sorted(self.dirty):
            local = os.path.join(outdir, BOOT if tag == "ELF" else tag + ".DAT")
            disc = disc_path(tag)
            with open(local, "wb") as f:
                f.write(self.data[tag])
            files[disc] = local
        return files
