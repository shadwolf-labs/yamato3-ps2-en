#!/usr/bin/env python3
"""Review page for the lines nobody has checked by ear: movie moments (script/movies.json) and battle radio
clips (script/battlevoices.tsv) where the speech-to-text was unsure, garbled, or where a line was left out.

Makes work/review/: each movie concerned as an .mp4 (picture + sound), each battle clip as a .wav, and
index.html: one card per item with a play button, the question in plain words, our English, what the computer
heard, and answer buttons + notes (kept in the browser; "Copy my answers" puts them on the clipboard).
Game data: work/ stays out of git. Same layout as the PS1 Game 2 movie review (Yamato PSX/Game 2).

  python -X utf8 tools/earreview.py          then open work/review/index.html in a browser
"""
import html
import json
import os
import shutil
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, os.path.join(HERE, "ps2"))
import pss  # noqa: E402

OUT = os.path.join(ROOT, "work", "review")
FFMPEG = shutil.which("ffmpeg") or "ffmpeg"

# (movie, from s, to s, question)
# Round 2 (2026-12-06): lines found missing by tools/speechcheck.py (SCEN_R), with draft subtitles shown.
ROUND = 2
MOVIES = [
    ("SCEN_R", 133, 143, "At 2:19, just after \"Wh-what is happening?\", both speech programs heard \"Ita zo! Kocchi "
                         "da!\" (\"There! Over here!\"). It has no subtitle on the disc yet; the draft is shown. Is "
                         "it said, and does the draft fit? (Who says it?)"),
    ("SCEN_R", 300, 333, "After the warp at 5:08 the first speech program broke down (it printed counting numbers), "
                         "so this stretch was never written down. The second program heard nothing until 5:32 "
                         "\"What happened to Sasha?\". Is anything said between 5:09 and 5:31 (not just noises)? "
                         "If so, what, and roughly when?"),
    ("SCEN_R", 329, 346, "Drafts: 5:32 \"Saasha wa dou natta nda?\" = \"What happened to Sasha?\"; 5:39 \"Warp-out "
                         "hannou!\" = \"Warp-out reading!\" (a ship is coming out of warp; same wording as in "
                         "the story); 5:40 \"Are wa... are wa...\" = \"That's... that's...\". Are they all said, "
                         "and do they fit? Anything else in between?"),
    ("SCEN_R", 344, 368, "Drafts: 5:47 \"Yukikaze...\" = \"The Yukikaze...\"; 5:49 \"Yukikaze da!\" = \"It's the "
                         "Yukikaze!\"; 5:54 \"Saasha...\" = \"Sasha...\". Then the existing \"Whew, my hands are "
                         "still shaking.\" Are they all said, and anything missing?"),
]
# Draft subtitles shown on the page (not on the disc yet): movie -> [start, end, English]
DRAFTS = {"SCEN_R": [[139.18, 140.6, "There! Over here!"], [331.89, 333.6, "What happened to Sasha?"],
                     [338.56, 340.2, "Warp-out reading!"], [340.44, 342.6, "That's... that's..."],
                     [347.02, 348.8, "The Yukikaze..."], [349.2, 350.8, "It's the Yukikaze!"],
                     [354.44, 356.3, "Sasha..."]]}

