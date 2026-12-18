"""Download every font in data/fonts.toml, check which game files each may replace, and make the
site's preview fonts.

Run it after changing data/fonts.toml or data/samples.toml:

    uv run --group fonts python tools/fonts.py

With --skip-previews it leaves the preview fonts as they are, for a change that touches only the
coverage figures or the site's headings.

It writes data/downloads.json (each download's SHA-256 and size), data/resolved.json (the file
that replaces each game font file, per family and weight, and how much of each client's characters
it covers), data/previews.json and the preview fonts in site/static/preview/, and the site's own
heading and body fonts in site/static/fonts/. Downloads are kept in
.cache/ so a second run only fetches what changed.
"""

import concurrent.futures
import hashlib
import json
import logging
import pathlib
import shutil
import subprocess
import sys
import tomllib
import urllib.parse
import urllib.request
import zipfile

from fontTools import subset
from fontTools.pens.cu2quPen import Cu2QuPen
from fontTools.pens.ttGlyphPen import TTGlyphPen
from fontTools.ttLib import TTFont, newTable

ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "src"))
from yo_wow_fonts import wow  # noqa: E402

CACHE = ROOT / ".cache"
PREVIEW_DIR = ROOT / "site" / "static" / "preview"
DISPLAY_URL = (
    "https://raw.githubusercontent.com/wordshub/free-font/8de624069342f03a78e83e81636126e37c9c7ac9/assets/font/"
    "%E4%B8%AD%E6%96%87/%E7%8E%8B%E6%B1%89%E5%AE%97%E5%AD%97%E4%BD%93%E7%B3%BB%E5%88%97/"
    "%E7%8E%8B%E6%BC%A2%E5%AE%97%E4%B8%AD%E9%9A%B8%E6%9B%B8%E7%B9%81.ttf"
)
HEADING_URL = (
    "https://raw.githubusercontent.com/google/fonts/78305a4ac01b4cf6b1ebb78624c3d557c7219924/ofl/germaniaone/"
    "GermaniaOne-Regular.ttf"
)
BODY_URL = "https://github.com/johannjahng/chinese-font-boba-tea/releases/download/v1.001/BobaTea-Regular.ttf"
MONO_URL = (
    "https://raw.githubusercontent.com/githubnext/monaspace/v1.400/fonts/Web%20Fonts/Static%20Web%20Fonts/"
    "Monaspace%20Krypton/MonaspaceKrypton-Regular.woff2"
)
TAR = pathlib.Path(r"C:\Windows\System32\tar.exe") if sys.platform == "win32" else pathlib.Path("bsdtar")


def codes(codec: str, rows: range, cells: list[int]) -> set[int]:
    out = set()
    for b1 in rows:
        for b2 in cells:
            try:
                c = bytes([b1, b2]).decode(codec)
            except UnicodeDecodeError:
                continue
            if len(c) == 1 and ord(c) > 0x2E7F:
                out.add(ord(c))
    return out


BIG5_CELLS = list(range(0x40, 0x7F)) + list(range(0xA1, 0xFF))
BIG5_1 = {c for c in codes("big5", range(0xA4, 0xC7), BIG5_CELLS) if 0x4E00 <= c <= 0x9FFF}
BIG5_ALL = BIG5_1 | {c for c in codes("big5", range(0xC9, 0xFA), BIG5_CELLS) if 0x4E00 <= c <= 0x9FFF}
GB_1 = codes("gb2312", range(0xB0, 0xD8), list(range(0xA1, 0xFF)))
GB_ALL = GB_1 | codes("gb2312", range(0xD8, 0xF8), list(range(0xA1, 0xFF)))
HANGUL = {c for c in codes("euc_kr", range(0xB0, 0xC9), list(range(0xA1, 0xFF))) if 0xAC00 <= c <= 0xD7A3}
ASCII = set(range(0x20, 0x7F))
LATIN1 = set(range(0xC0, 0x100)) - {0xD7, 0xF7}
CYRILLIC = set(range(0x410, 0x450)) | {0x401, 0x451}
# Hiragana and katakana, without the rarely used small ka and ke (U+3095, U+3096).
KANA = set(range(0x3041, 0x3095)) | set(range(0x30A1, 0x30FB)) | {0x30FC}
PUNCT = {ord(c) for c in "，。、：；！？「」（）《》…"}


def share(have: set[int], need: set[int]) -> float:
    return round(len(have & need) / len(need), 4)


def metrics(cmap: set[int]) -> dict[str, float]:
    return {
        "big5_1": share(cmap, BIG5_1),
        "big5": share(cmap, BIG5_ALL),
        "gb_1": share(cmap, GB_1),
        "gb": share(cmap, GB_ALL),
        "hangul": share(cmap, HANGUL),
        "ascii": share(cmap, ASCII),
        "latin1": share(cmap, LATIN1),
        "cyrillic": share(cmap, CYRILLIC),
        "kana": share(cmap, KANA),
        "punct": share(cmap, PUNCT),
    }


