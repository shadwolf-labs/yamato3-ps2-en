#!/usr/bin/env python3
"""Find text stored in an unknown character code: searches FILE for runs of 1- or 2-byte units
whose pattern of repeats matches TEXT (same letter = same code, different letters = different codes).
  patfind.py FILE TEXT [TEXT ...]"""
import sys
import numpy as np


def find(data, text, unit, endian="<"):
    n = len(text)
    first = {}
    for i, ch in enumerate(text):
        first.setdefault(ch, i)
    ref = [first[ch] for ch in text]
    dt = np.dtype(endian + ("u1" if unit == 1 else "u2"))
    hits = []
    for align in range(unit):
        buf = data[align:]
        a = np.frombuffer(buf[:len(buf) // unit * unit], dtype=dt)
        m = len(a) - n + 1
        if m <= 0:
            continue
        ok = np.ones(m, bool)
        for i in range(n):
            j = ref[i]
            if j != i:
                ok &= a[i:i + m] == a[j:j + m]
        for i in range(n):  # distinct letters -> distinct codes (only firsts)
            if ref[i] != i:
                continue
            for k in range(i):
                if ref[k] == k:
                    ok &= a[i:i + m] != a[k:k + m]
        for p in np.nonzero(ok)[0][:20]:
            hits.append(align + int(p) * unit)
    return hits


if __name__ == "__main__":
    data = open(sys.argv[1], "rb").read()
    for text in sys.argv[2:]:
        for unit, e in ((1, "<"), (2, "<"), (2, ">")):
            for h in find(data, text, unit, e):
                print(text, f"unit{unit}{e}", hex(h), data[h:h + len(text) * unit].hex(" "))
