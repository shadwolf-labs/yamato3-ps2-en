#!/usr/bin/env python3
"""Speech coverage check: is every stretch of speech in the movies covered by one of our subtitles?
Compares two independent machine transcripts of each movie (work/audio/v3/*.srt = large-v3, the one the
subtitles were written from; work/audio/v2check/*.json = large-v2 with Silero VAD, a second opinion) with
script/movies.json. A transcript segment is flagged when less than half of it lies under a subtitle.
  python -X utf8 -I tools/speechcheck.py
"""
import json
import os
import re

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
MOVIES = ["SCEN_L", "SCEN_M", "SCEN_N", "SCEN_O", "SCEN_P", "SCEN_Q", "SCEN_R", "SCEN_OPC"]


def srt(path):
    out = []
    if not os.path.exists(path):
        return None
    for block in open(path, encoding="utf-8-sig").read().strip().split("\n\n"):
        lines = block.strip().split("\n")
        if len(lines) < 3:
            continue
        a, _, b = lines[1].partition(" --> ")
        t = lambda s: sum(float(x) * m for x, m in zip(re.split("[:,]", s)[:3], (3600, 60, 1))) + int(s[-3:]) / 1000
        out.append((t(a.strip()), t(b.strip()), " ".join(lines[2:])))
    return out


def wjson(path):
    if not os.path.exists(path):
        return None
    return [(s["start"], s["end"], s["text"].strip()) for s in json.load(open(path, encoding="utf-8"))["segments"]]


def covered(a, b, subs):
    got = sum(max(0.0, min(b, e) - max(a, s)) for s, e, _ in subs)
    return got / max(b - a, 0.01)


def main():
    subs_all = json.load(open(os.path.join(ROOT, "script", "movies.json"), encoding="utf-8"))
    total = 0
    for m in MOVIES:
        subs = [tuple(x[:3]) for x in subs_all.get(m, [])]
        for label, segs in (("v3", srt(os.path.join(ROOT, "work", "audio", "v3", m + ".srt"))),
                            ("v2", wjson(os.path.join(ROOT, "work", "audio", "v2check", m + ".json")))):
            if segs is None:
                print("%-8s %s: no transcript" % (m, label))
                continue
            bad = [(a, b, t, covered(a, b, subs)) for a, b, t in segs if covered(a, b, subs) < 0.5]
            total += len(bad)
            print("%-8s %s: %d segments, %d not under a subtitle" % (m, label, len(segs), len(bad)))
            for a, b, t, c in bad:
                near = [x for x in subs if x[0] < b + 3 and x[1] > a - 3]
                print("    %6.2f-%6.2f (%3d%%) %s" % (a, b, c * 100, t))
                for s, e, en in near:
                    print("        near sub %6.2f-%6.2f %s" % (s, e, en))
    print("flagged:", total)


if __name__ == "__main__":
    main()
