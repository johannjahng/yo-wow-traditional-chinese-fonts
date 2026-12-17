"""Build the PowerShell one-liners from the engine sources in engine/."""

import pathlib
from collections.abc import Sequence
from dataclasses import dataclass

ENGINE = pathlib.Path(__file__).resolve().parent.parent.parent / "engine"
INSTALL_TEXTS = ("s", "n", "f", "l", "p", "h", "u", "m", "z", "i", "ok", "e")
UNINSTALL_TEXTS = ("s", "n", "f", "r", "x", "ok", "e")


@dataclass(frozen=True)
class Download:
    url: str
    sha256: str
    name: str
    size: int

    @property
    def archive(self) -> str:
        return "zip" if self.name.endswith(".zip") else "7z" if self.name.endswith(".7z") else ""


@dataclass(frozen=True)
class Row:
    download: int
    member: str
    targets: tuple[str, ...]


def parts(name: str) -> dict[str, str]:
    """The parts of an engine file, each joined into one line; comment lines are dropped."""
    out: dict[str, list[str]] = {}
    current = ""
    for line in (ENGINE / name).read_text(encoding="utf-8").splitlines():
        line = line.strip()
        if line.startswith("#part "):
            current = line.removeprefix("#part ")
        elif line and not line.startswith("#"):
            out.setdefault(current, []).append(line)
    return {k: " ".join(v) for k, v in out.items()}


def quote(text: str) -> str:
    return "'" + text.replace("'", "''") + "'"


def array(rows: Sequence[Sequence[str | int]]) -> str:
    items = ", ".join("(" + ", ".join(str(c) if isinstance(c, int) else quote(c) for c in r) + ")" for r in rows)
    # A one-element array needs the unary comma, or PowerShell flattens it into its row.
    return ("@(," if len(rows) == 1 else "@(") + items + ")"


def head(folders: str, texts: dict[str, str], keys: Sequence[str]) -> str:
    pairs = "; ".join(f"{k} = {quote(texts[k])}" for k in keys)
    return f"& {{ $yv = {quote(folders)}; $yt = @{{ {pairs} }}; "


def body(kinds: frozenset[str] | None) -> str:
    """The engine after the configuration: detection, then the install parts or the uninstall."""
    if kinds is None:
        work = parts("uninstall.ps1")[""]
    else:
        p = parts("install.ps1")
        work = " ".join(p[k] for k in ("download", "zip", "7z", "copy") if k in ("download", "copy") or k in kinds)
    detect = parts("detect.ps1")[""]
    return (
        "$ErrorActionPreference = 'Stop'; $ProgressPreference = 'Continue'; try { Write-Host $yt.s; "
        + detect
        + " "
        + work
        + " } catch { Write-Host ($yt.e -f $_.Exception.Message) -ForegroundColor Red } }"
    )


def config(downloads: Sequence[Download], rows: Sequence[Row]) -> str:
    urls = array([(d.url, d.sha256, d.name) for d in downloads])
    files = array([(r.download, r.member, " ".join(r.targets)) for r in rows])
    return f"$yu = {urls}; $yx = {files}; "


def install(folders: str, texts: dict[str, str], downloads: Sequence[Download], rows: Sequence[Row]) -> str:
    kinds = frozenset(downloads[r.download].archive for r in rows if r.member)
    return head(folders, texts, INSTALL_TEXTS) + config(downloads, rows) + body(kinds)


def uninstall(folders: str, texts: dict[str, str]) -> str:
    return head(folders, texts, UNINSTALL_TEXTS) + body(None)


def cmd_file(command: str) -> str:
    """A .cmd file that runs the one-liner, for people who would rather double-click a file."""
    return "\r\n".join(
        [
            "@echo off",
            'set "YO_WOW_FONTS=%~f0"',
            'powershell.exe -NoProfile -Command "$s = [IO.File]::ReadAllText($env:YO_WOW_FONTS, [Text.Encoding]::UTF8);'
            " & ([scriptblock]::Create($s.Substring($s.IndexOf('#' + 'POWERSHELL'))))\"",
            "pause",
            "exit /b",
            "#POWERSHELL",
            command,
            "",
        ]
    )
