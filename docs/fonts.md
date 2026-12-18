# Fonts

## The Game's Font Files

Every World of Warcraft version loads the same 19 font files from its `Fonts`
folder, and each client language uses its own (see `src/yo_wow_fonts/wow.py`):

| Group   | Client language                     | Files                                                |
| ------- | ----------------------------------- | ---------------------------------------------------- |
| `tc`    | Traditional Chinese                 | `blei00d`, `bKAI00M`, `arheiuhk_bd`, `bHEI00M`, `bHEI01B` |
| `sc`    | Simplified Chinese                  | `ARKai_T`, `ARKai_C`, `ARHei`                         |
| `ko`    | Korean                              | `2002`, `2002B`, `K_Damage`, `K_Pagetext`             |
| `latin` | English and the other Latin clients | `FRIZQT__`, `MORPHEUS`, `skurri`                      |
| `cyr`   | Russian, and chat for both          | `FRIZQT___CYR`, `MORPHEUS_CYR`, `SKURRI_CYR`, `ARIALN` |

The game draws a string with one file and doesn't borrow missing characters from
another, so a file may only be replaced by a font that covers its group.
`tools/fonts.py` checks this for every font file:

- `tc`: all Big5 level 1 characters and the common Chinese punctuation.
- `sc`: all GB 2312 level 1 characters and the common Chinese punctuation.
- `ko`: the 2,350 Hangul syllables of KS X 1001.
- `latin`: Latin-1's letters; `cyr`: those and the Russian alphabet.

A group a font doesn't cover keeps the game's own files, and the site says so.
A font that covers Big5 level 1 but not most of Big5 gets a note that rare
characters show as boxes.

Which file each part of the game uses, per client language, comes from the
game's interface code (Gethe/wow-ui-source) and decides the parts on the
preview page: `SLOTS`, `SLOT_OF` and `PREVIEW_FILE` in `wow.py`.

## 珍奶圓體, the Site's Own Font

珍奶圓體 (Bubble Tea Rounded) is jf open 粉圓 with the characters it lacks
(Simplified Chinese, rare Traditional Chinese and Korean) filled in from
資源圓體 Medium. `tools/bubbletea.py` builds it into `.cache/build/` with its
`OFL.txt` and the Apache License its Kosugi Maru parts come under. It is
published as a release of this repository, such as `bubble-tea-rounded-v1.000`,
which `data/fonts.toml` and the body font in `tools/fonts.py` download from. To
update it, raise `VERSION` in the script, build it, publish a new release with
the three files, and point both at the new release.

## Adding or Updating a Font

1. Add the family to `data/fonts.toml`, or change its URLs. Pin each URL to a
   release, tag or commit, prefer a single font file to an archive, and list
   for each file the groups it is meant for (see the comment at the top of the
   file). Nowar packs (`pack = true`) already have a file per game font name.
2. Run `uv run --group fonts python tools/fonts.py`. It downloads the fonts,
   records their hashes and sizes, works out which files each weight replaces,
   and makes the preview fonts. Check its summary: each line lists the game
   files that keep the game's font.
3. Run `uv run pytest` and `uv run python tools/build.py`, look at the font in
   the built site, and commit `data/` and `site/static/` together.

Single-face fonts only: the game reads only the first face of a collection
(`.ttc`), and a variable font only at its default weight, so `tools/fonts.py`
refuses both.

[Back to the README](../README.md)
