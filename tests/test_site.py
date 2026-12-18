import json
import pathlib
import re

import pytest

from yo_wow_fonts import site


@pytest.fixture(scope="module")
def built(tmp_path_factory: pytest.TempPathFactory) -> tuple[pathlib.Path, str]:
    out = tmp_path_factory.mktemp("site")
    return out, site.build(out)


def pages(out: pathlib.Path) -> list[pathlib.Path]:
    return sorted(out.rglob("*.html"))


def test_every_language_has_every_page(built) -> None:
    out, _ = built
    for folder in site.LANGS.values():
        for path in site.PAGES.values():
            assert (out / folder / path / "index.html").exists()


def test_local_links_and_anchors_resolve(built) -> None:
    out, _ = built
    for page in pages(out):
        html = page.read_text(encoding="utf-8")
        ids = re.findall(r' id="([^"]+)"', html)
        assert len(ids) == len(set(ids)), page
        for link in re.findall(r' (?:href|src)="([^"]+)"', html):
            if link.startswith(("http", "mailto:")):
                continue
            path, _, anchor = link.partition("#")
            path = path.partition("?")[0]
            target = (page.parent / path).resolve() if path else page
            if target.is_dir():
                target = target / "index.html"
            assert target.exists(), (page, link)
            if anchor and target == page:
                assert anchor in ids, (page, anchor)


def test_display_font_covers_the_headings(built) -> None:
    _, chars = built
    have = set((site.SITE / "static" / "fonts" / "display.txt").read_text(encoding="utf-8"))
    assert not set(chars) - have - {" ", "\n"}


def test_page_data_parses(built) -> None:
    out, _ = built
    html = (out / "zh-tw" / "preview" / "index.html").read_text(encoding="utf-8")
    data = json.loads(re.search(r'<script id="yo-data" type="application/json">(.*?)</script>', html, re.S).group(1))
    assert set(data["heads"]) == {"retail", "classic", "forever"}
    assert set(data["bodies"]) == {"", "zip", "7z", "7z zip", "uninstall"}


def test_the_uninstall_command_is_on_every_font_page(built) -> None:
    out, _ = built
    for folder in site.LANGS.values():
        assert 'data-kind="uninstall"' in (out / folder / "index.html").read_text(encoding="utf-8")


def test_every_page_has_a_link_preview(built) -> None:
    out, _ = built
    assert (site.SITE / "static" / "og.jpg").exists()
    for page in pages(out):
        html = page.read_text(encoding="utf-8")
        assert f'<meta property="og:image" content="{site.SITE_URL}static/og.jpg?v=' in html, page
        assert '<meta name="twitter:card" content="summary_large_image">' in html, page
