# Agent Instructions

Read [`docs/development.md`](docs/development.md) before you change anything.
It describes the tooling, how to build and test, and the conventions for code,
commits, branches, and pull requests.

## Project Overview

Yo WoW Fonts is a static website, published on GitHub Pages, that lists Chinese
fonts for World of Warcraft with a PowerShell one-liner to install each one. It
is for players on Windows, Traditional Chinese players first, and is written in
Traditional Chinese, Simplified Chinese and English, in that order.

A command finds the game from Battle.net's install records, downloads the font
from its official source, checks its SHA-256, and copies it into the game
version's `Fonts` folder under the names of the 19 font files the game loads.
It replaces a client language's files only when the font covers that language's
characters, backs up files it replaces, and a second command removes what it
installed. The site also has a preview page where each part of the game (quest
text, chat, tooltips and so on) can get its own font, with the command for that
mix, plus a FAQ and a licenses and credits page.

## File Structure

- `engine/`: the PowerShell the commands are made of. `detect.ps1` finds the
  game, `install.ps1` installs (in parts the build picks from), `uninstall.ps1`
  removes. Each statement ends so that the build can join the lines into one.
- `data/fonts.toml`: the fonts, their names, sources, licenses and download
  URLs. `data/samples.toml`: the sample text. `data/i18n.toml`: the site's text
  and the commands' messages. `data/faq/`: the FAQ in each language.
- `src/yo_wow_fonts/`: the Python that builds the site.
  - `wow.py`: the game's font files, client languages and game versions.
  - `catalog.py`: the fonts, and the plan of downloads for a choice of fonts.
  - `engine.py`: turns the engine and a plan into a one-liner or a `.cmd` file.
  - `site.py`: renders the pages with Jinja2.
- `site/templates/`: the page templates. `site/static/`: the CSS, the
  JavaScript (`site.js` rebuilds the commands in the browser the same way
  `engine.py` does; `preview.js` runs the preview page), and the fonts.
- `tools/fonts.py`: downloads every font, records its hash and coverage, and
  makes the preview and heading fonts. `tools/build.py`: builds the site into
  `_site/`. `tools/og.py`: draws `site/static/og.jpg`, the image link previews
  show. `tools/bubbletea.py`: builds 珍奶圓體, the site's own font, for its
  GitHub release. `tools/check_sources.py`: checks the downloads are unchanged.
- `tests/`: the tests. `.github/workflows/`: the checks, the Pages deployment
  and the weekly source check.

### What Not to Touch

- Do not edit vendored code, such as Git submodules and third-party
  directories. Change it upstream and update the pinned version instead.
- Do not edit the files `tools/fonts.py` writes: `data/downloads.json`,
  `data/resolved.json`, `data/previews.json`, `site/static/preview/` and
  `site/static/fonts/display.*`, `site/static/fonts/body-*` and
  `site/static/fonts/mono.woff2`. Change its inputs and run it again.
- Keep `site/static/fonts/Goodmountain-Regular.woff2` exactly as published, with
  its license next to it: the license forbids changing the file.

## Design Rules

The agreed design rules live in `docs/design-rules.md`. Follow them, and do not
change them without asking.

## Documentation

`README.md` is the entry point. Keep it brief so that readers see at a glance
what the project is for. Besides a short description, include only what helps
with that: the project's logo, badges such as the build status, and a
screenshot if the program has a graphical interface.

Put everything else in documents under `docs/`:

- `docs/development.md`: the development environment, how to build and test,
  and the conventions to follow.
- `docs/design-rules.md`: the agreed design rules.
- `docs/fonts.md`: how the fonts are chosen and added.
- Any other subject gets a document of its own, such as `docs/wiring.md` or
  `docs/configuration.md`.

`README.md` is also the index of these documents. It holds a table with one row
per document, which links to the document and says in one line what it covers.
Update the table whenever a document is added, renamed, or removed.

End every document under `docs/` with a link back to the README:

```markdown
[Back to the README](../README.md)
```

Write the site's text in all three languages, in `data/i18n.toml` and
`data/faq/`, and keep them saying the same thing.
