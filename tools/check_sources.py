"""Check that every font download is still there and the size data/downloads.json recorded.

    uv run python tools/check_sources.py

A font's author may replace a file; the commands then stop with a hash error until
tools/fonts.py records the new file. The weekly workflow runs this to catch that early.
"""

import json
import pathlib
import sys
import urllib.error
import urllib.request

ROOT = pathlib.Path(__file__).resolve().parent.parent


def remote_size(url: str) -> int:
    request = urllib.request.Request(url, headers={"Range": "bytes=0-0", "User-Agent": "yo-wow-fonts"})
    with urllib.request.urlopen(request, timeout=60) as response:
        if response.status == 206:
            return int(response.headers["Content-Range"].rsplit("/", 1)[1])
        return int(response.headers.get("Content-Length", -1))


def main() -> None:
    downloads = json.loads((ROOT / "data" / "downloads.json").read_text(encoding="utf-8"))
    problems = []
    for url, recorded in downloads.items():
        try:
            size = remote_size(url)
        except (urllib.error.URLError, OSError, ValueError) as error:
            problems.append(f"{recorded['name']}: {error}")
            continue
        if size != recorded["size"]:
            problems.append(f"{recorded['name']}: {size} bytes, recorded {recorded['size']}")
    for problem in problems:
        print(problem)
    print(f"{len(downloads) - len(problems)} of {len(downloads)} downloads match")
    sys.exit(1 if problems else 0)


if __name__ == "__main__":
    main()
