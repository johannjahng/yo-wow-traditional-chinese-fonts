import re

from yo_wow_fonts import catalog, site, wow

LANGS = tuple(site.LANGS)


def test_every_family_is_named_and_credited_in_every_language() -> None:
    for fam in catalog.load().families:
        for lang in LANGS:
            assert fam.name[lang] and fam.author[lang], (fam.id, lang)
        assert fam.source.startswith("https://") and fam.license_url.startswith("https://")
        assert fam.license in ("OFL-1.1", "IPA")


def test_medium_comes_before_regular() -> None:
    for fam in catalog.load().families:
        names = [w.name for w in fam.weights]
        assert names == sorted(names, key=wow.WEIGHT_ORDER.index), fam.id


def test_every_source_is_a_recorded_download() -> None:
    cat = catalog.load()
    for fam in cat.families:
        for weight in fam.weights:
            assert set(weight.targets) <= set(wow.TARGETS)
            for url, _ in weight.targets.values():
                assert re.fullmatch(r"[0-9A-F]{64}", cat.downloads[url].sha256), url


def test_a_family_replaces_whole_client_languages() -> None:
    for fam in catalog.load().families:
        for weight in fam.weights:
            for names in wow.GROUPS.values():
                covered = [n in weight.targets for n in names]
                if names is not wow.GROUPS["cyr"]:
                    assert all(covered) or not any(covered), (fam.id, weight.name, names)


def test_chinese_fonts_cover_the_traditional_chinese_client() -> None:
    for fam in catalog.load().families:
        if fam.id != "xihei-partner":
            assert all(t in fam.weights[0].targets for t in wow.GROUPS["tc"]), fam.id


def test_every_preview_font_exists() -> None:
    for fam in catalog.load().families:
        for weight in fam.weights:
            for lang, files in wow.PREVIEW_FILE.items():
                for target in files.values():
                    if target in weight.targets:
                        assert (site.SITE / "static" / "preview" / weight.previews[target]).exists(), (fam.id, target)


def test_every_target_has_a_slot_in_every_client_language() -> None:
    for lang, slots in wow.SLOTS.items():
        assert set(wow.SLOT_OF[lang]) == set(wow.TARGETS)
        assert set(wow.SLOT_OF[lang].values()) == set(slots)
        assert set(wow.PREVIEW_FILE[lang]) == set(slots)
