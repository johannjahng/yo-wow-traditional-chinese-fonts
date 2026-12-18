"""Render the website into a folder."""

import hashlib
import json
import pathlib
import re
import shutil
import tomllib
from typing import Any

import jinja2
import markdown
from markdown.extensions.toc import slugify_unicode

from . import engine, wow
from .catalog import Catalog, Family, load

ROOT = pathlib.Path(__file__).resolve().parent.parent.parent
SITE = ROOT / "site"
DATA = ROOT / "data"
REPO = "https://github.com/johannjahng/yo-wow-traditional-chinese-fonts"
SITE_URL = "https://johannjahng.github.io/yo-wow-traditional-chinese-fonts/"
OG_LOCALE = {"zh-TW": "zh_TW", "zh-CN": "zh_CN", "en": "en_US"}
LANGS = {"zh-TW": "zh-tw", "zh-CN": "zh-cn", "en": "en"}
PAGES = {"index": "", "preview": "preview/", "faq": "faq/", "credits": "credits/"}
GAME_LANG = {"zh-TW": "zhTW", "zh-CN": "zhCN", "en": "enUS"}
COMPONENT_SLOT = {
    "zhTW": {
        "title": "ui",
        "body": "quest",
        "chat": "chat",
        "tooltip": "tooltip",
        "damage": "quest",
        "names": "ui",
        "buttons": "ui",
        "counts": "chat",
    },
    "zhCN": {
        "title": "ui",
        "body": "ui",
        "chat": "chat",
        "tooltip": "chat",
        "damage": "damage",
        "names": "ui",
        "buttons": "ui",
        "counts": "damage",
    },
    "enUS": {
        "title": "title",
        "body": "ui",
        "chat": "chat",
        "tooltip": "ui",
        "damage": "ui",
        "names": "ui",
        "buttons": "ui",
        "counts": "chat",
    },
}


def strings(lang: str) -> dict[str, Any]:
    raw = tomllib.loads((DATA / "i18n.toml").read_text(encoding="utf-8"))
    return {key: value[lang] for key, value in raw.items()}


def script_texts(t: dict[str, Any], flavor: str) -> dict[str, str]:
    game = t[f"game_{flavor}"]
    return {k.removeprefix("msg_"): v.replace("{game}", game) for k, v in t.items() if k.startswith("msg_")}


def body_key(kinds: frozenset[str]) -> str:
    return " ".join(sorted(kinds))


def js_data(lang: str, t: dict[str, Any], catalog: Catalog) -> dict[str, Any]:
    downloads = list(catalog.downloads.values())
    index = {d.url: i for i, d in enumerate(downloads)}
    fonts = {}
    for fam in catalog.families:
        fonts[fam.id] = {
            "name": fam.name[lang],
            "group": fam.group,
            "weights": {
                w.name: {"targets": {k: [index[u], m] for k, (u, m) in w.targets.items()}, "previews": w.previews}
                for w in fam.weights
            },
        }
    samples = tomllib.loads((DATA / "samples.toml").read_text(encoding="utf-8"))
    return {
        "targets": list(wow.TARGETS),
        "heads": {
            flavor: {
                "install": engine.head(folders, script_texts(t, flavor), engine.INSTALL_TEXTS),
                "uninstall": engine.head(folders, script_texts(t, flavor), engine.UNINSTALL_TEXTS),
            }
            for flavor, folders in wow.FLAVORS.items()
        },
        "bodies": {body_key(frozenset(k)): engine.body(frozenset(k)) for k in ((), ("zip",), ("7z",), ("zip", "7z"))}
        | {"uninstall": engine.body(None)},
        "downloads": [[d.url, d.sha256, d.name, d.size, d.archive] for d in downloads],
        "fonts": fonts,
        "slots": wow.SLOTS,
        "slotOf": wow.SLOT_OF,
        "previewFile": wow.PREVIEW_FILE,
        "componentSlot": COMPONENT_SLOT,
        "samples": {k: samples[k] for k in ("zhTW", "zhCN", "enUS")},
        "text": {k: t[k] for k in ("copy", "copied", "download_size", "sample_none")},
    }


def preview_text(t: dict[str, Any]) -> dict[str, Any]:
    own = {"zhTW": wow.GROUPS["tc"], "zhCN": wow.GROUPS["sc"], "enUS": wow.GROUPS["latin"] + ("ARIALN",)}
    return {
        "labels": {gl: {s: t[f"slot_{gl}_{s}"] for s in slots} for gl, slots in wow.SLOTS.items()},
        "files": {
            gl: {s: [f for f in own[gl] if wow.SLOT_OF[gl][f] == s] for s in slots} for gl, slots in wow.SLOTS.items()
        },
        "filesLabel": t["slot_files"],
        "groups": {g: t[f"group_{g}"] for g in wow.GROUP_ORDER},
        "all": t["preview_all"],
        "default": t["preview_default"],
        "weights": {w: t[f"weight_{w}"] for w in wow.WEIGHT_ORDER},
    }


def size_text(size: int) -> str:
    return f"{size / 1_000_000:.0f} MB" if size >= 10_000_000 else f"{size / 1_000_000:.1f} MB"


