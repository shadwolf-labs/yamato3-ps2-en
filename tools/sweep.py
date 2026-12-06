#!/usr/bin/env python3
"""
Sweep for Japanese left in pictures: applies the build's picture steps (tools/build.py STEPS, not the
movies) to the disc archives, then draws every texture of every picture file (.vrm and .pac, VM01) on
contact sheets, after translation. Identical textures are shown once; tiny or blank ones are skipped.
Packed 4-bit sheets are shown only as their 4-bit grey reading. A label in green = file changed by us.

  python -X utf8 tools/sweep.py OUTDIR [--only-new] [GLOB ...]      (Pillow + numpy: no -I)
      --only-new: only the 32-bit entries now shown in another reading than the packed 4-bit one
      -> OUTDIR/NNN.png pages (1600 x <=1800) and OUTDIR/index.txt (page -> files)
"""
import fnmatch
import hashlib
import importlib
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(HERE, "ps2"))
import vrm  # noqa: E402
from archive import Archives  # noqa: E402
from build import STEPS  # noqa: E402

W, H = 1600, 1800


def noise(im):
    """Mean difference between side-by-side pixels (0..255): high for a wrong reading (static)."""
    import numpy as np
    a = np.asarray(im.convert("L"), np.float32)
    return float(np.abs(np.diff(a, axis=1)).mean())


def readings(d, t, pal256):
    """A 32-bit entry can hold a true 32-bit picture, a packed 4-bit one (2W x 4H) or an 8-bit one
    (2W x 2H, vrm.swz8_index): every reading, as (tag, image)."""
    from PIL import Image
    import numpy as np
    out = [("", Image.frombytes("RGBA", (t["w"], t["h"]), vrm.decode(d, t)))]
    w, h, rgba = vrm.decode_packed4(d, t, [(v * 17, v * 17, v * 17, 255) for v in range(16)])
    out.append(("4b", Image.frombytes("RGBA", (w, h), rgba)))
    raw = d[t["off"]:t["off"] + t["w"] * t["h"] * 4]
    w8, h8 = t["w"] * 2, t["h"] * 2
    src = np.frombuffer(raw, np.uint8)
    idx = np.array([[vrm.swz8_index(x, y, w8) for x in range(w8)] for y in range(h8)])
    vals = src[idx]
    lut = (np.array([c for c in pal256], np.uint8) if pal256 else
           np.stack([np.arange(256)] * 3 + [np.full(256, 255)], 1).astype(np.uint8))
    lut[:, 3] = 255
    out.append(("8b", Image.fromarray(lut[vals], "RGBA")))
    return out


def textures(d, only_new=False):
    """(label, image) for every texture; a 32-bit entry is shown in its least noisy reading.
    ONLY_NEW: just the 32-bit entries whose best reading is not the packed 4-bit one shown before."""
    from PIL import Image
    tex, pals = vrm.parse(d)
    small = [p for p in pals if p["w"] * p["h"] == 16]
    big = [vrm.unswizzle(vrm.colours(d, p["off"], 256)) for p in pals if p["w"] * p["h"] == 256]
    out = []
    for i, (t, pal) in enumerate(zip(tex, vrm.palettes_for(d, tex, pals))):
        try:
            if t["psm"] == 0:
                old = "4b" if small and t["w"] * 2 >= 64 else ""
                rs = sorted(readings(d, t, big[0] if big else None), key=lambda r: noise(r[1]))
                if noise(rs[0][1]) > 30:          # every reading looks like static: show them all
                    out += [("#%d %s?" % (i, tag), im) for tag, im in rs]
                    continue
                tag, im = rs[0]
                if only_new and tag == old:
                    continue
                out.append(("#%d %s" % (i, tag), im))
            elif pal is not None and not only_new:
                out.append(("#%d" % i, Image.frombytes("RGBA", (t["w"], t["h"]), vrm.decode(d, t, pal))))
        except Exception:  # noqa: BLE001
            pass
    return out


def main(argv):
    from PIL import Image, ImageDraw
    import numpy as np
    only_new = "--only-new" in argv
    argv = [x for x in argv if x != "--only-new"]
    outdir, pats = argv[0], argv[1:] or ["*.vrm", "*.pac"]
    os.makedirs(outdir, exist_ok=True)
    orig, a = Archives(), Archives()
    for mod, label in STEPS:
        if mod == "moviesubs":
            continue
        mod, _, fn = mod.partition(":")
        print(getattr(importlib.import_module(mod), fn or "apply")(a), label)
    places = []
    for n in sorted(a.by_name):
        if any(fnmatch.fnmatch(n, p) for p in pats):
            for arch, sec, _cnt in sorted(a.by_name[n]):
                places.append((n, "%s@%d:%d" % (n, arch, sec) if len(a.by_name[n]) > 1 else n))
    seen_file, seen_tex, items = set(), set(), []
    for n, ref in places:
        try:
            d = a.read(ref)
        except Exception as e:  # noqa: BLE001
            print("skip", ref, e)
            continue
        hf = hashlib.sha1(d).digest()
        if hf in seen_file or d[:4] != b"VM01":
            continue
        seen_file.add(hf)
        changed = d != orig.read(ref)
        try:
            texs = textures(d, only_new)
        except Exception as e:  # noqa: BLE001
            print("skip", ref, e)
            continue
        for lab, im in texs:
            px = np.asarray(im)
            if im.width < 16 or im.height < 8 or px[..., :3].std() < 4:
                continue
            ht = hashlib.sha1(px.tobytes()).digest()
            if ht in seen_tex:
                continue
            seen_tex.add(ht)
            if im.width > W:
                im = im.resize((W, im.height * W // im.width))
            items.append(("%s %s %dx%d" % (os.path.basename(n), lab, im.width, im.height), im, changed, n))
    pages, cur, x, y, rowh = [], [], 0, 0, 0
    for it in items:
        w, h = it[1].size
        if x + w > W:
            x, y, rowh = 0, y + rowh + 14, 0
        if y + h + 14 > H and cur:
            pages.append((cur, y + rowh + 14 if x else y))
            cur, x, y, rowh = [], 0, 0, 0
        cur.append((x, y) + it)
        x += w + 6
        rowh = max(rowh, h)
    if cur:
        pages.append((cur, y + rowh + 14))
    index = []
    for i, (cur, hgt) in enumerate(pages):
        sheet = Image.new("RGBA", (W, max(hgt, 20)), (60, 60, 60, 255))
        dr = ImageDraw.Draw(sheet)
        for x, y, label, im, changed, n in cur:
            sheet.alpha_composite(im.convert("RGBA"), (x, y + 12))
            dr.text((x, y), label, fill=(80, 255, 80, 255) if changed else (255, 255, 0, 255))
        sheet.convert("RGB").save(os.path.join(outdir, "%03d.png" % i))
        index.append("%03d %s" % (i, " ".join(sorted({c[-1] for c in cur}))))
    open(os.path.join(outdir, "index.txt"), "w", encoding="utf-8").write("\n".join(index) + "\n")
    print(len(items), "textures from", len(seen_file), "files on", len(pages), "pages ->", outdir)
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
