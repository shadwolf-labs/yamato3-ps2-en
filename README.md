# Uchuu Senkan Yamato: Nijuu Ginga no Houkai (PlayStation 2) — English Translation

An English fan translation of *Uchuu Senkan Yamato: Nijuu Ginga no Houkai* (宇宙戦艦ヤマト 二重銀河の崩壊,
"Space Battleship Yamato: Collapse of the Double Galaxies", Bandai / BEC, 2005, SLPS-25164) for the Sony
PlayStation 2, by **shadwolf-labs**. The third game of the PS2 trilogy: an original story that ends the Dark
Nebula Empire arc begun in *Ankoku Seidan Teikoku no Gyakushuu*.

**Current version: 1.4** (13 December 2026). Download it from [Releases](../../releases/latest).

## Screenshots

![Title screen](screenshots/title.png)
![In-game dialogue](screenshots/dialogue.png)
![A scene caption](screenshots/caption.png)
![A movie with English subtitles](screenshots/movie_subtitles.png)

## Translated

- All story dialogue in all 11 chapters, and the dialogue history screen
- Menus, battle and system text: fleet organization, battle menus and help lines, comm reports, ground combat,
  mission briefings, save/load and carry-over screens, the extras
- Pictures with Japanese text, redrawn in English: the title screen ("Collapse of the Double Galaxies"), scene
  captions and character introductions, chapter recap pages, reinforcement cards, training manual pages,
  ground-combat help pages and floor maps, "To be continued", Game Over screens
- English subtitles for every voiced story movie, the battle radio voices, the title screen's narration and the
  cast messages in Extras > Voices (songs are not subtitled)
- English staff credits over the opening movie and the ending rolls of both endings
- "Translation by shadwolf-labs" on the title screen

Names follow the Japanese original (Kodai, Sada, Sasha, the Holy Leader ...); Dessler and the "Cosmo DNA" follow
the Star Blazers dub. The same choices as the shadwolf-labs translations of the first two PS2 games.

## Patching

The patch applies to the Redump image of the game:

| Your copy (Redump) | Patch |
|---|---|
| `Uchuu Senkan Yamato - Nijuu Ginga no Houkai (Japan).iso` | `Uchuu.Senkan.Yamato.-.Nijuu.Ginga.no.Houkai.Japan.English.v1.4.xdelta` |

Apply it with [Delta Patcher](https://github.com/marco-calautti/DeltaPatcher) or another xdelta patcher. The
patch refuses a file that is not the right image.

Checksums of the `.iso` before patching (Redump):

| Size | CRC32 | MD5 | SHA-1 |
|---|---|---|---|
| 4,698,734,592 | 9D34D0EF | 3d78f403bdaaea0fc16fbcdfd5670392 | 6fdf46f2b946f215274862a6f512144b387aa8af |

After patching: see the release's `README.txt` for the checksums of the patched `.iso`.

The patched game is meant to run on a real PlayStation 2 (burned disc or the usual loaders); it was tested in
PCSX2.

## Known limitations

- Some Japanese is left on purpose, as in the earlier games: the 宇宙戦艦ヤマト logo, the copyright line, drawn
  sound effects, and signs painted into the 3D scenery.

Reports are welcome in [Issues](../../issues).

## Building from source

The tools in [`tools/`](tools/) rebuild the translation from your own copy of the game (Python 3, Pillow,
numpy). No game data is included in this repository. Put the Redump `.iso` in the project folder, extract the
disc files to `work/disc` (`tools/ps2/disc_extract.py`), then `python -X utf8 tools/release.py VERSION` builds
the translated disc and makes the patch in `work/release/`. [`NOTES.md`](NOTES.md) lists this game's formats and addresses.

## Credits

Translation and hacking: shadwolf-labs.
Fonts: DejaVu (see `tools/from_ps1/fonts/LICENSE_DEJAVU`).
*Uchuu Senkan Yamato* © Tohokushinsha / Bandai Visual / Bandai 2005. This is an unofficial fan project, not
affiliated with the rights holders. Please own the original game.

## Version history

- **1.4** (2026-12-13): the narration over the title screen and the eleven cast messages in Extras > Voices,
  spoken with no text in the original, now have English subtitles at the top of the screen; more dialogue-log
  rows use the exact wording of their scene lines.
- **1.3** (2026-12-12): the title screen shows "SPACE BATTLESHIP YAMATO" in English above the logo, as
  in games 1 and 2; seven more battle radio lines get subtitles ("Begin flight!", "Stop!", mine warnings).
- **1.2** (2026-12-12): the last Japanese battle-menu lines are translated: the fighter and fleet
  formation lists, Resupply / Recall, the Wave-Motion Gun formation warning and the unit 3-5 labels. Short
  battle labels keep their spaces (Comm Report: 'Unit 1 Flagship "Yamato"').
- **1.1** (2026-12-06): ten spoken lines in the final ending movie (around 2:19 and 5:30-5:58) that had no
  subtitle now have one.
- **1.0** (2026-12-06): first release.
