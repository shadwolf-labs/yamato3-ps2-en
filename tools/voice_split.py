#!/usr/bin/env python3
"""Split a VOICE/*.STR file (headerless PS2 ADPCM, mono) into its clips (each ends with a frame
flagged 1 followed by a frame flagged 7) and write one WAV per clip.
  python -X utf8 -I tools/voice_split.py IN.STR OUTDIR RATE   -> OUTDIR/NAME_NNN.wav + NAME.tsv (clip, offset, seconds)"""
import os
import sys
import wave

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import vag  # noqa: E402


def clips(d):
    start = 0
    p = 0
    while p < len(d):
        if d[p + 1] == 7:
            yield start, p + 16
            start = p + 16
        p += 16
    if start < len(d) and any(d[start:]):
        yield start, len(d)


def main(src, out, rate):
    os.makedirs(out, exist_ok=True)
    d = open(src, "rb").read()
    name = os.path.splitext(os.path.basename(src))[0]
    with open(os.path.join(out, name + ".tsv"), "w") as t:
        t.write("clip\toffset\tseconds\n")
        for n, (a, b) in enumerate(clips(d)):
            pcm = vag.decode(d[a:b])
            with wave.open(os.path.join(out, "%s_%03d.wav" % (name, n)), "wb") as w:
                w.setnchannels(1); w.setsampwidth(2); w.setframerate(rate)
                w.writeframes(pcm.tobytes())
            t.write("%d\t%x\t%.2f\n" % (n, a, len(pcm) / rate))
    print(name, n + 1, "clips")


if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2], int(sys.argv[3]))
