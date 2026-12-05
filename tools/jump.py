#!/usr/bin/env python3
"""
Scene jumps for reviews (test discs only, never the release).

The game has a developers' scene player, DATA00 dat/scena.dat: it sets script variable 0x8B to 0, then loads
entry [0x8B] of its table of 735 scenes (games 2 and 3 share it: b, c, d, r scenes) (+0x60 offsets -> 28-byte entries "(11<<24|count), sector, name") and
plays it. A jump disc:
  - points the title screens' entries in the boot script (dat/system.dat +0x1C0 / +0x308) at
    scena.dat, so after the opening movie (Start skips it) the game goes straight to the scene;
  - sets scena.dat's starting value (+0x08) to the scene's number.

  python -X utf8 -I tools/jump.py list                        scene numbers and names
  python -X utf8 -I tools/jump.py OUT.iso SCENE [DISC/PATH=LOCALFILE ...]
      SCENE = number or name (a04_09_s), or screen:NAME (dat/NAME.dat as the title screen) or screen:sector:ARCH:SECTOR:COUNT, or stage:N (first battle = stage N's); extra files (e.g. from a translated build) are applied first.
  from jump import apply; apply(archives, scene)               inside a build (tools/archive.Archives)
"""
import os
import struct
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(HERE, "ps2"))
from archive import Archives, ROOT  # noqa: E402
from game import ORIGINAL, PAD  # noqa: E402

SCENA = (0, 3060, 16)        # archive, sector, count of dat/scena.dat (games 2 and 3: same file)
# dat/system.dat (same file in games 2 and 3) names both title screens: "count, sector, name" at +0x1C0
# (title2.dat, game 2's) and +0x308 (title3.dat, game 3's; game 2 shows it after clearing). Game 3 boots to
# title3.dat. A jump disc points both at the target.
TITLE_REFS = ((0x1C0, b"dat/title2.dat"), (0x308, b"dat/title3.dat"))


def point_titles(a, arch, sec, cnt):
    sysd = bytearray(a.read("dat/system.dat"))
    for ref, name in TITLE_REFS:
        assert sysd[ref + 8:ref + 8 + len(name)] == name, "system.dat layout changed"
        struct.pack_into("<II", sysd, ref, (arch << 24) | cnt, sec)
    a.replace("dat/system.dat", bytes(sysd))


def scenes(arch=None):
    a = arch or Archives()
    sc = a.read("dat/scena.dat")
    first = struct.unpack_from("<I", sc, 0x60)[0]
    out = []
    for i in range((first - 0x60) // 4):
        o = struct.unpack_from("<I", sc, 0x60 + 4 * i)[0]
        out.append(sc[o + 8:o + 28].split(b"\0")[0].decode()[4:-4])
    return out


def apply(a, scene):
    """SCENE: number, scene name, or any DATA11 sub-file name (e.g. a00_m): then table entry 0 is pointed at
    that file and played."""
    if isinstance(scene, str) and scene.startswith("stage:"):
        # test discs: the battle flow (dat/sbattle.dat) starts straight away and its first stage uses stage N's
        # mission script and map, both tables indexed by the stage. Game 2: scripts sss_bNN at +0xD1C, maps at
        # +0x1028 (0 hm0start, 1 spb02, 2 hm1start, 3 spb04 ...; game 1: +0x990 / +0xB88); slots 0 and 1 get N's
        n = int(scene[6:])
        sb = bytearray(a.read("dat/sbattle.dat"))
        for tab in (0xD1C, 0x1028):
            for slot in (0, 1):
                struct.pack_into("<I", sb, tab + 4 * slot, struct.unpack_from("<I", sb, tab + 4 * n)[0])
        a.replace("dat/sbattle.dat", bytes(sb))
        scene = "screen:sbattle"
    if isinstance(scene, str) and scene.startswith("screen:"):
        # a screen (not a scene): the boot script's title entry loads it directly, e.g. screen:gameover
        if scene[7:].startswith("sector"):   # screen:sector:ARCH:SECTOR:COUNT, an unnamed script
            arch, sec, cnt = (int(x) for x in scene[7:].split(":")[1:])     # (e.g. 0:1142:1, developers' menu)
        else:
            arch, sec, cnt = a.locate("dat/%s.dat" % scene[7:])
        point_titles(a, arch, sec, cnt)
        return -1, scene
    names = scenes(a)
    sc = bytearray(a.read("dat/scena.dat"))
    if not isinstance(scene, int) and scene not in names:
        arch, sec, cnt = a.locate("dat/%s.dat" % scene)
        o = struct.unpack_from("<I", sc, 0x60)[0]
        struct.pack_into("<II", sc, o, (arch << 24) | cnt, sec)
        a.replace("dat/scena.dat", bytes(sc))
        names[0] = scene + " (in entry 0)"
        scene = 0
    point_titles(a, *SCENA)
    sc = bytearray(a.read("dat/scena.dat"))
    idx = scene if isinstance(scene, int) else names.index(scene)
    assert sc[4:8] == bytes.fromhex("0b008b00"), "scena.dat layout changed"
    struct.pack_into("<i", sc, 8, idx)
    a.replace("dat/scena.dat", bytes(sc))
    return idx, names[idx]


def main(argv):
    if not argv:
        print(__doc__)
        return 2
    if argv[0] == "list":
        for i, n in enumerate(scenes()):
            print(i, n)
        return 0
    import isopatch
    out, scene = argv[0], argv[1]
    a = Archives()
    extra = {}
    for arg in argv[2:]:
        p, _, local = arg.partition("=")
        extra[p] = local
    for p, local in extra.items():     # a translated build's archives replace the originals
        tag = os.path.basename(p).split(".")[0]
        a.data[tag] = bytearray(open(local, "rb").read())
        a.dirty.add(tag)
    idx, name = apply(a, int(scene) if scene.isdigit() else scene)
    files = a.save(os.path.join(os.path.dirname(os.path.abspath(out)), "jump_files"))
    files.update({p: l for p, l in extra.items() if p not in files})
    reps = {p: open(l, "rb").read() for p, l in files.items()}
    isopatch.build(ORIGINAL, out, reps, pad=PAD)
    print("jump to scene %d (%s) -> %s" % (idx, name, out))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
