# Translation brief (story text) - for helpers and for reference

Game: *Uchuu Senkan Yamato: Nijuu Ginga no Houkai* ("Collapse of the Double Galaxies", PS2, 2005), third of the PS2
trilogy. An original story that continues game 2 (*Be Forever Yamato*): the Yamato has crossed the dark nebula
and found the White Galaxy beside it (a "double galaxy"), seeking the Dark Nebula Empire's true home and its
Holy Leader; Sasha (Mio) is aboard; Sada, a commander nicknamed "the Witch", and Commodore Sargrass oppose
them. Game 2's translation (../Game 2/script/en/*.json, read only) is the approved model for style and wording.
Work folder: this project (`C:\Users\Tim\Downloads\claude\Yamato PS2\Game 3`).

**Only write your own `script\en\<chapter>.json` file(s).** No git, no emulators, no disc builds, don't edit
tools or other files, and don't touch ../Game 1 or ../Game 2.

## What to translate
- List the messages still to do: `python -X utf8 -I tools\todo.py c02` (KEY, TAB, Japanese; " / " = a line
  break in the Japanese, which you don't need to keep).
- Read them in scene order with speakers: `python -X utf8 -I tools\scene_text.py c02` (KEY, [speaker] when
  known, Japanese, English if already done). Lines marked "= KEY" belong to another file: skip them.
  The speaker comes from the scene script; when it is missing, work it out from the context.
- Speaker-name messages ("古代：") are mostly already translated (script/en/game2.json): don't redo them.

## Output format
`script\en\<chapter>.json`, UTF-8, a JSON object: `"_scene": "one-line summary of the chapter"`, then
`"KEY": "English"` for every key that todo.py lists for your chapter. If the file exists already, keep its
entries and add yours. Escape `"` inside strings as `\"`. Lines wrap by themselves: don't add `\n`.

## Fit (checked by `python -X utf8 -I tools\fit.py script\en\c02.json`; run it and fix every problem)
- The dialogue box shows at most **5 lines** of about 38-42 letters (after the speaker's name on line 1).
  Rephrase rather than overflow. Most lines are far shorter: keep the English about as long as the Japanese.
- Only plain ASCII: A-Z a-z 0-9 space . , ' " ! ? - : ; ( ) & % / * + = and so on. No curly quotes, no em
  dash, no ellipsis character (write "..."), no accents. Game button icons such as {Circle} {Cross}
  {Triangle} {Square} {L} {R} may be kept where the Japanese has them.

## Style (as games 1 and 2)
- ‼ = "!!", ⁉ = "!?", …… / … = "...", ── / 一一 = "--" or rephrase; 『X』 ship names = italics are impossible:
  write the name plainly (the Yamato). Keep stammers and trailing dots where they carry tone.
- Natural, concise, period-appropriate English; keep each character's voice: Kodai earnest and commanding,
  Shima steady, Sado gruff ("*hic*"), Sanada calm and technical, Mamoru Kodai composed, Sasha/Mio youthful
  and gentle, the Holy Leader cold and lordly, Sada silky and scheming, enemy officers stiff and formal.
- **Analyzer's lines (and anything the game writes in katakana for a robot or computer) in ALL CAPS.**
- No anime dub exists for this story: translate the Japanese faithfully.
- Forms of address follow the Japanese: -さん = "Mr." (Mr. Sanada); -君 = plain name; 先生 for Sado =
  "Dr. Sado"; 艦長 = "Captain"; 兄さん = "brother"; 総統 = "Leader"; 閣下 = "Your Excellency" (聖総統閣下 =
  "Your Holiness" when addressed, "His Holiness" otherwise); 司令 = "Commander"; 長官 = "Commander" (EDF);
  准将 = "Commodore"; おじさま (Sasha to Kodai/Sanada) = "Uncle" / "Uncle Shiro".
- Units: numbers in figures ("400,000 light-years"); 第一艦橋 "First Bridge".

## Names and terms
Use docs\GLOSSARY.md (games 1 and 2's names; game 3's new ones are added as they are met). Main ones: Susumu
Kodai, Yuki Mori, Shima, Sanada, Tokugawa, Aihara, Nambu, Ota, Dr. Sado, Analyzer, Yamazaki, Mamoru Kodai,
Sasha, Mio, Starsha; enemy: the Dark Nebula Empire, the Holy Leader (Holy Leader Scaldart), Sada, Commodore
Sargrass, Commodore Grotas (dead), Gorba (fortress), Dezarium. Terms: the White Galaxy (白色銀河), the double
galaxy (二重銀河), the dark nebula (暗黒星雲), the imperial planet (帝星), heavy nucleon bomb, Wave-Motion Gun,
Wave-Motion Engine, warp, Cosmo Tiger, the EDF.
A name not in the glossary: romanize simply from the katakana, and list it in your report.

## When done
Run fit.py until it reports 0 problems, and `tools\todo.py <chapter>` until it lists nothing for your
chapters. Report briefly: messages translated, new names you had to romanize, any lines you were unsure of
(key, Japanese, your choice), anything odd in the Japanese (a misread kanji in the dump is possible; guess
from context and mention it).