def covers(group: str, m: dict[str, float]) -> bool:
    if m["ascii"] < 0.99:
        return False
    match group:
        case "tc":
            return m["big5_1"] >= 0.98 and m["punct"] == 1
        case "sc":
            return m["gb_1"] >= 0.98 and m["punct"] == 1
        case "ko":
            return m["hangul"] >= 0.99
        case "latin":
            return m["latin1"] >= 0.95
        case "cyr":
            return m["latin1"] >= 0.95 and m["cyrillic"] == 1
    raise ValueError(group)


def file_name(url: str, given: str | None) -> str:
    return given or urllib.parse.unquote(urllib.parse.urlparse(url).path.rsplit("/", 1)[-1])


def fetch(url: str, name: str) -> pathlib.Path:
    folder = CACHE / "downloads" / hashlib.sha1(url.encode()).hexdigest()[:16]
    path = folder / name
    if path.exists():
        return path
    folder.mkdir(parents=True, exist_ok=True)
    part = path.with_suffix(path.suffix + ".part")
    request = urllib.request.Request(url, headers={"User-Agent": "yo-wow-fonts"})
    with urllib.request.urlopen(request) as response, part.open("wb") as out:
        shutil.copyfileobj(response, out, 1 << 20)
    part.replace(path)
    print(f"downloaded {name}", flush=True)
    return path


def unpack(archive: pathlib.Path, url: str, members: list[str]) -> dict[str, pathlib.Path]:
    folder = CACHE / "files" / hashlib.sha1(url.encode()).hexdigest()[:16]
    missing = [m for m in members if not (folder / m).exists()]
    if missing:
        folder.mkdir(parents=True, exist_ok=True)
        if archive.suffix == ".zip":
            with zipfile.ZipFile(archive) as z:
                for m in missing:
                    z.extract(m, folder)
        else:
            subprocess.run([str(TAR), "-xf", str(archive), "-C", str(folder), *missing], check=True)
    return {m: folder / m for m in members}


def font_cmap(path: pathlib.Path) -> set[int]:
    with path.open("rb") as f:
        if f.read(4) == b"ttcf":
            raise SystemExit(f"{path.name} is a font collection; pick a single font")
    font = TTFont(path, lazy=True)
    if "fvar" in font:
        raise SystemExit(f"{path.name} is a variable font; pick a static instance")
    return set(font.getBestCmap())


def texts(samples: dict, lang: str) -> str:
    out = [samples["card"][lang], samples["card"]["digits"]]
    for value in samples[lang].values():
        if isinstance(value, str):
            out.append(value)
        else:
            out.extend(v if isinstance(v, str) else v[1] for v in value)
    return "".join(out)


def preview_targets() -> dict[str, str]:
    """The game files the site draws previews with, and the client language of their text."""
    out = {"blei00d": "zhTW", "ARKai_T": "zhCN", "FRIZQT__": "enUS"}
    for lang, files in wow.PREVIEW_FILE.items():
        for target in files.values():
            out[target] = lang
    return out


def to_truetype(font: TTFont) -> None:
    """Redraw CFF outlines as TrueType ones. A CFF subset can keep most of the original's size (a
    few CID-keyed Nowar fonts stay over 500 KiB), and TrueType carries no PostScript names."""
    order = font.getGlyphOrder()
    glyph_set = font.getGlyphSet()
    glyf = newTable("glyf")
    glyf.glyphOrder = order
    glyf.glyphs = {}
    for name in order:
        pen = TTGlyphPen(glyph_set)
        glyph_set[name].draw(Cu2QuPen(pen, 1.0, reverse_direction=True))
        glyf.glyphs[name] = pen.glyph()
    font["loca"] = newTable("loca")
    font["glyf"] = glyf
    del font["CFF "]
    if "VORG" in font:
        del font["VORG"]
    for name in order:
        g = glyf.glyphs[name]
        if g.numberOfContours:
            g.recalcBounds(glyf)
        width, _ = font["hmtx"][name]
        font["hmtx"][name] = (width, g.xMin if g.numberOfContours else 0)
    maxp = newTable("maxp")
    maxp.tableVersion = 0x00010000
    for attr in (
        "maxTwilightPoints",
        "maxStorage",
        "maxFunctionDefs",
        "maxInstructionDefs",
        "maxStackElements",
        "maxSizeOfInstructions",
        "maxComponentElements",
    ):
        setattr(maxp, attr, 0)
    maxp.maxZones = 1
    maxp.numGlyphs = len(order)
    font["maxp"] = maxp
    maxp.recalc(font)
    font["post"].formatType = 3.0
    font.sfntVersion = "\x00\x01\x00\x00"


