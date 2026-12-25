# Duel Masters 2 - Kirifuda Shoubu Ver. (GBA) – English translation

Fan translation of the Japan-only Game Boy Advance game **Duel Masters 2 - Kirifuda Shoubu Ver.** This repository holds
the translated script and the tools that build the English ROM and the patch. It contains
no ROM; everything game-specific is read from your own copy of the Japanese ROM during the build.

Just want to play? **[Download the English patch](https://github.com/kinshi-eden/duel-masters-2-english/releases/latest/download/Duel.Masters.2.English.zip)** (zip), unpack it and apply
`Duel Masters 2 (English).ips` to your Japanese ROM (the README in the zip has the checksums, the details and all passwords).

**Italiano:** there is also an Italian version: [download the Italian patch](https://github.com/kinshi-eden/duel-masters-2-english/releases/latest/download/Duel.Masters.2.Italian.zip)
(zip) and apply `Duel Masters 2 (Italian).bps` to the same Japanese ROM (instructions in Italian: `LEGGIMI.txt` in the zip).

All versions and what changed: [Releases](https://github.com/kinshi-eden/duel-masters-2-english/releases). The same files, with screenshots, are in [`release/`](release).

Related: [Duel Masters 1](https://github.com/kinshi-eden/duel-masters-1-english), [Duel Masters 3](https://github.com/kinshi-eden/duel-masters-3-english).

## Building

You need:

- **Python 3.10+** (no extra packages; Pillow is only needed to render new banner letter shapes, see below)
- **armips** in `tools/armips/armips.exe` (https://github.com/Kingcom/armips)
- your own Japanese ROM in this folder, named `dm2.gba` or `Duel Masters 2 - Kirifuda Shoubu Ver. (Japan).gba`
  (8,388,608 bytes, CRC32 `4D6A5E1D`)

Then, from this folder (the first line is needed once: it dumps the Japanese text banks from your ROM, which are not
part of this repository):

```
python -I tools/extract.py dm2.gba script_jp
python -I tools/build.py
```

It writes `build/DM2_EN.gba` (the English ROM, 16 MB, CRC32 `AF24072C`), `build/DM2_EN.ips` (the release patch;
checked by applying it) and `build/DM2_EN.bps`. `build/DM2_EN.nogfx.gba` is the ROM before the graphics steps, for
testing a single `*_gfx.py` step.

The build runs, in order: the fonts (`build_font*.py`), `rewrap_panels.py`, `merge.py` (translation sources ->
`script_en/`), `insert.py` (text into the expanded ROM), `listfont_gfx.py --pool` and `listtype.py` (data for the
card-list names), armips with `tools/vwf.asm` (variable-width font, duel text buffers, card names drawn at run time
in the card lists, default names), then the graphics steps listed in `STEPS` in `tools/build.py`.

The English title logo of the release is a picture, `analysis/title/logo_en.png`, that is **not in this repository**
(it is built on the game's own logo). Without it, `logo_gfx.py` draws its own subtitle, so a ROM built from this
repository alone differs from the release ROM in the title logo (and in its CRC32). The "Shield Trigger activated!"
banner, `analysis/strigger/strigger_en.png`, is included.

A normal build does not touch `release/` or the checksums in the READMEs. The release files are written only on request,
with `python -I tools/build.py --release`, and only if that logo picture is there.

Banner letters (WIN!, the rival strength words) come from `tools/banner_masks.json`. A new text or size needs Pillow
and the Arial Black font once: the build stops and prints the command (`python tools/textgfx.py --mask ...`).

## Layout

| Folder | Contents |
|---|---|
| `script_jp/` | The Japanese text banks, dumped by `tools/extract.py` from your ROM (not in the repository) |
| `script_en/` | The English script that the build inserts (made by `tools/merge.py`) |
| `translation/` | Translation sources: `zz_dm3_import.txt` (text shared with the Duel Masters 3 translation) and `dm2_*.txt` |
| `tools/` | Build pipeline and analysis tools; `*_gfx.py` are the graphics steps |
| `italian/` | The files of the Italian version and its build script (see below) |
| `release/` | The patch, its README and screenshots |

## Notes

- Card names and rules text follow the official English Duel Masters cards and the Duel Masters 3 translation.
- Every password has an English word typed on the ABC tab (list in `release/README.txt`); the original Japanese
  passwords still work and share the reward and the used flag. Names can be typed on the ABC tab.
- This is a non-commercial fan project, not affiliated with Takara Tomy, Shogakukan or Wizards of the Coast.
  Please don't share ROMs or patched ROMs.

## Italian version

`italian/` holds only the files that differ from the English version: the Italian text
(`italian/translation/zzz_italian.txt`, applied after the English sources) and Italian copies of the tools that draw
words into the graphics. With everything from "Building" in place, run from the repository root:

```
python italian/build_italian.py
```

It copies the repository to `build/italian/`, puts the Italian files over it and builds there. The result is
`build/italian/build/DM2_IT.gba` and its patches. The release ROM has CRC32 `09DFE889`; as in the English build, a ROM built
from this repository alone differs from it in the title logo.

A change to an English tool that also exists in `italian/tools/` has to be made there too. Card, race, character, deck
and set names stay in English. The translation was only partly checked in an emulator and has not been
proofread by a native speaker yet, so corrections are welcome.

## Licence

The tools and the translation text in this repository are under the MIT licence (see `LICENSE`). That does not cover
the games themselves or anything derived from them.