def card(fam: Family, catalog: Catalog, lang: str, t: dict[str, Any]) -> dict[str, Any]:
    weights = []
    for w in fam.weights:
        downloads, rows = catalog.family_plan(fam.id, w.name)
        weights.append(
            {
                "name": w.name,
                "size": size_text(sum(d.size for d in downloads)),
                "previews": w.previews,
                "groups": [g for g in wow.GROUPS if any(x in w.targets for x in wow.GROUPS[g])],
                # Japanese has no client of its own: the Chinese files just need kana for Japanese chat.
                "kana": w.coverage.get("tc", {}).get("kana", 0) >= 0.99,
                "command": engine.install(wow.FLAVORS["retail"], script_texts(t, "retail"), downloads, rows),
            }
        )
    first = fam.weights[0]
    notes = []
    tc = first.coverage.get("tc", {})
    if "blei00d" in first.targets and tc.get("big5", 1) < 0.98:
        notes.append(t["rare_missing"].format(f"{tc['big5']:.0%}"))
    if "blei00d" not in first.targets and "FRIZQT__" in first.targets:
        notes.append(t["latin_only"])
    if fam.license == "IPA":
        notes.append(t["ipa_note"])
    return {"family": fam, "name": fam.name[lang], "en": fam.name["en"], "weights": weights, "notes": notes}


def faq(lang: str) -> tuple[str, list[dict[str, Any]]]:
    md = markdown.Markdown(extensions=["toc", "tables"], extension_configs={"toc": {"slugify": slugify_unicode}})
    html = md.convert((DATA / "faq" / f"{lang}.md").read_text(encoding="utf-8"))
    return re.sub(r"<h([23]) ", r'<h\1 class="display" ', html), md.toc_tokens


def body_text(out: pathlib.Path) -> dict[str, str]:
    """Every character on each language's built pages, which its body font must hold."""
    return {
        folder: "".join(sorted(set("".join(p.read_text(encoding="utf-8") for p in (out / folder).rglob("*.html")))))
        for folder in LANGS.values()
    }


def render(env: jinja2.Environment, out: pathlib.Path, name: str, **context: Any) -> str:
    html = env.get_template(f"{name}.html").render(**context)
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(html, encoding="utf-8", newline="\n")
    return html


def display_text(html: str) -> str:
    """The text the display font draws: what is inside an element with the class "display"."""
    parts = re.findall(r'class="[^"]*\bdisplay\b[^"]*"[^>]*>(.*?)</', html, re.S)
    return "".join(re.sub(r"<[^>]+>", "", p) for p in parts)


def build(out: pathlib.Path) -> str:
    """Render every page into out and return the characters the display font must hold."""
    catalog = load()
    if out.exists():
        shutil.rmtree(out)
    shutil.copytree(SITE / "static", out / "static")
    env = jinja2.Environment(
        loader=jinja2.FileSystemLoader(SITE / "templates"),
        autoescape=True,
        trim_blocks=True,
        lstrip_blocks=True,
        undefined=jinja2.StrictUndefined,
    )
    env.filters["json"] = lambda v: json.dumps(v, ensure_ascii=False, separators=(",", ":")).replace("</", "<\\/")
    # Asset links carry a hash of the CSS and JavaScript, so browsers fetch new versions.
    assets = hashlib.sha1(b"".join(p.read_bytes() for p in sorted((SITE / "static").glob("[cj]s*/*.*")))).hexdigest()[
        :10
    ]
    # The link preview image's address carries a hash of it too, so sites that cached it fetch it again.
    og_version = hashlib.sha1((SITE / "static" / "og.jpg").read_bytes()).hexdigest()[:10]
    display = []
    for lang, folder in LANGS.items():
        t = strings(lang)
        groups = [(g, [card(f, catalog, lang, t) for f in catalog.families if f.group == g]) for g in wow.GROUP_ORDER]
        uninstall = {
            flavor: engine.uninstall(folders, script_texts(t, flavor)) for flavor, folders in wow.FLAVORS.items()
        }
        faq_html, faq_toc = faq(lang)
        common = {
            "lang": lang,
            "folder": folder,
            "t": t,
            "langs": LANGS,
            "v": assets,
            "site_url": SITE_URL,
            "og_image": f"{SITE_URL}static/og.jpg?v={og_version}",
            "og_locale": OG_LOCALE[lang],
            "repo": REPO,
            "flavors": list(wow.FLAVORS),
            "data": js_data(lang, t, catalog),
            "game_lang": GAME_LANG[lang],
            "slots": wow.SLOTS,
            "pages": PAGES,
            "preview_text": preview_text(t),
            "card_samples": tomllib.loads((DATA / "samples.toml").read_text(encoding="utf-8"))["card"],
        }
        for page, path in PAGES.items():
            depth = 1 + path.count("/")
            html = render(
                env,
                out / folder / path / "index.html",
                page,
                page=page,
                root="../" * depth,
                **common,
                groups=groups,
                uninstall=uninstall,
                faq_html=faq_html,
                faq_toc=faq_toc,
                families=catalog.families,
            )
            display.append(display_text(html))
    render(
        env,
        out / "index.html",
        "root",
        root="",
        site_url=SITE_URL,
        og_image=f"{SITE_URL}static/og.jpg?v={og_version}",
        og=strings("zh-TW"),
        langs=LANGS,
        names={lang: strings(lang)["lang_name"] for lang in LANGS},
        titles={lang: strings(lang)["site_name"] for lang in LANGS},
    )
    (out / ".nojekyll").write_text("", encoding="utf-8")
    return "".join(sorted(set("".join(display))))
