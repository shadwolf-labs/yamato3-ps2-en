import struct, sys
g1 = open('../Game 2/work/disc/SLPS_251.61', 'rb').read()
g2 = open('work/disc/SLPS_251.64', 'rb').read()
def hdr(d):
    off, = struct.unpack_from('<I', d, 0x1C)
    t, o, va, pa, fs, ms, fl, al = struct.unpack_from('<8I', d, off)
    return o, va, fs, ms
o1, v1, f1, m1 = hdr(g1); o2, v2, f2, m2 = hdr(g2)
print('g1', hex(o1), hex(v1), hex(f1), hex(m1), 'end', hex(v1 + m1))
print('g2', hex(o2), hex(v2), hex(f2), hex(m2), 'end', hex(v2 + m2))
import numpy as np
def words(d, o, fs):
    return np.frombuffer(d[o:o + fs // 4 * 4], '<u4')
w1, w2 = words(g1, o1, f1), words(g2, o2, f2)
def mask(w):
    op = w >> 26
    m = np.where((op == 2) | (op == 3), w & 0xFC000000, w)
    itype = (op >= 4)
    m = np.where(itype, m & 0xFFFF0000, m)
    return m
m1, m2 = mask(w1), mask(w2)
def find(addr1, n=48):
    i = (addr1 - v1) // 4
    pat = m1[i:i + n]
    # candidate positions via first word, then score
    best = []
    from numpy.lib.stride_tricks import sliding_window_view
    win = sliding_window_view(m2, n)
    score = (win == pat).sum(1)
    top = np.argsort(-score)[:3]
    return [(hex(v2 + 4 * t), int(score[t])) for t in top]
for a in [int(x, 16) for x in sys.argv[1:]]:
    print(hex(a), find(a))
