#!/usr/bin/env python3
"""
Carry game 1's picture-word English (../Game 1/script/pictures/*.tsv) over to game 2: a game 1 entry is
kept for a game 2 screen when that screen's word sheet has exactly the same Japanese pixels in the entry's
rectangle(s). Reads both discs' extracted archives (game 1's folder is only read).
  python -X utf8 tools/pic_from_game1.py      -> script/pictures/<screen>.tsv (game 2), and a report
(Pillow + numpy: no -I). Entries are then checked on screen; new pieces are added by hand (picwords list).
"""
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
G1 = os.path.join(os.path.dirname(ROOT), "Game 1")
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(HERE, "ps2"))
import picwords  # noqa: E402

# game 1 spec file -> game 1 .vrm it was made for; game 2 screens to try it on
FROM = {
    "organize": ("vrm/menyuu01.vrm", ["organize"]),
    "result": ("vrm/menyuu02.vrm", ["result"]),
    "factory": ("vrm/menyuu03.vrm", ["factory"]),
    "mload": ("vrm/menyuu04.vrm", ["mload"]),
    "omake": ("vrm/omake00.vrm", ["omake", "omake3"]),
    "gameover": ("vrm/gameover.vrm", ["gameover"]),
    "smap": ("vrm/chizu00.vrm", ["smap_b", "smap_c"]),
    "eboxa": ("vrm/eboxa.vrm", ["eboxa"]),
    "battle": ("vrm/menyuu00.vrm", ["battle"]),
    "shared": ("vrm/sukippu.vrm@713", ["shared"]),
    "tuzuku": ("uen/tuzuku00.vrm", ["tuzuku"]),
    "doiefe": ("uen/doiefe.vrm", ["doiefe"]),
}


def game1_archives():
    """Game 1's Archives class reading game 1's extracted disc (no files written: -B, nothing replaced)."""
    import importlib.util
    saved = {k: sys.modules.pop(k) for k in ("archive", "datamap", "game") if k in sys.modules}
    sys.path[:0] = [os.path.join(G1, "tools"), os.path.join(G1, "tools", "ps2")]
    try:
        spec = importlib.util.spec_from_file_location("archive_g1", os.path.join(G1, "tools", "archive.py"))
        mod = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(mod)
        return mod.Archives()
    finally:
        del sys.path[:2]
        for k in ("archive", "datamap", "game"):
            sys.modules.pop(k, None)
        sys.modules.update(saved)


def g1_specs(name):
    path = os.path.join(G1, "script", "pictures", name + ".tsv")
    out = []
    for line in open(path, encoding="utf-8"):
        if not line.strip() or line.startswith("#"):
            out.append((None, line.rstrip("\n")))
            continue
        f = line.rstrip("\n").split("\t")
        rects = [tuple(int(c) for c in r.split(",")) for r in f[1].split(";")]
        out.append(((int(f[0], 16), rects), line.rstrip("\n")))
    return out


def main():
    from archive import Archives
    a1 = game1_archives()
    a2 = Archives()
    report = []
    for g1name, (vr1, targets) in FROM.items():
        sh1 = picwords.sheets(a1.read(vr1 if "@" in vr1 else picwords.copies(a1, vr1)[0]))
        specs = g1_specs(g1name)
        for target in targets:
            vr2 = picwords.REF_SHARED if target == "shared" else picwords.SCREENS[target][1]
            sh2 = picwords.sheets(a2.read(picwords.copies(a2, vr2)[0] if "@" not in vr2 else vr2))
            keep, drop = [], []
            for spec, line in specs:
                if spec is None:
                    keep.append(line)
                    continue
                tbp, rects = spec
                same = tbp in sh1 and tbp in sh2 and all(
                    sh1[tbp][1].shape == sh2[tbp][1].shape and
                    (sh1[tbp][1][v0:v1, u0:u1] == sh2[tbp][1][v0:v1, u0:u1]).all() and
                    sh1[tbp][1][v0:v1, u0:u1].any() for u0, v0, u1, v1 in rects)
                (keep if same else drop).append(line)
            path = os.path.join(ROOT, "script", "pictures", target + ".tsv")
            os.makedirs(os.path.dirname(path), exist_ok=True)
            with open(path, "w", encoding="utf-8") as o:
                o.write("# from game 1's %s.tsv: entries whose Japanese pixels are identical in game 2 (%d kept, "
                        "%d dropped)\n" % (g1name, sum(1 for l in keep if not l.startswith("#") and l.strip()),
                                           len(drop)))
                o.write("\n".join(keep) + "\n")
            report.append("%-9s <- %-9s kept %3d dropped %3d" % (
                target, g1name, sum(1 for l in keep if not l.startswith("#") and l.strip()), len(drop)))
    print("\n".join(report))




def new_pieces(screens):
    """Contact sheet of the pieces of game 2 SCREENS that no spec covers and whose pixels are not the same
    as game 1's at the same place (new art: what may still need English) -> captures/m8/new_SCREEN.png."""
    from PIL import Image, ImageDraw
    from archive import Archives
    a1, a2 = game1_archives(), Archives()
    g1vrm = {t: v for v, ts in FROM.values() for t in ts}
    g1vrm.update({"msave": "vrm/menyuu04.vrm", "mceed": "vrm/menyuu04.vrm", "prevdata": "vrm/menyuu00.vrm"})
    grey = __import__("numpy").arange(16, dtype="uint8") * 17
    for screen in screens:
        sub, vr = picwords.SCREENS[screen]
        sh2 = picwords.sheets(a2.read(picwords.copies(a2, vr)[0]))
        v1 = g1vrm.get(screen)
        sh1 = picwords.sheets(a1.read(v1 if "@" in v1 else picwords.copies(a1, v1)[0])) if v1 else {}
        spec_file = next(s for s, (_, v) in picwords.SCREENS.items() if v == vr)
        covered = {(t, r) for t, rects, _, _ in picwords.load_specs(spec_file) for r in rects}
        tiles = []
        for i, (tbp, uv, ss) in enumerate(picwords.pieces(a2.read(sub), sh2)):
            u0, v0, u1, v1_ = uv
            img = sh2[tbp][1][v0:v1_, u0:u1]
            if not img.size or not img.any() or (tbp, uv) in covered:
                continue
            if tbp in sh1 and sh1[tbp][1].shape == sh2[tbp][1].shape and (sh1[tbp][1][v0:v1_, u0:u1] == img).all():
                continue
            crop = Image.fromarray(grey[img])
            tiles.append(("%x %d,%d,%d,%d" % (tbp, u0, v0, u1, v1_),
                          crop.resize((crop.width * 2, crop.height * 2), Image.NEAREST)))
        width, x, y, rowh, places = 1600, 0, 0, 0, []
        for label, im in tiles:
            w = max(im.width, 7 * len(label))
            if x + w > width:
                x, y, rowh = 0, y + rowh + 16, 0
            places.append((x, y, label, im))
            x += w + 8
            rowh = max(rowh, im.height)
        out = Image.new("RGB", (width, y + rowh + 16), (40, 40, 90))
        dr = ImageDraw.Draw(out)
        for x, y, label, im in places:
            out.paste(im.convert("RGB"), (x, y + 13))
            dr.text((x, y), label, fill=(255, 255, 0))
        path = os.path.join(ROOT, "captures", "m8", "new_%s.png" % screen)
        out.save(path)
        print(screen, len(tiles), "new pieces ->", path)


if __name__ == "__main__":
    if sys.argv[1:2] == ["new"]:
        new_pieces(sys.argv[2:])
    else:
        main()
