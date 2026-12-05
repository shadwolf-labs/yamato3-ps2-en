#!/usr/bin/env python3
"""
Contact sheets of the pictures in .vrm files, read straight from the disc archives (for finding text in
pictures). Each texture is drawn on a dark grey background with its number; packed 4-bit entries (see
vrm.decode_packed4) are drawn in grey levels next to their 32-bit reading.

  python -X utf8 tools/vrmsheet.py OUT.png NAME [NAME ...]    (Pillow: no -I)
      NAME = disc name (vrm/menyuu00.vrm) or a glob over names (uen/tuto*.vrm)
"""
import fnmatch
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(HERE, "ps2"))
import vrm  # noqa: E402
from archive import Archives  # noqa: E402


def pictures(a, name):
    from PIL import Image
    d = a.read(name)
    tex, pals = vrm.parse(d)
    small = [p for p in pals if p["w"] * p["h"] == 16]
    out = []
    for i, (t, pal) in enumerate(zip(tex, vrm.palettes_for(d, tex, pals))):
        if t["psm"] != 0 and pal is None:
            continue
        out.append(("%s #%d %dx%d" % (os.path.basename(name), i, t["w"], t["h"]),
                    Image.frombytes("RGBA", (t["w"], t["h"]), vrm.decode(d, t, pal))))
        if t["psm"] == 0 and small:
            w, h, rgba = vrm.decode_packed4(d, t, [(v * 17, v * 17, v * 17, 255) for v in range(16)])
            out.append(("%s #%d 4bit" % (os.path.basename(name), i), Image.frombytes("RGBA", (w, h), rgba)))
    return out


def main(argv):
    from PIL import Image, ImageDraw
    out, pats = argv[0], argv[1:]
    a = Archives()
    names = sorted({n for n in a.by_name for p in pats if fnmatch.fnmatch(n, p)})
    items = []
    for n in names:
        try:
            if len(a.by_name[n]) > 1:      # same name in several places: the first
                n = "%s@%d" % (n, sorted(a.by_name[n])[0][1])
            items += pictures(a, n)
        except Exception as e:  # noqa: BLE001
            print("skip", n, e)
    width, x, y, rowh = 1600, 0, 0, 0
    places = []
    for label, im in items:
        w, h = im.size
        if x + w > width:
            x, y, rowh = 0, y + rowh + 14, 0
        places.append((x, y, label, im))
        x += w + 6
        rowh = max(rowh, h)
    sheet = Image.new("RGBA", (width, y + rowh + 14), (60, 60, 60, 255))
    dr = ImageDraw.Draw(sheet)
    for x, y, label, im in places:
        sheet.alpha_composite(im, (x, y + 12))
        dr.text((x, y), label, fill=(255, 255, 0, 255))
    sheet.convert("RGB").save(out)
    print(len(items), "pictures from", len(names), "files ->", out, sheet.size)


if __name__ == "__main__":
    main(sys.argv[1:])