def make_preview(
    src: pathlib.Path, chars: str, key: str, info: str, out: pathlib.Path | None = None, family: str = ""
) -> str:
    out = out or PREVIEW_DIR / f"{key}.woff2"
    options = subset.Options()
    options.flavor = "woff2"
    options.name_IDs = ["*"]
    options.name_languages = ["*"]
    options.notdef_outline = True
    options.hinting = False
    font = subset.load_font(str(src), options)
    subsetter = subset.Subsetter(options)
    subsetter.populate(text=chars)
    subsetter.subset(font)
    if "CFF " in font:
        to_truetype(font)
    # A subset is a modified font: it must not keep the original's names (OFL reserved names, IPA).
    family = family or f"YoPreview {key}"
    name = font["name"]
    for rec in list(name.names):
        if rec.nameID in (1, 3, 4, 6, 16, 17, 18, 21, 22, 25):
            name.removeNames(nameID=rec.nameID)
    name.setName(family, 1, 3, 1, 0x409)
    name.setName("Regular", 2, 3, 1, 0x409)
    name.setName(family, 4, 3, 1, 0x409)
    name.setName(family.replace(" ", "-"), 6, 3, 1, 0x409)
    name.setName(info, 10, 3, 1, 0x409)
    font.save(str(out))
    return out.name


