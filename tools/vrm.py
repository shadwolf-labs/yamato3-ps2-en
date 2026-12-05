#!/usr/bin/env python3
"""
VM01 texture files (vrm/*.vrm): header "VM01", u32 entry count N, then N entries, textures (20 bytes):
  u8 0x1B, u8 psm (0x00 32-bit RGBA, 0x13 8-bit indexed, 0x14 4-bit indexed), u16 id, u16 w, u16 h, u32 0,
  u16 buffer w, u16 buffer h, u32 data offset
and palettes (12 bytes): u8 0x1C, u8 0, u16 id, u16 w, u16 h, u32 data offset
(16x16 = 256 colours, 8x2 = 16 colours, 32-bit RGBA, PS2 alpha 0-128), until the first data offset.
Which palette an indexed texture uses: the next palette in order whose id follows (guess: the palettes are
listed in the order of the indexed textures). 256-colour palettes are in the PS2's swizzled CLUT order.

Some 32-bit entries really hold 4-bit pictures of twice the width and height, swizzled (see swz4_index):
for those (2W x 4H) the tool also writes NN_4bit.png (grey levels; palette not known from the file).

  python -X utf8 tools/vrm.py FILE.vrm OUTDIR      (Pillow: no -I) -> OUTDIR/NN.png for every texture
  from vrm import parse, decode
"""
import os
import struct
import sys


def parse(d):
    """Entries from offset 4, each a texture (first byte 0x1B, 20 bytes) or a palette (0x1C, 12 bytes),
    until an end entry (0x1A)."""
    assert d[:4] == b"VM01"
    tex, pals = [], []
    p = 4
    while d[p] != 0x1A:
        if d[p] == 0x1B:
            _t, psm, ident, w, h, _z, bw, bh, off = struct.unpack_from("<BBHHHIHHI", d, p)
            tex.append({"psm": psm, "id": ident, "w": w, "h": h, "off": off, "entry": p})
            p += 20
        elif d[p] == 0x1C:
            _t, _z, ident, w, h, off = struct.unpack_from("<BBHHHI", d, p)
            pals.append({"id": ident, "w": w, "h": h, "off": off, "entry": p})
            p += 12
        else:
            raise ValueError("unknown entry %02x at %x" % (d[p], p))
    return tex, pals


