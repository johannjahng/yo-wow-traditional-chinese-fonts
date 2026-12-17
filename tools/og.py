"""Draw the image link previews show for the site: site/static/og.jpg, 1200 by 630.

    uv run --group fonts python tools/og.py

It draws with the full fonts tools/fonts.py downloads into .cache/, so run that first.
"""

import pathlib
import random
import sys

from PIL import Image, ImageDraw, ImageFilter, ImageFont

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
from fonts import BODY_URL, DISPLAY_URL, ROOT, fetch  # noqa: E402

GOODMOUNTAIN_URL = (
    "https://raw.githubusercontent.com/Hermann-S-Designs/Goodmountain/173263b/Fonts/OTF/Goodmountain-Regular.otf"
)
# Font names shown in their own fonts, from the fonts the site lists.
SAMPLES = [
    ("源泉圓體", "https://raw.githubusercontent.com/ButTaiwan/gensen-font/v2.100/otf/TW/GenSenRounded2TW-M.otf"),
    ("霞鶩文楷", "https://github.com/lxgw/LxgwWenkaiTC/releases/download/v1.530/LXGWWenKaiTC-Medium.ttf"),
    ("源雲明體", "https://raw.githubusercontent.com/ButTaiwan/genwan-font/v2.100/otf/TW/GenWanMin2TW-M.otf"),
    ("台北黑體", "https://drive.usercontent.google.com/download?id=1eGAsTN1HBpJAkeVM57_C7ccp7hbgSz3_&export=download"),
    ("源樣黑體", "https://raw.githubusercontent.com/ButTaiwan/genyog-font/v2.100/otf/TW/GenYoGothic2TW-M.otf"),
]
NAMES = {
    SAMPLES[3][1]: "TaipeiSansTCBeta-Regular.ttf",
    DISPLAY_URL: "WangHanZongZhongLiShuFan.ttf",
}
W, H = 1200, 630
GOLD, SOFT, CREAM, INK = (255, 209, 0), (224, 183, 74), (239, 229, 207), (43, 26, 8)


def font(url: str, size: int) -> ImageFont.FreeTypeFont:
    name = NAMES.get(url) or url.rsplit("/", 1)[-1].split("?")[0]
    return ImageFont.truetype(str(fetch(url, name)), size)


def centered(
    draw: ImageDraw.ImageDraw, y: int, parts: list[tuple[str, ImageFont.FreeTypeFont]], fill, shadow=True
) -> None:
    """Draw runs of text in different fonts as one line, centred, with their baselines aligned."""
    widths = [draw.textlength(text, font=f) for text, f in parts]
    x = (W - sum(widths)) / 2
    for (text, f), w in zip(parts, widths):
        if shadow:
            draw.text((x + 3, y + 4), text, font=f, fill=(0, 0, 0), anchor="ls")
        draw.text((x, y), text, font=f, fill=fill, anchor="ls")
        x += w


def main() -> None:
    random.seed(7)
    img = Image.new("RGB", (W, H), (12, 9, 6))
    glow = Image.new("RGB", (W, H), (0, 0, 0))
    g = ImageDraw.Draw(glow)
    g.ellipse((200, -260, 1000, 300), fill=(90, 62, 18))
    g.ellipse((300, 420, 900, 900), fill=(22, 30, 44))
    img = Image.blend(img, glow.filter(ImageFilter.GaussianBlur(120)), 0.7)
    noise = Image.effect_noise((W, H), 18).convert("RGB")
    img = Image.blend(img, noise, 0.05)
    d = ImageDraw.Draw(img)

    # A beveled gold frame with rivets in the corners, like the site's panels.
    for inset, color, width in ((22, (107, 81, 40), 4), (30, (45, 33, 15), 4), (36, (201, 162, 74), 2)):
        d.rectangle((inset, inset, W - inset, H - inset), outline=color, width=width)
    for cx, cy in ((44, 44), (W - 44, 44), (44, H - 44), (W - 44, H - 44)):
        d.ellipse((cx - 7, cy - 7, cx + 7, cy + 7), fill=(179, 132, 34), outline=(0, 0, 0))
        d.ellipse((cx - 4, cy - 5, cx, cy - 1), fill=(255, 233, 160))

    latin = lambda size: font(GOODMOUNTAIN_URL, size)
    display = lambda size: font(DISPLAY_URL, size)
    body = lambda size: font(BODY_URL, size)
    centered(d, 200, [("Yo ", latin(124)), ("魔獸世界字型", display(112))], GOLD)
    centered(d, 272, [("Yo WoW Fonts", latin(54))], SOFT)
    centered(d, 338, [("一行指令，換掉魔獸世界的遊戲字型", body(34))], CREAM, shadow=False)

    # A parchment band with font names, each in its own font.
    band = (70, 392, W - 70, 500)
    d.rounded_rectangle(band, 6, fill=(226, 205, 160), outline=(138, 106, 54), width=2)
    parts, gap = [], "　"
    for i, (name, url) in enumerate(SAMPLES):
        parts.append((name, font(url, 40)))
        if i < len(SAMPLES) - 1:
            parts.append((gap, body(40)))
    centered(d, 461, parts, INK, shadow=False)

    centered(d, 562, [("正式版 · 經典版 · 永恆　　Retail · Classic · Forever", body(26))], SOFT, shadow=False)
    out = ROOT / "site" / "static" / "og.jpg"
    img.save(out, quality=88, optimize=True, progressive=True)
    print(f"{out.name}: {out.stat().st_size // 1024} KiB")


if __name__ == "__main__":
    main()