# Round 1 (answered 2026-12-06, applied): kept for the record.
MOVIES_ROUND1 = [
    ("SCEN_L", 66, 79, "Opening narration. At 1:13 the computer heard \"sorosoro\" (\"soon\"), which doesn't fit; we "
                       "read it as それぞれ \"each\": \"...each gazing up at the empty sky into which the Yamato had "
                       "flown.\" Does \"each\" fit what the narrator says?"),
    ("SCEN_L", 85, 102, "Narration from 1:26. Our subtitle says \"some 400,000 light-years from Earth\", but the "
                        "computer heard 約400万光年 (\"4 million light-years\"), split oddly over two lines. Which "
                        "number does the narrator say: yon-juu-man (400,000) or yon-hyaku-man (4 million)?"),
    ("SCEN_M", 0, 10, "Bridge report at 0:01. The computer heard \"kyuukaku-jou\" (nonsense), which we read as "
                      "球殻状 \"spherical (shell-shaped)\": \"Entering the spherical gas cloud. A star reading!\" "
                      "Does that fit?"),
    ("SCEN_M", 32, 41, "\"It can't be... the Earth!\" is heard twice: at 0:33 and again at 0:37. The computer wrote the "
                       "same words both times. Is the second one a different person (who?), or different words?"),
    ("SCEN_N", 3, 9, "At 0:05, just after \"Bow Wave-Motion Gun!\", the computer heard \"mugen beta-hou\"; we wrote "
                     "\"Infinite Beta Cannon!\" (無限β砲, the enemy's weapon). Is that the name said?"),
    ("SCEN_N", 30, 40, "At 0:35 the computer heard \"gekimon-sei ka?\" (no such word). We guessed \"The enemy's home "
                       "planet?\". What do you hear? Possibly the planet's name."),
    ("SCEN_O", 14, 20, "At 0:16: \"So that's the entrance at the south pole.\" (computer: 南極 \"nankyoku\", south "
                       "pole). Is it the south pole (not the north pole, hokkyoku)?"),
    ("SCEN_O", 19, 27, "At 0:23 the computer heard \"shinjiru nda. saa shiyou\" (\"Believe. Well, let's do it\"); we "
                       "read it as \"Trust her. Trust Sasha.\" (サーシアを信じろ). Is Sasha's name said?"),
    ("SCEN_P", 156, 169, "Sada's confession, from 2:37. The computer heard \"if we can't *sell* real bodies\" (売る), "
                         "which makes no sense; we wrote \"If we couldn't have real bodies, then with the heavy nucleon "
                         "bomb...\". Does that fit?"),
    ("SCEN_P", 168, 188, "Sada to Yuki, from 2:49. The computer heard \"...loved only one *mother*\" (お母さん), "
                         "which doesn't fit; we wrote \"...loves only one man\". Does that fit? Is she saying she "
                         "loved/admired such a woman?"),
    ("SCEN_Q", 0, 9, "Right at the start: \"Susumu!\" then \"Hey, Mamoru! Don't move!\" (computer: \"korya, "
                     "Mamoru! ugoicha ikan!\"). Is it Mamoru's name (Kodai's brother), and does \"Don't move\" fit?"),
    ("SCEN_Q", 353, 371, "At 6:01, after \"Thank you, everyone\", the computer heard \"Sasha, miyo\" (\"Sasha, "
                         "look\"). We wrote only \"Sasha...\". Who speaks, and is there a \"look\" after her name?"),
    ("SCEN_R", 209, 221, "At 3:34 the computer heard \"teki to shi, barrier wo fukki\" (half nonsense); we wrote "
                         "\"The enemy barrier is back!\". Two short words before it (3:30 and 3:33) were left "
                         "without subtitles. What is said?"),
    ("SCEN_R", 236, 249, "At 4:05 the computer heard \"sensou toka ka, ba, barrier ga!\"; we wrote only \"The "
                         "barrier... the barrier is...!\". What comes before \"barrier\"?"),
]

# (clip, question). Battle radio: one short clip each, said in battle; no picture.
CLIPS = []  # game 3: battle voices are byte-identical to game 2 (checked there)


def srt(path):
    if not os.path.exists(path):
        return []
    out = []
    for block in open(path, encoding="utf8").read().strip().split("\n\n"):
        lines = block.strip().split("\n")
        if len(lines) >= 3 and "-->" in lines[1]:
            a, b = [x.strip().replace(",", ".") for x in lines[1].split("-->")]
            ta = sum(float(p) * m for p, m in zip(a.split(":"), (3600, 60, 1)))
            tb = sum(float(p) * m for p, m in zip(b.split(":"), (3600, 60, 1)))
            out.append((ta, tb, " ".join(lines[2:])))
    return out


def mmss(x):
    return "%d:%02d" % divmod(int(x), 60)


