#!/usr/bin/env python3
"""Contact sheet: sheet.py OUT.png COLS W PNG... (run without -I so Pillow is found)."""
import sys
from PIL import Image
out, cols, w = sys.argv[1], int(sys.argv[2]), int(sys.argv[3])
fs = sys.argv[4:]
h = w * 3 // 4
s = Image.new("RGB", (cols * w, ((len(fs) + cols - 1) // cols) * h))
for i, f in enumerate(fs):
    s.paste(Image.open(f).convert("RGB").resize((w, h)), ((i % cols) * w, (i // cols) * h))
s.save(out)