def main() -> None:
    logging.getLogger("fontTools").setLevel(logging.ERROR)
    catalog = tomllib.loads((ROOT / "data" / "fonts.toml").read_text(encoding="utf-8"))
    samples = tomllib.loads((ROOT / "data" / "samples.toml").read_text(encoding="utf-8"))
    files = [f for fam in catalog["family"] for w in fam["weight"] for f in w["files"]]
    urls = {f["url"]: file_name(f["url"], f.get("name")) for f in files}

    with concurrent.futures.ThreadPoolExecutor(4) as pool:
        paths = dict(zip(urls, pool.map(lambda u: fetch(u, urls[u]), urls)))
    downloads = {}
    for url, path in paths.items():
        digest = hashlib.sha256(path.read_bytes()).hexdigest().upper()
        downloads[url] = {"name": urls[url], "size": path.stat().st_size, "sha256": digest}

    members: dict[str, set[str]] = {}
    for f in files:
        if "member" in f:
            names = [f["member"].format(name=t) for t in wow.TARGETS] if f.get("pack") else [f["member"]]
            members.setdefault(f["url"], set()).update(names)
    unpacked = {url: unpack(paths[url], url, sorted(m)) for url, m in members.items()}

    def local(url: str, member: str) -> pathlib.Path:
        return unpacked[url][member] if member else paths[url]

    cmaps: dict[tuple[str, str], set[int]] = {}

    def cmap_of(url: str, member: str) -> set[int]:
        if (url, member) not in cmaps:
            cmaps[(url, member)] = font_cmap(local(url, member))
        return cmaps[(url, member)]

    lang_chars = {lang: texts(samples, lang) for lang in ("zhTW", "zhCN", "enUS")}
    ascii_chars = "".join(map(chr, sorted(ASCII)))
    skip_previews = "--skip-previews" in sys.argv[1:]
    PREVIEW_DIR.mkdir(parents=True, exist_ok=True)
    if not skip_previews:
        for old in PREVIEW_DIR.glob("*.woff2"):
            old.unlink()

    resolved: dict = {}
    previews: dict = {}
    made: dict[tuple[str, str, str], str] = {}
    for fam in catalog["family"]:
        for weight in fam["weight"]:
            targets: dict[str, list[str]] = {}
            coverage: dict[str, dict[str, float]] = {}
            for target in wow.TARGETS:
                group = wow.GROUP_OF[target]
                for f in weight["files"]:
                    if f.get("pack"):
                        member = f["member"].format(name=target)
                    elif group in f["for"]:
                        member = f.get("member", "")
                    else:
                        continue
                    m = metrics(cmap_of(f["url"], member))
                    coverage.setdefault(group, m)
                    if covers(group, m):
                        targets[target] = [f["url"], member]
                        coverage[group] = m
                        break
            missing = [t for t in wow.TARGETS if t not in targets]
            resolved.setdefault(fam["id"], {})[weight["name"]] = {
                "targets": targets,
                "coverage": coverage,
                "missing": missing,
            }

            # Preview fonts: one per distinct source file, holding the text of every client
            # language the preview draws with it.
            need: dict[tuple[str, str], set[str]] = {}
            for target, lang in preview_targets().items():
                if target in targets and not skip_previews:
                    need.setdefault(tuple(targets[target]), set()).add(lang)
            for (url, member), langs in need.items():
                chars = (
                    ascii_chars + "".join(lang_chars[lang] for lang in sorted(langs)) + "".join(fam["name"].values())
                )
                key_src = f"{url}|{member}|{''.join(sorted(langs))}"
                if key_src not in made:
                    key = f"{fam['id']}-{weight['name'].lower()}-{len(made):03d}"
                    info = f"Preview subset of {pathlib.PurePosixPath(member or downloads[url]['name']).name} from {fam['source']}, renamed as its license asks."
                    made[key_src] = make_preview(local(url, member), chars, key, info)
                for target, lang in preview_targets().items():
                    if targets.get(target) == [url, member]:
                        previews.setdefault(fam["id"], {}).setdefault(weight["name"], {})[target] = made[key_src]
            print(
                f"{fam['id']} {weight['name']}: {len(targets)} files, default: {' '.join(missing) or '-'}", flush=True
            )

    dump = lambda name, data: (ROOT / "data" / name).write_text(
        json.dumps(data, ensure_ascii=False, indent=1) + "\n", encoding="utf-8"
    )
    dump("downloads.json", downloads)
    dump("resolved.json", resolved)
    if not skip_previews:
        dump("previews.json", previews)
        size = sum(p.stat().st_size for p in PREVIEW_DIR.glob("*.woff2"))
        print(f"{len(made)} preview fonts, {size // 1024} KiB")

    # The display font for the site's headings, name and tagline: 王漢宗中隸書繁, with the characters
    # the pages put in elements of the class "display". English letters and digits come first from
    # Germania One in headings and Goodmountain in the site's name, its tagline and the page links, and
    # Simplified characters it lacks from the system's clerical script, in the CSS.
    from yo_wow_fonts import site

    chars = site.build(CACHE / "site") + ascii_chars
    fonts_dir = ROOT / "site" / "static" / "fonts"
    src = fetch(DISPLAY_URL, "WangHanZongZhongLiShuFan.ttf")
    cmap = font_cmap(src)
    have = "".join(c for c in sorted(set(chars)) if ord(c) in cmap)
    make_preview(
        src,
        have,
        "display",
        f"Subset of {src.name} from {DISPLAY_URL}, made by tools/fonts.py and renamed. GNU GPL 2 or later.",
        fonts_dir / "display.woff2",
        "YoDisplay",
    )
    (fonts_dir / "display.txt").write_text("".join(sorted(set(chars))) + "\n", encoding="utf-8")
    lacks = "".join(sorted(set(chars) - set(have)))
    print(f"display font: {len(have)} characters, lacks {lacks or '-'}")

    # The heading font: Germania One, with the headings' Latin letters, digits and punctuation;
    # Chinese in them falls back to the display font, in the CSS.
    src = fetch(HEADING_URL, "GermaniaOne-Regular.ttf")
    make_preview(
        src,
        chars,
        "heading",
        f"Subset of {src.name} from {HEADING_URL}, made by tools/fonts.py and renamed as its license asks.",
        fonts_dir / "heading.woff2",
        "YoHeading",
    )
    print(f"heading font: {(fonts_dir / 'heading.woff2').stat().st_size // 1024} KiB")

    # The monospace font for commands and code: Monaspace Krypton, with Latin letters, digits and
    # punctuation. Chinese in the commands falls back to the page's body font, in the CSS.
    src = fetch(MONO_URL, "MonaspaceKrypton-Regular.woff2")
    mono = ascii_chars + "".join(map(chr, range(0xA0, 0x100))) + "".join(map(chr, range(0x2010, 0x2060))) + "←↑→↓"
    make_preview(
        src,
        mono,
        "mono",
        f"Subset of {src.name} from {MONO_URL}, made by tools/fonts.py and renamed as its license asks.",
        fonts_dir / "mono.woff2",
        "YoMono",
    )
    print(f"mono font: {(fonts_dir / 'mono.woff2').stat().st_size // 1024} KiB")

    # The body font: 珍奶圓體 (jf open huninn filled in from Resource Han Rounded, from its own
    # repository, chinese-font-boba-tea), one subset per language with every character of its pages.
    src = fetch(BODY_URL, "BobaTea-Regular.ttf")
    body_has = {chr(c) for c in font_cmap(src)}
    for folder, text in site.body_text(CACHE / "site").items():
        make_preview(
            src,
            text + ascii_chars,
            f"body-{folder}",
            f"Subset of jf-openhuninn-2.1 from {BODY_URL}, renamed as its license asks.",
            fonts_dir / f"body-{folder}.woff2",
            f"YoBody {folder}",
        )
        (fonts_dir / f"body-{folder}.txt").write_text(text, encoding="utf-8")
        lacks = "".join(c for c in text if ord(c) > 0x2E7F and c not in body_has)
        size = (fonts_dir / f"body-{folder}.woff2").stat().st_size // 1024
        print(f"body font {folder}: {size} KiB, lacks {len(lacks)}: {lacks}")


if __name__ == "__main__":
    main()
