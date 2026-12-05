#!/usr/bin/env python3
"""Pattern search with record strides: a character code (u8/u16/u32) every STRIDE bytes.
  patfind2.py FILE TEXT  -> prints (stride, unit, offset) hits"""
import sys
import numpy as np


def find(data, text, unit, stride, limit=10):
    n = len(text)
    first = {}
    ref = [first.setdefault(ch, i) for i, ch in enumerate(text)]
    firsts = [i for i in range(n) if ref[i] == i]
    dt = {1: "u1", 2: "<u2", 4: "<u4"}[unit]
    hits = []
    for phase in range(stride):
        cnt = (len(data) - phase) // stride
        if cnt < n:
            continue
        rows = np.frombuffer(data[phase:phase + cnt * stride], dtype=np.uint8).reshape(cnt, stride)
        if unit == 1:
            a = rows[:, 0].astype(np.int64)
        else:
            if stride < unit:
                continue
            a = rows[:, :unit].copy().view(dt).reshape(-1).astype(np.int64)
        m = cnt - n + 1
        ok = np.ones(m, bool)
        for i in range(n):
            if ref[i] != i:
                ok &= a[i:i + m] == a[ref[i]:ref[i] + m]
        for x, i in enumerate(firsts):
            for k in firsts[:x]:
                ok &= a[i:i + m] != a[k:k + m]
        for p in np.nonzero(ok)[0][:limit]:
            hits.append(phase + int(p) * stride)
    return hits


if __name__ == "__main__":
    data = open(sys.argv[1], "rb").read()
    text = sys.argv[2]
    strides = [int(s) for s in sys.argv[3].split(",")] if len(sys.argv) > 3 else [1, 2, 3, 4, 6, 8, 12, 16, 20, 24, 28, 32, 48, 64]
    for stride in strides:
        for unit in (1, 2, 4):
            if unit > stride:
                continue
            h = find(data, text, unit, stride)
            if h:
                print(stride, unit, [hex(x) for x in h][:10], flush=True)