def make_mp4(movie):
    mp4 = os.path.join(OUT, movie + ".mp4")
    if os.path.exists(mp4):
        return
    video, _, _ = pss.split(open(os.path.join(ROOT, "work", "disc", "MOVIE", movie + ".PSS"), "rb").read())
    m2v = os.path.join(OUT, movie + ".m2v")
    open(m2v, "wb").write(video)
    subprocess.run([FFMPEG, "-hide_banner", "-loglevel", "error", "-y", "-f", "mpegvideo", "-i", m2v,
                    "-i", os.path.join(ROOT, "work", "audio", "movies", movie + ".wav"),
                    "-c:v", "libx264", "-crf", "20", "-pix_fmt", "yuv420p", "-c:a", "aac", "-b:a", "160k",
                    "-shortest", mp4], check=True)
    os.remove(m2v)


def main():
    os.makedirs(OUT, exist_ok=True)
    subs = json.load(open(os.path.join(ROOT, "script", "movies.json"), encoding="utf8"))
    bvja = os.path.join(ROOT, "work", "audio", "bv_ja.tsv")
    ja_rows = {r.split("\t")[0]: r.rstrip("\n").split("\t") for r in
               open(bvja, encoding="utf8")} if os.path.exists(bvja) else {}
    en_rows = {r.split("\t")[0]: r.rstrip("\n").split("\t")[3] for r in
               open(os.path.join(ROOT, "script", "battlevoices.tsv"), encoding="utf8") if not r.startswith("#")}
    cards, cues = [], {}
    for movie in sorted({m for m, *_ in MOVIES}):
        make_mp4(movie)
        en = [[a, b, t] for a, b, t in subs.get(movie, []) if isinstance(a, (int, float))]
        en = sorted(en + [[a, b, "(draft) " + t] for a, b, t in DRAFTS.get(movie, [])])
        v2 = os.path.join(ROOT, "work", "audio", "v2check", movie + ".json")  # second transcript, if made
        ja = ([[x["start"], x["end"], x["text"].strip()] for x in json.load(open(v2, encoding="utf8"))["segments"]]
              if ROUND >= 2 and os.path.exists(v2) else
              [[a, b, t] for a, b, t in srt(os.path.join(ROOT, "work", "audio", "v3", movie + ".srt"))])
        cues[movie] = {"en": en, "ja": ja}
    n = 0
    for movie, a, b, q in MOVIES:
        n += 1
        ours = [t for x, y, t in cues[movie]["en"] if y > a and x < b]
        heard = ["%s %s" % (mmss(x), t) for x, y, t in cues[movie]["ja"] if y > a and x < b]
        cards.append(dict(n=n, kind="movie", src=movie + ".mp4", movie=movie, a=a, b=b, q=q, ours=ours, heard=heard,
                          title="Movie %s" % movie, when="%s - %s" % (mmss(a), mmss(b))))
    for clip, q in CLIPS:
        n += 1
        src = [os.path.join(ROOT, "work", "audio", d, clip + ".wav") for d in ("esub", "emiss")]
        shutil.copyfile(next(f for f in src if os.path.exists(f)), os.path.join(OUT, clip + ".wav"))
        en = en_rows.get(clip)
        cards.append(dict(n=n, kind="clip", src=clip + ".wav", movie="", a=0, b=0, q=q,
                          ours=[en] if en else [], heard=[ja_rows[clip][3]] if clip in ja_rows else [],
                          title="Battle radio clip %s" % clip, when=""))
    open(os.path.join(OUT, "index.html"), "w", encoding="utf8").write(page(cards, cues))
    print(len(cards), "items ->", os.path.join(OUT, "index.html"))