def swz4_index(x, y, width, height):
    """Byte index and nibble shift of 4-bit pixel (x, y) in a WIDTH x HEIGHT 4-bit picture that was uploaded
    to the GS as a 32-bit (PSMCT32) picture of WIDTH/2 x HEIGHT/4 and is read back as PSMT4: the usual
    "4-bit swizzle" (checked: the title logo pieces decode cleanly)."""
    page_x, page_y = x & ~0x7F, y & ~0x7F
    pages_h, pages_v = (width + 127) // 128, (height + 127) // 128
    page = (page_y // 128) * pages_h + page_x // 128
    page_loc = ((page // pages_v) * 32) * height * 2 + ((page % pages_v) * 64) * 4
    lx, ly = x & 0x7F, y & 0x7F
    block_loc = ((lx & ~0x1F) >> 1) * height + (ly & ~0xF) * 2
    swap = (((y + 2) >> 2) & 1) * 4
    pos_y = (((y & ~3) >> 1) + (y & 1)) & 7
    column_loc = pos_y * height * 2 + ((x + swap) & 7) * 4
    return page_loc + block_loc + column_loc + ((x >> 3) & 3), ((y >> 1) & 1) * 4


def unswizzle4(src, width, height):
    """-> list of 4-bit values, row by row."""
    out = []
    for y in range(height):
        for x in range(width):
            i, sh = swz4_index(x, y, width, height)
            out.append((src[i] >> sh) & 15)
    return out


def swizzle4(values, width, height):
    """Inverse of unswizzle4 -> bytes (width * height / 2)."""
    out = bytearray(width * height // 2)
    for y in range(height):
        for x in range(width):
            i, sh = swz4_index(x, y, width, height)
            out[i] = (out[i] & ~(15 << sh)) | ((values[y * width + x] & 15) << sh)
    return bytes(out)


def swz8_index(x, y, width):
    """Byte index of 8-bit pixel (x, y) in a WIDTH-wide 8-bit picture uploaded to the GS as a 32-bit
    (PSMCT32) picture of WIDTH/2 x HEIGHT/2 and read back as PSMT8: the usual "8-bit swizzle"
    (checked on vrm/arasua00.vrm entries 0 and 2, 128x128 -> 256x256)."""
    block = (y & ~0xF) * width + (x & ~0xF) * 2
    swap = (((y + 2) >> 2) & 1) * 4
    pos_y = (((y & ~3) >> 1) + (y & 1)) & 7
    column = pos_y * width * 2 + ((x + swap) & 7) * 4
    return block + column + ((y >> 1) & 1) + ((x >> 2) & 2)


def unswizzle8(src, width, height):
    """-> bytes, row by row."""
    return bytes(src[swz8_index(x, y, width)] for y in range(height) for x in range(width))


def swizzle8(values, width, height):
    """Inverse of unswizzle8."""
    out = bytearray(width * height)
    for y in range(height):
        for x in range(width):
            out[swz8_index(x, y, width)] = values[y * width + x]
    return bytes(out)


def unswizzle(pal):
    """PS2 256-colour CLUT: blocks of 8 colours with entries 8-15 and 16-23 swapped in every 32."""
    out = list(pal)
    for i in range(0, 256, 32):
        out[i + 8:i + 16], out[i + 16:i + 24] = pal[i + 16:i + 24], pal[i + 8:i + 16]
    return out


def colours(d, p, n):
    return [(d[p + 4 * i], d[p + 4 * i + 1], d[p + 4 * i + 2], min(255, d[p + 4 * i + 3] * 2)) for i in range(n)]


def decode(d, t, pal=None):
    """RGBA bytes of texture T."""
    w, h, off = t["w"], t["h"], t["off"]
    out = bytearray()
    if t["psm"] == 0x00:
        for i in range(w * h):
            r, g, b, a = d[off + 4 * i:off + 4 * i + 4]
            out += bytes((r, g, b, min(255, a * 2)))
    elif t["psm"] == 0x13:
        for i in range(w * h):
            out += bytes(pal[d[off + i]])
    elif t["psm"] == 0x14:
        for i in range(w * h):
            v = d[off + i // 2]
            out += bytes(pal[(v >> 4) if i & 1 else (v & 15)])
    return bytes(out)


def palettes_for(d, tex, pals):
    """Guess: indexed textures take the palettes in order (256 colours for 8-bit, 16 for 4-bit)."""
    big = [colours(d, p["off"], 256) for p in pals if p["w"] * p["h"] == 256]
    small = [colours(d, p["off"], 16) for p in pals if p["w"] * p["h"] == 16]
    out, bi, si = [], 0, 0
    for t in tex:
        if t["psm"] == 0x13:
            out.append(unswizzle(big[bi]) if bi < len(big) else None)
            bi += 1
        elif t["psm"] == 0x14:
            out.append(small[si] if si < len(small) else None)
            si += 1
        else:
            out.append(None)
    return out


def decode_packed4(d, t, pal):
    """A 32-bit entry W x H that really holds a 4-bit picture of 2W x 4H (same bytes; see swz4_index;
    checked on vrm/taitoru.vrm: 128x64 -> 256x256 title text atlas)."""
    w, h = t["w"] * 2, t["h"] * 4
    vals = unswizzle4(d[t["off"]:t["off"] + t["w"] * t["h"] * 4], w, h)
    return w, h, b"".join(bytes(pal[v]) for v in vals)


def main(path, outdir):
    from PIL import Image
    d = open(path, "rb").read()
    tex, pals = parse(d)
    small = [p for p in pals if p["w"] * p["h"] == 16]
    os.makedirs(outdir, exist_ok=True)
    for i, (t, pal) in enumerate(zip(tex, palettes_for(d, tex, pals))):
        if t["psm"] != 0 and pal is None:
            print(i, "no palette")
            continue
        Image.frombytes("RGBA", (t["w"], t["h"]), decode(d, t, pal)).save(os.path.join(outdir, "%02d.png" % i))
        if t["psm"] == 0 and small:     # could be a packed 4-bit picture: also write that reading
            w, h, rgba = decode_packed4(d, t, [(v * 17, v * 17, v * 17, 255) for v in range(16)])
            Image.frombytes("RGBA", (w, h), rgba).save(os.path.join(outdir, "%02d_4bit.png" % i))
        print(i, "psm %02x id %x %dx%d off %x" % (t["psm"], t["id"], t["w"], t["h"], t["off"]))
    print(len(pals), "palettes:", [(p["id"], p["w"], p["h"]) for p in pals])


if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2])
