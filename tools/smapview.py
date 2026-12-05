"""Offline view (python -X utf8 tools/smapview.py OUT.png) of dat/smap_a.dat: every sprite drawn in grey from its sheet (rough: no palettes/blending)."""
import sys; sys.path[:0]=['tools','tools/ps2']
import numpy as np
from PIL import Image
import sprites, picwords
from archive import Archives

def view(a, out, words_only=False):
    sh = picwords.sheets(a.read('vrm/chizu00.vrm'))
    S = sprites.sprites(a.read('dat/smap_a.dat'))
    W, H = 1024, 512
    can = np.zeros((H, W), np.float32)
    for s in S:
        if s['tbp'] not in sh or (words_only and s['tbp'] != 0x1fc0):
            continue
        img = sh[s['tbp']][1].astype(np.float32) / 15
        u0, v0, u1, v1 = [int(round(c)) for c in s['uv']]
        x0, y0, x1, y1 = [int(round(c)) for c in s['xy']]
        if u1 <= u0 or x1 <= x0 or v1 <= v0 or y1 <= y0:
            continue
        piece = img[v0:v1, u0:u1]
        if piece.size == 0:
            continue
        p = np.asarray(Image.fromarray((piece * 255).astype(np.uint8)).resize((x1 - x0, y1 - y0)), np.float32) / 255
        ys, xs = slice(max(0, y0), min(H, y1)), slice(max(0, x0), min(W, x1))
        p = p[ys.start - y0:ys.stop - y0, xs.start - x0:xs.stop - x0]
        can[ys, xs] = np.maximum(can[ys, xs], p * (1.0 if s['tbp'] == 0x1fc0 else 0.45))
    Image.fromarray((can * 255).astype(np.uint8)).save(out)

if __name__ == '__main__':
    view(Archives(), sys.argv[1])