def page(cards, cues):
    esc = html.escape
    parts = []
    first_clip = True
    for c in cards:
        if c["kind"] == "clip" and first_clip:
            first_clip = False
            parts.append('<h1 class="sec">Part 2: battle radio voices</h1><p>Short clips the crew and enemies say during '
                         'battles. Our English shows in the battle\'s help line at the bottom of the screen while the '
                         'voice plays.</p>')
        if c["kind"] == "movie":
            player = ('<video id="v{n}" src="{src}" data-movie="{movie}" controls preload="metadata"></video>'
                      '<div class="row"><button class="play" data-n="{n}" data-a="{a}" data-b="{b}">&#9654; Play this bit'
                      '</button><button class="jp" data-n="{n}">Show computer\'s Japanese instead</button></div>')
        else:
            player = '<audio id="v{n}" src="{src}" controls preload="metadata"></audio>'
        parts.append(("""
<section class="card" id="c{n}">
  <h2>{n}. {title} <span class="when">{when}</span></h2>
  <p class="q">{q}</p>
  """ + player + """
  <div class="cols">
    <div><h3>Our English now</h3><ul>{ours}</ul></div>
    <div><h3>What the computer heard</h3><ul class="ja">{heard}</ul></div>
  </div>
  <fieldset><legend>Your answer</legend>
    <label><input type="radio" name="a{n}" value="Our English is right"> Our English is right</label>
    <label><input type="radio" name="a{n}" value="Needs a change"> Needs a change</label>
    <label><input type="radio" name="a{n}" value="Can't tell"> Can't tell</label>
    <textarea name="t{n}" placeholder="What do you hear? What should it say? (optional)"></textarea>
  </fieldset>
</section>""").format(n=c["n"], title=esc(c["title"]), when=c["when"], q=esc(c["q"]), src=c["src"],
                      movie=c["movie"], a=c["a"], b=c["b"],
                      ours="".join("<li>%s</li>" % esc(t).replace("\n", "<br>") for t in c["ours"])
                      or "<li><i>(no subtitle)</i></li>",
                      heard="".join("<li>%s</li>" % esc(t) for t in c["heard"]) or "<li><i>(nothing)</i></li>"))
    return """<!doctype html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width">
<title>Yamato PS2 game 3: lines to check by ear (round """ + str(ROUND) + """)</title>
<style>
:root{--bg:#f6f6f4;--fg:#1b1b1b;--card:#fff;--muted:#666;--line:#ddd;--accent:#1f5fae}
@media (prefers-color-scheme:dark){:root{--bg:#141414;--fg:#e8e8e8;--card:#1f1f1f;--muted:#aaa;--line:#333;--accent:#7db2ff}}
body{background:var(--bg);color:var(--fg);font:16px/1.5 system-ui,sans-serif;margin:0 auto;max-width:900px;padding:16px}
h1{font-size:1.5em}h1.sec{margin-top:40px}.card{background:var(--card);border:1px solid var(--line);border-radius:10px;padding:16px;margin:18px 0}
h2{margin:0 0 6px;font-size:1.15em}.when{color:var(--muted);font-weight:normal}.q{margin:6px 0 10px}
video{width:100%;max-width:640px;background:#000;border-radius:6px;display:block}audio{width:100%;max-width:640px}
.row{margin:8px 0;display:flex;gap:8px;flex-wrap:wrap}
button{font:inherit;padding:6px 14px;border-radius:6px;border:1px solid var(--line);background:var(--card);color:var(--fg);cursor:pointer}
button.play{background:var(--accent);color:#fff;border-color:var(--accent)}
.cols{display:grid;grid-template-columns:1fr 1fr;gap:12px}@media (max-width:640px){.cols{grid-template-columns:1fr}}
h3{font-size:.9em;color:var(--muted);margin:6px 0}ul{margin:0;padding-left:18px}.ja{font-size:.95em}
fieldset{border:1px solid var(--line);border-radius:8px;margin-top:10px}label{margin-right:14px;white-space:nowrap}
textarea{width:100%;box-sizing:border-box;margin-top:8px;min-height:3em;font:inherit;background:var(--bg);color:var(--fg);border:1px solid var(--line);border-radius:6px}
#bar{position:sticky;top:0;background:var(--bg);padding:8px 0;border-bottom:1px solid var(--line);display:flex;gap:10px;align-items:center;flex-wrap:wrap;z-index:2}
#msg{color:var(--muted)}
</style></head><body>
<h1>Yamato game 3 (Collapse of the Double Galaxies): lines to check by ear (round """ + str(ROUND) + """)</h1>
<p>The Japanese in these spots was written down by speech-to-text software, which was unsure, heard nonsense, or
we left a line out. For each item: press <b>Play this bit</b> (movies: it plays just that moment with our English
subtitles, then stops) or the play button (battle clips), then pick an answer. Write what you hear or what it
should say in the box if you like. Subtitles marked "(draft)" are not on the disc yet. Your answers stay in this browser while you work. When done, press
<b>Copy my answers</b> and paste them into the chat.</p>
<div id="bar"><button id="copy">Copy my answers</button><span id="msg"></span></div>
<h1 class="sec">Part 1: movies</h1>
""" + "".join(parts) + """
<script>
const CUES = """ + json.dumps(cues, ensure_ascii=False) + """;
document.querySelectorAll("video").forEach(v => {
  const c = CUES[v.dataset.movie];
  for (const [kind, label] of [["en", "Our English"], ["ja", "What the computer heard"]]) {
    const t = v.addTextTrack("subtitles", label, kind);
    for (const [a, b, text] of c[kind]) t.addCue(new VTTCue(a, b, text));
    t.mode = kind === "en" ? "showing" : "hidden";
  }
});
const KEY = "yamato3-ps2-ear-review-" + """ + str(ROUND) + """;
let saved = {};
try { saved = JSON.parse(localStorage.getItem(KEY) || "{}"); } catch (e) {}
function store() { try { localStorage.setItem(KEY, JSON.stringify(saved)); } catch (e) {} }
document.querySelectorAll("input[type=radio], textarea").forEach(el => {
  const k = el.name;
  if (el.type === "radio") { if (saved[k] === el.value) el.checked = true; el.addEventListener("change", () => { saved[k] = el.value; store(); }); }
  else { if (saved[k]) el.value = saved[k]; el.addEventListener("input", () => { saved[k] = el.value; store(); }); }
});
document.querySelectorAll("video, audio").forEach(m => m.addEventListener("play", () => {
  document.querySelectorAll("video, audio").forEach(o => { if (o !== m) o.pause(); });
}));
document.querySelectorAll("button.play").forEach(b => b.addEventListener("click", () => {
  const v = document.getElementById("v" + b.dataset.n), a = +b.dataset.a, e = +b.dataset.b;
  v.currentTime = Math.max(0, a); v.play();
  const stop = () => { if (v.currentTime >= e) { v.pause(); v.removeEventListener("timeupdate", stop); } };
  v.addEventListener("timeupdate", stop);
}));
document.querySelectorAll("button.jp").forEach(b => b.addEventListener("click", () => {
  const t = document.getElementById("v" + b.dataset.n).textTracks;
  const jp = t[1].mode !== "showing";
  t[0].mode = jp ? "hidden" : "showing"; t[1].mode = jp ? "showing" : "hidden";
  b.textContent = jp ? "Show our English instead" : "Show computer's Japanese instead";
}));
document.getElementById("copy").addEventListener("click", async () => {
  const lines = [];
  document.querySelectorAll(".card").forEach(c => {
    const n = c.id.slice(1), h = c.querySelector("h2").textContent.trim();
    const a = saved["a" + n] || "(no answer)", t = (saved["t" + n] || "").trim();
    lines.push(h + ": " + a + (t ? " - " + t : ""));
  });
  const text = "Game 3 ear review (round """ + str(ROUND) + """) answers\\n" + lines.join("\\n");
  try { await navigator.clipboard.writeText(text); document.getElementById("msg").textContent = "Copied - paste it into the chat."; }
  catch (e) { const w = window.open("", "_blank"); if (w) { w.document.body.innerText = text; } document.getElementById("msg").textContent = "Couldn't copy automatically: the answers opened in a new tab to copy by hand."; }
});
</script></body></html>"""


if __name__ == "__main__":
    main()
