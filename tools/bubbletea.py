"""Build 珍奶圓體 (Bubble Tea Rounded): jf open 粉圓 with the characters it lacks from 資源圓體.

    uv run --group fonts python tools/bubbletea.py

jf open 粉圓 (the tapioca pearls) is made for Taiwan and lacks most Simplified Chinese characters,
rare Traditional ones and Korean. This takes every glyph 粉圓 has, and fills the rest of the CJK
ideographs, Hangul and symbols from 資源圓體 (Resource Han Rounded, the milk tea) in its Medium
weight, whose strokes come closest to 粉圓 Regular: its Taiwan font first, then its mainland China
font for Simplified characters, then its Korean font for Hangul. The filled glyphs are scaled to
粉圓's units per em and moved to line up with its ideographs.

Both fonts are under the SIL Open Font License 1.1, so the result is too, under a name that neither
reserves. It writes .cache/build/BubbleTeaRounded-Regular.ttf and its OFL.txt; publish them as a
release of this repository, then point data/fonts.toml at the release.
"""

import pathlib
import statistics
import subprocess
import sys

from fontTools.pens.recordingPen import DecomposingRecordingPen
from fontTools.pens.transformPen import TransformPen
from fontTools.pens.ttGlyphPen import TTGlyphPen
from fontTools.ttLib import TTFont

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
from fonts import CACHE, TAR, fetch  # noqa: E402

VERSION = "1.000"
HUNINN_URL = "https://raw.githubusercontent.com/justfont/open-huninn-font/v2.1/font/jf-openhuninn-2.1.ttf"
RHR_URL = "https://github.com/CyanoHao/Resource-Han-Rounded/releases/download/v0.990/RHR-{region}-0.990.7z"
OFL_URL = "https://raw.githubusercontent.com/CyanoHao/Resource-Han-Rounded/master/OFL-License.txt"
APACHE_URL = "https://www.apache.org/licenses/LICENSE-2.0.txt"
REGIONS = ("TW", "CN", "KR")
# Characters to fill: CJK ideographs, compatibility ideographs, Hangul and the symbol blocks a
# CJK font covers. CJK Extension A and the planes above the BMP are left out to stay well under
# the 65,535 glyphs a font can hold.
FILL = [
    (0x2000, 0x2BFF),
    (0x3000, 0x33FF),
    (0x4E00, 0x9FFF),
    (0xAC00, 0xD7A3),
    (0x1100, 0x11FF),
    (0xA960, 0xA97F),
    (0xD7B0, 0xD7FF),
    (0xF900, 0xFAFF),
    (0xFE30, 0xFE4F),
    (0xFF00, 0xFFEF),
]
# Common ideographs both fonts have, to line their glyphs up.
ALIGN = "一二三中國大人山水火木日月口田目耳手心言門雨金國家學東南西北"

NAMES = {
    0: "Copyright 2020-2024 justfont Co., LTD. (jf open huninn, with Reserved Font Names 'open huninn' and "
    "'huninn'). Copyright 2010 MOTOYA CO.,LTD. (Kosugi Maru, Apache-2.0). Copyright 2011-2016 The Varela "
    "Round Project Authors. Copyright 2018-2022 Cyano Hao (Resource Han Rounded). Portions Copyright "
    "2014-2021 Adobe (http://www.adobe.com/), with Reserved Font Name 'Source'.",
    1: "Bubble Tea Rounded",
    2: "Regular",
    3: f"{VERSION};YOWF;BubbleTeaRounded-Regular",
    4: "Bubble Tea Rounded Regular",
    5: f"Version {VERSION}",
    6: "BubbleTeaRounded-Regular",
    9: "justfont; Cyano Hao; merged by Johann",
    10: "jf open huninn with the characters it lacks from Resource Han Rounded Medium. "
    "https://github.com/johannjahng/yo-wow-traditional-chinese-fonts",
    11: "https://github.com/johannjahng/yo-wow-traditional-chinese-fonts",
    13: "This Font Software is licensed under the SIL Open Font License, Version 1.1. "
    "This license is available with a FAQ at: https://openfontlicense.org",
    14: "https://openfontlicense.org",
}
LOCAL_NAMES = {0x404: "珍奶圓體", 0x804: "珍奶圆体"}


def rhr_fonts() -> list[TTFont]:
    out = []
    for region in REGIONS:
        archive = fetch(RHR_URL.format(region=region), f"RHR-{region}-0.990.7z")
        member = f"ResourceHanRounded{region}-Medium.ttf"
        target = CACHE / "files" / "rhr" / region
        if not (target / member).exists():
            target.mkdir(parents=True, exist_ok=True)
            subprocess.run([str(TAR), "-xf", str(archive), "-C", str(target), member], check=True)
        out.append(TTFont(target / member))
    return out


