"""The font catalog: data/fonts.toml with what tools/fonts.py worked out about each file."""

import json
import pathlib
import tomllib
from collections.abc import Mapping
from dataclasses import dataclass, field

from . import wow
from .engine import Download, Row

DATA = pathlib.Path(__file__).resolve().parent.parent.parent / "data"


@dataclass
class Weight:
    name: str
    targets: dict[str, tuple[str, str]]
    coverage: dict[str, dict[str, float]]
    missing: list[str]
    previews: dict[str, str]


@dataclass
class Family:
    id: str
    group: str
    name: dict[str, str]
    author: dict[str, str]
    source: str
    sources: list[str]
    license: str
    license_url: str
    version: str
    about: dict[str, str] = field(default_factory=dict)
    weights: list[Weight] = field(default_factory=list)

    def weight(self, name: str) -> Weight:
        return next(w for w in self.weights if w.name == name)

    def groups(self) -> list[str]:
        """The client-file groups the family replaces in every weight."""
        return [g for g in wow.GROUPS if all(any(t in w.targets for t in wow.GROUPS[g]) for w in self.weights)]


@dataclass
class Catalog:
    families: list[Family]
    downloads: dict[str, Download]

    def family(self, family_id: str) -> Family:
        return next(f for f in self.families if f.id == family_id)

    def plan(self, choice: Mapping[str, tuple[str, str]]) -> tuple[list[Download], list[Row]]:
        """The downloads and rows that install family and weight choice[target] as each target."""
        downloads: list[Download] = []
        rows: dict[tuple[int, str], list[str]] = {}
        for target in wow.TARGETS:
            if target not in choice:
                continue
            family_id, weight = choice[target]
            source = self.family(family_id).weight(weight).targets.get(target)
            if source is None:
                continue
            url, member = source
            download = self.downloads[url]
            if download not in downloads:
                downloads.append(download)
            rows.setdefault((downloads.index(download), member), []).append(target)
        return downloads, [Row(d, m, tuple(t)) for (d, m), t in rows.items()]

    def family_plan(self, family_id: str, weight: str) -> tuple[list[Download], list[Row]]:
        return self.plan({t: (family_id, weight) for t in wow.TARGETS})


def load() -> Catalog:
    raw = tomllib.loads((DATA / "fonts.toml").read_text(encoding="utf-8"))
    downloads_raw = json.loads((DATA / "downloads.json").read_text(encoding="utf-8"))
    resolved = json.loads((DATA / "resolved.json").read_text(encoding="utf-8"))
    previews = json.loads((DATA / "previews.json").read_text(encoding="utf-8"))
    downloads = {url: Download(url, d["sha256"], d["name"], d["size"]) for url, d in downloads_raw.items()}
    families = []
    for f in raw["family"]:
        fam = Family(
            f["id"],
            f["group"],
            f["name"],
            f["author"],
            f["source"],
            f.get("sources", []),
            f["license"],
            f["license_url"],
            f["version"],
            f.get("about", {}),
        )
        for w in sorted(f["weight"], key=lambda w: wow.WEIGHT_ORDER.index(w["name"])):
            r = resolved[f["id"]][w["name"]]
            fam.weights.append(
                Weight(
                    w["name"],
                    {t: (s[0], s[1]) for t, s in r["targets"].items()},
                    r["coverage"],
                    r["missing"],
                    previews.get(f["id"], {}).get(w["name"], {}),
                )
            )
        families.append(fam)
    families.sort(key=lambda fam: wow.GROUP_ORDER.index(fam.group))
    return Catalog(families, downloads)
