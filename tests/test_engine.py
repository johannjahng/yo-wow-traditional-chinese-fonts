import functools
import hashlib
import http.server
import os
import pathlib
import shutil
import subprocess
import sys
import threading
import zipfile

import pytest

from yo_wow_fonts import catalog, engine, site, wow

WINDOWS = sys.platform == "win32"
POWERSHELL = shutil.which("powershell.exe") or shutil.which("pwsh")
needs_windows = pytest.mark.skipif(not WINDOWS, reason="the commands run on Windows")


def texts(flavor: str = "retail") -> dict[str, str]:
    return site.script_texts(site.strings("en"), flavor)


def test_array_keeps_a_single_row_nested() -> None:
    assert engine.array([(0, "a", "b")]) == "@(,(0, 'a', 'b'))"
    assert engine.array([(0, "a"), (1, "b")]) == "@((0, 'a'), (1, 'b'))"


def test_quote_doubles_single_quotes() -> None:
    assert engine.quote("can't") == "'can''t'"


def test_every_command_is_one_line_and_short_enough_to_paste() -> None:
    cat = catalog.load()
    for lang in site.LANGS:
        t = site.strings(lang)
        for flavor, folders in wow.FLAVORS.items():
            tx = site.script_texts(t, flavor)
            for fam in cat.families:
                for weight in fam.weights:
                    command = engine.install(folders, tx, *cat.family_plan(fam.id, weight.name))
                    assert "\n" not in command and "\r" not in command
                    assert len(command) < 7000, (fam.id, weight.name, len(command))
            assert "\n" not in engine.uninstall(folders, tx)


def test_messages_have_no_stray_braces() -> None:
    for lang in site.LANGS:
        for flavor in wow.FLAVORS:
            for key, text in site.script_texts(site.strings(lang), flavor).items():
                stripped = text
                for n in range(3):
                    stripped = stripped.replace(f"{{{n}}}", "").replace(f"{{{n}:N1}}", "")
                assert "{" not in stripped and "}" not in stripped, (lang, key)


@pytest.mark.skipif(POWERSHELL is None, reason="PowerShell is not installed")
def test_powershell_parses_every_command(tmp_path: pathlib.Path) -> None:
    cat = catalog.load()
    commands = [engine.uninstall(f, texts()) for f in wow.FLAVORS.values()]
    for fam in cat.families:
        for weight in fam.weights:
            commands.append(engine.install(wow.FLAVORS["retail"], texts(), *cat.family_plan(fam.id, weight.name)))
    files = []
    for i, command in enumerate(commands):
        path = tmp_path / f"{i}.ps1"
        path.write_text(command, encoding="utf-8-sig")
        files.append(str(path))
    check = (
        "$bad = 0; foreach ($f in $args) { $e = $null; [void][System.Management.Automation.Language.Parser]::ParseFile($f, [ref]$null, [ref]$e); "
        'if ($e) { $bad++; Write-Output "$f $($e[0].Message)" } }; exit $bad'
    )
    checker = tmp_path / "check.ps1"
    checker.write_text(check, encoding="utf-8-sig")
    result = subprocess.run(
        [POWERSHELL, "-NoProfile", "-ExecutionPolicy", "Bypass", "-File", str(checker), *files],
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
    )
    assert result.returncode == 0, result.stdout + result.stderr


class Server:
    """Serves a folder over HTTP on a free local port."""

    def __init__(self, folder: pathlib.Path) -> None:
        handler = functools.partial(http.server.SimpleHTTPRequestHandler, directory=str(folder))
        handler.log_message = lambda *args: None
        self.httpd = http.server.ThreadingHTTPServer(("127.0.0.1", 0), handler)
        self.url = f"http://127.0.0.1:{self.httpd.server_address[1]}"
        threading.Thread(target=self.httpd.serve_forever, daemon=True).start()

    def close(self) -> None:
        self.httpd.shutdown()


def download(path: pathlib.Path, base: str) -> engine.Download:
    data = path.read_bytes()
    return engine.Download(f"{base}/{path.name}", hashlib.sha256(data).hexdigest().upper(), path.name, len(data))


@pytest.fixture
def game(tmp_path: pathlib.Path):
    """A WoW install in a folder with brackets and non-ASCII letters, found through product.db."""
    root = tmp_path / "遊戲 [test]" / "World of Warcraft"
    for folder in ("_retail_", "_classic_era_", "_forever_"):
        (root / folder).mkdir(parents=True)
    agent = tmp_path / "ProgramData" / "Battle.net" / "Agent"
    agent.mkdir(parents=True)
    record = (root / "_retail_" / "Wow.exe").as_posix().encode()
    (agent / "product.db").write_bytes(b"\n" + bytes([len(record)]) + record + b"\x12\x02us")
    return root, tmp_path / "ProgramData"


