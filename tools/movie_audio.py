#!/usr/bin/env python3
"""Extract the sound of PSS movies to WAV (48 kHz stereo PCM16, little-endian; see tools/ps2/pss.py).
  python -X utf8 -I tools/movie_audio.py OUTDIR MOVIE.PSS ..."""
import os
import sys
import wave

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "ps2"))
import pss  # noqa: E402

out = sys.argv[1]
os.makedirs(out, exist_ok=True)
for path in sys.argv[2:]:
    data = open(path, "rb").read()
    _video, sound, _n = pss.split(data)
    info, pos = pss.parse_sound_header(sound)
    pcm = pss.deinterleave_pcm16(sound[pos:pos + info["data_size"]], info["channels"], info["interleave"])
    name = os.path.splitext(os.path.basename(path))[0]
    with wave.open(os.path.join(out, name + ".wav"), "wb") as w:
        w.setnchannels(info["channels"]); w.setsampwidth(2); w.setframerate(info["rate"])
        w.writeframes(pcm.tobytes())
    print(name, info, "%.1f s" % (len(pcm) / info["channels"] / info["rate"]))
