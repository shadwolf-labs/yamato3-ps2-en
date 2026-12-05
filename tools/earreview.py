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
MOVIES = [
    ("REM_01", 0, 30, "DONE (your answer): from 0:08 it is the engineer's last report from PS1 Game 2's movie M39, now "
                      "subtitled the same way: \"Engine output falling... but all's well here...\". Only if you like: "
                      "is anything spoken in the first 8 seconds?"),
    ("SCEN_D", 0, 8, "Left out: at 0:02 the computer heard \"modotte kimasu\" (\"I'll come back\"), but wasn't sure. "
                     "Is a line spoken here, who says it, and what?"),
    ("SCEN_E", 22, 30, "Taran calls out. The computer heard \"souto!\"; we read it as 総統 \"Leader!\" (Dessler). "
                       "Then \"Taran! Ram straight into that gun port!\" Do both fit?"),
    ("SCEN_E", 46, 53, "Left out: at 0:47 the computer heard something that makes no sense (\"if you tell that fool to "
                       "ram the gun port, hurry the upper body\"). What is said here?"),
    ("SCEN_E", 59, 66, "Left out: at 1:00 the computer heard roughly \"...in contact with No. 3 turret! Cease fire!\" "
                       "(first words unclear). What is said, and is it worth a subtitle?"),
    ("SCEN_E", 121, 134, "The countdown after \"Ten seconds to Wave-Motion Gun firing!\" (9, 8, 7 ... 1) has no "
                         "subtitles. Is it a spoken count? Should we subtitle the numbers?"),
    ("SCEN_E", 172, 181, "Left out: at 2:55 the computer heard \"soutou!\" (maybe a name being shouted). Who or what "
                         "is shouted here?"),
    ("SCEN_E", 185, 193, "\"Wherever we are, we will always be together... Mamoru.\" Starsha says Mamoru's name at "
                         "the end (the computer heard \"mamoru\", which is also the word \"protect\"). Right?"),
]

# (clip, question). Battle radio: one short clip each, said in battle; no picture.
CLIPS = [
    ("E00_014", "The computer heard \"kaki kansei off\"; we read it as 火器管制 \"Fire control off! Maximum battle "
                "speed, cruise mode!\" Does that fit?"),
    ("E01_1294", "A crew member's last words when their ship is lost. The computer heard \"baka da!\"; we wrote "
                 "\"Fools!\". Does that fit?"),
    ("E01_1295", "Last words: \"Starsha!\" (the computer heard \"sutaashea\"). Is it Starsha's name?"),
    ("E01_1296", "Last words. The computer heard \"mu... munenu...\"; we wrote \"I... I regret...\" (無念). Right?"),
    ("E01_1297", "Last words. The computer heard \"shoukan wo ayamatta ga, munen\"; we read it as \"I misjudged... "
                 "What a shame!\" (指揮を誤った?). What is said?"),
    ("E01_1298", "Last words, stammered: we wrote \"L-L-L-Leader!\" (総統閣下). Right?"),
    ("E02_123", "Using the Wave-Motion Gun charger item. The computer heard only junk; we guessed \"Connect the "
                "charger!\". What is said?"),
    ("E03_065", "Enemy ship sunk. The computer heard only junk; we wrote \"Enemy ship sunk!\". What is said?"),
    ("E03_067", "All enemy fighters shot down. The computer heard only junk; we wrote \"All shot down!\". "
                "What is said?"),
    ("E03_173", "Own ship lost. The computer heard \"muneru!\" and junk; we wrote \"What a shame!\" (無念). "
                "What is said?"),
    ("E03_178", "Own ship lost: \"This is the Hagel! We can't steer!\" Is the ship name Hagel (ハーゲル)?"),
    ("E03_186", "Own ship lost. Left WITHOUT a subtitle: the computer heard only junk. Is anything said "
                "(beyond a scream)?"),
    ("E03_234", "Enemy hit by the Wave-Motion Gun. The computer heard \"ma, ma, ma...\" plus junk; we wrote "
                "\"N-n-no way!!\" (まさか). Right?"),
    ("E03_237", "Enemy hit by the Wave-Motion Gun: \"Th-the energy recoil... Waaaargh!!\" (computer: \"ko... "
                "koenerugii handou ga\"). Does \"energy recoil\" fit?"),
    ("E03_239", "Enemy hit by the Wave-Motion Gun. The computer heard \"bo... botabaa!!\"; we wrote "
                "\"Im-impossible!!\". What is said?"),
    ("E03_240", "Enemy ships fleeing the Wave-Motion Gun. The computer heard \"shoubu de kaihi wo\"; we read "
                "it as 総員回避 \"All hands, evade!\". Right?"),
    ("E03_243", "Enemy hit by the Wave-Motion Gun. Left WITHOUT a subtitle: the computer heard \"kaihei wo! muryou "
                "rain!\" (nonsense). What is said?"),
    ("E03_246", "Enemy hit by the Wave-Motion Gun. The computer heard \"a, doumo, ko, kore hodo to wa\"; we wrote "
                "\"S-so this is its power...\". Right?"),
    ("E03_247", "Enemy hit by the Wave-Motion Gun. The computer heard \"ha, hadoo! ha! hado!\"; we wrote "
                "\"W-Wave-Motion...! Wave...!\" (stammering 波動砲). Right?"),
]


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
    ja_rows = {r.split("\t")[0]: r.rstrip("\n").split("\t") for r in
               open(os.path.join(ROOT, "work", "audio", "bv_ja.tsv"), encoding="utf8")}
    en_rows = {r.split("\t")[0]: r.rstrip("\n").split("\t")[3] for r in
               open(os.path.join(ROOT, "script", "battlevoices.tsv"), encoding="utf8") if not r.startswith("#")}
    cards, cues = [], {}
    for movie in sorted({m for m, *_ in MOVIES}):
        make_mp4(movie)
        cues[movie] = {"en": [[a, b, t] for a, b, t in subs.get(movie, []) if isinstance(a, (int, float))],
                       "ja": [[a, b, t] for a, b, t in srt(os.path.join(ROOT, "work", "audio", "v3", movie + ".srt"))]}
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
<title>Yamato PS2: lines to check by ear</title>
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
<h1>Lines to check by ear</h1>
<p>The Japanese in these spots was written down by speech-to-text software, which was unsure, heard nonsense, or
we left a line out. For each item: press <b>Play this bit</b> (movies: it plays just that moment with our English
subtitles, then stops) or the play button (battle clips), then pick an answer. Write what you hear or what it
should say in the box if you like. Your answers stay in this browser while you work. When done, press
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
const KEY = "yamato-ps2-ear-review";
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
  const text = "Ear review answers\\n" + lines.join("\\n");
  try { await navigator.clipboard.writeText(text); document.getElementById("msg").textContent = "Copied - paste it into the chat."; }
  catch (e) { const w = window.open("", "_blank"); if (w) { w.document.body.innerText = text; } document.getElementById("msg").textContent = "Couldn't copy automatically: the answers opened in a new tab to copy by hand."; }
});
</script></body></html>"""


if __name__ == "__main__":
    main()
