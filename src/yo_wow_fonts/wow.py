"""What the game loads: its font files, the client languages that use them, and the game versions."""

from typing import Final

# The 19 font files every World of Warcraft client loads from its Fonts folder (Gethe/wow-ui-source,
# branches live, forever, classic, classic_era, classic_anniversary and classic_titan).
GROUPS: Final[dict[str, tuple[str, ...]]] = {
    "tc": ("blei00d", "bKAI00M", "arheiuhk_bd", "bHEI00M", "bHEI01B"),
    "sc": ("ARKai_T", "ARKai_C", "ARHei"),
    "ko": ("2002", "2002B", "K_Damage", "K_Pagetext"),
    "latin": ("FRIZQT__", "MORPHEUS", "skurri"),
    "cyr": ("FRIZQT___CYR", "MORPHEUS_CYR", "SKURRI_CYR", "ARIALN"),
}
TARGETS: Final[tuple[str, ...]] = tuple(name for names in GROUPS.values() for name in names)
GROUP_OF: Final[dict[str, str]] = {name: group for group, names in GROUPS.items() for name in names}

# Battle.net's install folder of each game version. Classic covers every Classic flavor: Mists of
# Pandaria Classic, Classic Era, the Anniversary realms and mainland China's Titan Reforged.
FLAVORS: Final[dict[str, str]] = {
    "retail": "_retail_",
    "classic": "_classic_ _classic_era_ _anniversary_ _classic_titan_",
    "forever": "_forever_",
}

# The parts of the game each client language draws with its own file, and which part every one of
# the 19 files belongs to when a player picks a font per part. A file of another language's client
# goes with the part it plays there, so that text the client draws with it looks the same.
SLOTS: Final[dict[str, tuple[str, ...]]] = {
    "zhTW": ("ui", "quest", "chat", "tooltip"),
    "zhCN": ("ui", "chat", "damage"),
    "enUS": ("ui", "chat", "title"),
}
SLOT_OF: Final[dict[str, dict[str, str]]] = {
    "zhTW": {
        "blei00d": "ui",
        "bKAI00M": "quest",
        "arheiuhk_bd": "chat",
        "bHEI01B": "chat",
        "bHEI00M": "tooltip",
        "ARKai_T": "ui",
        "ARKai_C": "chat",
        "ARHei": "chat",
        "2002": "ui",
        "2002B": "ui",
        "K_Damage": "quest",
        "K_Pagetext": "ui",
        "FRIZQT__": "ui",
        "MORPHEUS": "ui",
        "skurri": "quest",
        "FRIZQT___CYR": "ui",
        "MORPHEUS_CYR": "ui",
        "SKURRI_CYR": "quest",
        "ARIALN": "chat",
    },
    "zhCN": {
        "ARKai_T": "ui",
        "ARHei": "chat",
        "ARKai_C": "damage",
        "blei00d": "ui",
        "bKAI00M": "damage",
        "arheiuhk_bd": "chat",
        "bHEI01B": "chat",
        "bHEI00M": "chat",
        "2002": "ui",
        "2002B": "ui",
        "K_Damage": "damage",
        "K_Pagetext": "ui",
        "FRIZQT__": "ui",
        "MORPHEUS": "ui",
        "skurri": "damage",
        "FRIZQT___CYR": "ui",
        "MORPHEUS_CYR": "ui",
        "SKURRI_CYR": "damage",
        "ARIALN": "chat",
    },
    "enUS": {
        "FRIZQT__": "ui",
        "ARIALN": "chat",
        "MORPHEUS": "title",
        "skurri": "ui",
        "FRIZQT___CYR": "ui",
        "MORPHEUS_CYR": "title",
        "SKURRI_CYR": "ui",
        "blei00d": "ui",
        "bKAI00M": "ui",
        "arheiuhk_bd": "chat",
        "bHEI01B": "chat",
        "bHEI00M": "ui",
        "ARKai_T": "ui",
        "ARKai_C": "ui",
        "ARHei": "chat",
        "2002": "ui",
        "2002B": "ui",
        "K_Damage": "ui",
        "K_Pagetext": "title",
    },
}

# The file the preview draws each part of the game with, per client language.
PREVIEW_FILE: Final[dict[str, dict[str, str]]] = {
    "zhTW": {"ui": "blei00d", "quest": "bKAI00M", "chat": "arheiuhk_bd", "tooltip": "bHEI00M"},
    "zhCN": {"ui": "ARKai_T", "chat": "ARHei", "damage": "ARKai_C"},
    "enUS": {"ui": "FRIZQT__", "chat": "ARIALN", "title": "MORPHEUS"},
}

WEIGHT_ORDER: Final[tuple[str, ...]] = ("Medium", "SemiBold", "Regular")
GROUP_ORDER: Final[tuple[str, ...]] = ("sans", "rounded", "serif", "kai", "nowar")