def run(command: str, program_data: pathlib.Path, tmp_path: pathlib.Path) -> str:
    # Output in UTF-8 whatever the machine's code page, since the paths in the messages aren't ASCII.
    script = tmp_path / "command.ps1"
    script.write_text("[Console]::OutputEncoding = [Text.Encoding]::UTF8; " + command, encoding="utf-8-sig")
    env = os.environ | {"ProgramData": str(program_data)}
    result = subprocess.run(
        [POWERSHELL, "-NoProfile", "-ExecutionPolicy", "Bypass", "-File", str(script)],
        capture_output=True,
        env=env,
        timeout=300,
    )
    return (result.stdout + result.stderr).decode("utf-8", "replace")


@needs_windows
def test_install_and_uninstall(game, tmp_path: pathlib.Path) -> None:
    root, program_data = game
    served = tmp_path / "served"
    (served / "src" / "Fonts").mkdir(parents=True)
    raw = served / "Plain-Regular.ttf"
    raw.write_bytes(b"plain font")
    with zipfile.ZipFile(served / "zipped.zip", "w") as z:
        z.writestr("folder/Zipped-Regular.ttf", b"zipped font")
    (served / "src" / "Fonts" / "blei00d.ttf").write_bytes(b"packed blei00d")
    (served / "src" / "Fonts" / "ARHei.ttf").write_bytes(b"packed ARHei")
    subprocess.run(
        [
            r"C:\Windows\System32\tar.exe",
            "--format",
            "7zip",
            "-cf",
            str(served / "pack.7z"),
            "-C",
            str(served / "src"),
            "Fonts/blei00d.ttf",
            "Fonts/ARHei.ttf",
        ],
        check=True,
    )
    server = Server(served)
    try:
        downloads = [download(served / n, server.url) for n in ("Plain-Regular.ttf", "zipped.zip", "pack.7z")]
        rows = [
            engine.Row(0, "", ("FRIZQT__", "ARIALN")),
            engine.Row(1, "folder/Zipped-Regular.ttf", ("bKAI00M",)),
            engine.Row(2, "Fonts/blei00d.ttf", ("blei00d",)),
            engine.Row(2, "Fonts/ARHei.ttf", ("ARHei",)),
        ]
        fonts = root / "_retail_" / "Fonts"
        fonts.mkdir()
        (fonts / "bKAI00M.ttf").write_bytes(b"the player's own font")
        (fonts / "FRIZQT__.ttf.slug").write_bytes(b"cache")

        out = run(engine.install(wow.FLAVORS["retail"], texts(), downloads, rows), program_data, tmp_path)
        assert "Done!" in out, out
        assert (fonts / "FRIZQT__.ttf").read_bytes() == b"plain font"
        assert (fonts / "ARIALN.ttf").read_bytes() == b"plain font"
        assert (fonts / "bKAI00M.ttf").read_bytes() == b"zipped font"
        assert (fonts / "blei00d.ttf").read_bytes() == b"packed blei00d"
        assert (fonts / "ARHei.ttf").read_bytes() == b"packed ARHei"
        assert (fonts / "yo-wow-fonts-backup" / "bKAI00M.ttf").read_bytes() == b"the player's own font"
        assert not (fonts / "FRIZQT__.ttf.slug").exists()
        assert len((fonts / "yo-wow-fonts.txt").read_text().split()) == 5
        assert not (root / "_forever_" / "Fonts").exists()

        out = run(engine.install(wow.FLAVORS["retail"], texts(), downloads, rows[:1]), program_data, tmp_path)
        assert "Done!" in out, out
        assert sorted(p.name for p in (fonts / "yo-wow-fonts-backup").iterdir()) == ["bKAI00M.ttf"]

        out = run(engine.uninstall(wow.FLAVORS["retail"], texts()), program_data, tmp_path)
        assert "removed 5 font files and put back 1 original files" in out, out
        assert sorted(p.name for p in fonts.iterdir()) == ["bKAI00M.ttf"]
        assert (fonts / "bKAI00M.ttf").read_bytes() == b"the player's own font"
    finally:
        server.close()


@needs_windows
def test_a_changed_download_installs_nothing(game, tmp_path: pathlib.Path) -> None:
    root, program_data = game
    served = tmp_path / "served"
    served.mkdir()
    (served / "Font.ttf").write_bytes(b"font")
    server = Server(served)
    try:
        bad = engine.Download(f"{server.url}/Font.ttf", "0" * 64, "Font.ttf", 4)
        out = run(
            engine.install(wow.FLAVORS["retail"], texts(), [bad], [engine.Row(0, "", ("blei00d",))]),
            program_data,
            tmp_path,
        )
        assert "isn't the file it should be" in out, out
        assert not (root / "_retail_" / "Fonts").exists()
    finally:
        server.close()


@needs_windows
def test_classic_installs_into_every_classic_folder_and_reports_a_missing_game(game, tmp_path: pathlib.Path) -> None:
    root, program_data = game
    out = run(engine.uninstall(wow.FLAVORS["classic"], texts("classic")), program_data, tmp_path)
    assert "No fonts from this site in" in out and "_classic_era_" in out, out
    empty = tmp_path / "Empty"
    empty.mkdir()
    out = run(engine.uninstall(wow.FLAVORS["forever"], texts("forever")), empty, tmp_path)
    if "Found the game" not in out:
        assert "Couldn't find World of Warcraft: Forever" in out, out
