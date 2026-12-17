"""Build the website into _site/.

    uv run python tools/build.py

It fails if the display, title or body fonts lack a character the pages need; run tools/fonts.py then.
"""

import pathlib
import sys

from yo_wow_fonts import site

ROOT = pathlib.Path(__file__).resolve().parent.parent


def main() -> None:
    chars = site.build(ROOT / "_site")
    fonts = ROOT / "site" / "static" / "fonts"
    have = set((fonts / "display.txt").read_text(encoding="utf-8"))
    title = set((fonts / "title.txt").read_text(encoding="utf-8"))
    names = {c for lang in site.LANGS for c in site.strings(lang)["site_name"]}
    missing = sorted((set(chars) - have) | (names - title - have) - {" ", "\n"})
    for folder, text in site.body_text(ROOT / "_site").items():
        missing += sorted(set(text) - set((fonts / f"body-{folder}.txt").read_text(encoding="utf-8")))
    if missing:
        sys.exit(
            f"the site's fonts lack {''.join(missing)!r}: run uv run --group fonts python tools/fonts.py --skip-previews"
        )
    print(f"built {ROOT / '_site'}")


if __name__ == "__main__":
    main()