def centre(font: TTFont, char: str) -> float:
    glyph = font["glyf"][font.getBestCmap()[ord(char)]]
    glyph.recalcBounds(font["glyf"])
    return (glyph.yMin + glyph.yMax) / 2


def main() -> None:
    base = TTFont(fetch(HUNINN_URL, "jf-openhuninn-2.1.ttf"))
    fills = rhr_fonts()
    scale = base["head"].unitsPerEm / fills[0]["head"].unitsPerEm
    shift = statistics.median(centre(base, c) - centre(fills[0], c) * scale for c in ALIGN)
    print(f"scale {scale:.4f}, shift {shift:+.1f} units")

    cmap = base.getBestCmap()
    wanted = [cp for lo, hi in FILL for cp in range(lo, hi + 1) if cp not in cmap]
    order = base.getGlyphOrder()
    glyf, hmtx, vmtx = base["glyf"], base["hmtx"], base["vmtx"]
    added: dict[int, str] = {}
    for cp in wanted:
        source = next((f for f in fills if cp in f.getBestCmap()), None)
        if source is None:
            continue
        name = source.getBestCmap()[cp]
        recording = DecomposingRecordingPen(source.getGlyphSet())
        source.getGlyphSet()[name].draw(recording)
        pen = TTGlyphPen(None)
        recording.replay(TransformPen(pen, (scale, 0, 0, scale, 0, shift)))
        new = f"uni{cp:04X}" if cp <= 0xFFFF else f"u{cp:05X}"
        glyph = pen.glyph()
        glyph.recalcBounds(glyf)
        glyf[new] = glyph
        width, _ = source["hmtx"][name]
        hmtx[new] = (round(width * scale), glyph.xMin if glyph.numberOfContours else 0)
        height, top = source["vmtx"][name] if "vmtx" in source else (base["head"].unitsPerEm, 0)
        vmtx[new] = (round(height * scale), round(top * scale - shift))
        added[cp] = new
    order = glyf.glyphOrder
    assert len(order) == len(set(order)) == len(glyf.glyphs)
    base.setGlyphOrder(order)
    for table in base["cmap"].tables:
        if table.isUnicode() and table.format in (4, 12):
            table.cmap.update({cp: n for cp, n in added.items() if table.format == 12 or cp <= 0xFFFF})
    if "post" in base and base["post"].formatType == 2:
        base["post"].extraNames = []
        base["post"].mapping = {}
    base["maxp"].numGlyphs = len(order)

    # Mark the code pages the fill adds, so systems pick the font for Simplified Chinese and Korean.
    os2 = base["OS/2"]
    os2.ulCodePageRange1 |= (1 << 18) | (1 << 19) | (1 << 20)
    os2.achVendID = "YOWF"
    name = base["name"]
    for rec in list(name.names):
        if rec.nameID in (0, 1, 2, 3, 4, 5, 6, 9, 10, 11, 13, 14, 16, 17, 18, 21, 22, 25):
            name.removeNames(nameID=rec.nameID)
    for nid, text in NAMES.items():
        name.setName(text, nid, 3, 1, 0x409)
    for lang, local in LOCAL_NAMES.items():
        name.setName(local, 1, 3, 1, lang)
        name.setName(local, 4, 3, 1, lang)
    base["head"].fontRevision = float(VERSION)

    out = CACHE / "build"
    out.mkdir(parents=True, exist_ok=True)
    path = out / "BubbleTeaRounded-Regular.ttf"
    base.save(path)
    # The OFL with every copyright the font carries, and the Apache License that the Kosugi Maru
    # parts of jf open huninn come under.
    ofl = fetch(OFL_URL, "OFL-License.txt").read_text(encoding="utf-8")
    ofl = ofl[ofl.index("This Font Software is licensed") :]
    copyrights = NAMES[0].replace(". Copyright", ".\nCopyright").replace(". Portions", ".\nPortions")
    (out / "OFL.txt").write_text(copyrights + "\n\n" + ofl, encoding="utf-8", newline="\n")
    apache = fetch(APACHE_URL, "LICENSE-2.0.txt").read_text(encoding="utf-8")
    (out / "LICENSE-Apache-2.0.txt").write_text(
        "The Han characters of jf open huninn are derived from Kosugi Maru, Copyright 2010 MOTOYA CO.,LTD., "
        "under the Apache License 2.0:\n\n" + apache,
        encoding="utf-8",
        newline="\n",
    )
    print(f"{path.name}: {len(order)} glyphs, {len(added)} filled, {path.stat().st_size // 1024} KiB")


if __name__ == "__main__":
    main()
