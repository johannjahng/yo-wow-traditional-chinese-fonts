# Python Development

This document holds the rules for Python projects. It adds to
[Development](development.md) and does not replace it: follow both. Replace
`<package>`, `<distribution>`, and the other names in angle brackets with the
project's own.

## Tooling

- Use [uv](https://docs.astral.sh/uv/) to manage the environment, the
  dependencies, and the commands. Set up the environment with `uv sync`, and
  run everything in it through `uv run ...`, never through a virtual
  environment activated by hand.
- Target one minor version of [Python](https://www.python.org/), for example
  `requires-python = ">=3.13, <3.14"`, and do not use syntax newer than that
  version supports.
- Format Python code with `uv format`, which runs Ruff's formatter. Its result
  is the single source of truth for formatting; do not hand-format against it.
  `uv format` is still marked experimental and says so on every run; pass
  `--preview-features format-command` to silence the warning.
- Configure rumdl under `[tool.rumdl]` in `pyproject.toml`, not in a file of its
  own. Pin its version when the project starts, as
  [Development](development.md#workflow) says.

## Dependencies

- Declare the program's dependencies under `[project]` in `pyproject.toml`,
  and the tools for developing it under `[dependency-groups]`: `dev` for the
  tests, and `build` for the release build.
- Pin every dependency to one exact version with `==`, including the
  development groups and the build backend in `[build-system]`. Do not use a
  version range (`>=`, `~=`, `<`) or leave a dependency unpinned: a machine
  that is set up or rebuilt later must get exactly the versions that were
  tested. `requires-python` is the one range in the file.
- `uv.lock` pins the transitive dependencies. uv writes it: change
  `pyproject.toml` and run `uv lock` or `uv sync`, never edit `uv.lock` by
  hand, and commit both files together.
- Upgrade a dependency on purpose, by changing its pin, and test the result on
  every system the program runs on. When a pin is held back for a reason, such
  as the last release that still runs on an older operating system, write the
  reason down in `docs/development.md`.

## Version

- The version is `version` under `[project]` in `pyproject.toml`, and nowhere
  else. Do not keep a copy of it in the code or in another file.

- The program reads it at run time from the metadata of the installed package:

  ```python
  import importlib.metadata

  VERSION: str
  try:
      VERSION = importlib.metadata.version("<distribution>")
  except importlib.metadata.PackageNotFoundError:
      VERSION = "0.0.0"
  ```

  A program that shows `0.0.0` was not installed, or was built without its
  metadata (see [Release Build](#release-build)).

- Add a test that compares `VERSION` with `pyproject.toml`.

- To release, change the version in `pyproject.toml`, run `uv lock`, and
  commit both files as `chore: release <version>`. Make it the last commit of
  its branch, after every change that goes into the release.

## Project Layout

- Put all source under `src/` as installable packages, and list them for the
  build backend, such as `packages` under `[tool.hatch.build.targets.wheel]`
  for hatchling.
- Keep the core logic independent of the user interface. The core package,
  `<package>`, imports no GUI toolkit; the GUI lives in a package of its own,
  such as `<package>_desktop`, which depends on the core package, never the
  reverse.
- Put hardware behind an interface. `backend.py` declares the operations,
  `hardware.py` implements them on real devices, and `simulator.py` in memory.
  The tests run against the simulator, and a `--simulate` option runs the whole
  program with no hardware attached.
- Read data files that ship inside a package through `importlib.resources`,
  never through a path relative to the current folder.
- `tests/` holds the unit tests. `tools/` holds the scripts that are not part
  of the program, such as the release build; run them with
  `uv run python tools/<script>.py`.

## Build and Test Commands

| Task                         | Command                                                         |
| ---------------------------- | --------------------------------------------------------------- |
| Set up the environment       | `uv sync`                                                       |
| Run the tests                | `uv run pytest`                                                 |
| Format Python                | `uv format`                                                     |
| Format Markdown              | `uvx rumdl@<version> fmt .`                                     |
| Lint Markdown                | `uvx rumdl@<version> check .`                                   |
| Build the standalone program | `uv run --isolated --no-editable --group build tools/build.py`  |

## Testing Instructions

- Write the tests with pytest and run them with `uv run pytest`.
- Add a test with every change of behaviour.
- The tests never touch real hardware or outside services. They run against
  the simulator and build the data they need, such as a firmware folder,
  themselves, instead of reading real files from the machine.
- Test a PySide6 GUI on Qt's `offscreen` platform: set
  `os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")` before Qt is
  imported.
- The tests pass on every system the program runs on. Write paths so that each
  system reads them the same way: `/data/out.csv` is absolute on Linux and
  macOS, but not on Windows.

## Code Style

- Annotate types on function signatures and on module- and class-level
  attributes.
- Model fixed sets of values as `enum` members and structured records as
  `dataclasses`.
- Use `pathlib` for paths.
- Open text files with an explicit `encoding="utf-8"`, or in binary mode.
  Without it Python uses the system's code page on Windows, such as GBK on a
  Simplified Chinese system, and a file that reads on one machine fails on
  another.
- Log through the `logging` module, with one logger for the program
  (`logging.getLogger("<package>")`), not with `print`. Write the log file with
  `encoding="utf-8"`. The messages follow [Logging](development.md#logging).

### PySide6

- Keep every Qt import in the GUI package.
- Write the source strings in English and translate them with Qt Linguist:
  `pyside6-lupdate` collects them into an `app_<locale>.ts` file per language,
  and `pyside6-lrelease` compiles each into `app_<locale>.qm`. Make the `.qm`
  files again after every change to a `.ts` file; never edit them. Add a test
  that fails when a string is left untranslated or loses a placeholder.

## Release Build

A program for people who do not develop it is released as a standalone native
program built with [Nuitka](https://nuitka.net/). It starts on a supported
system with nothing else installed: no Python, no Visual C++ Redistributable,
and no other library.

- Build it through a script, `tools/build.py`, with
  `uv run --isolated --no-editable --group build tools/build.py`, never by
  calling Nuitka by hand. `--no-editable` installs the project as files, which
  Nuitka needs to carry the package's metadata, and with it the version,
  into the program (`--include-distribution-metadata=<distribution>`).
  `--isolated` does that in an environment of its own, so `.venv` stays as it
  is. Make the script stop with a message when the project is installed
  editable.
- Build a single file: `--mode=onefile` on Windows and Linux, and
  `--mode=app` on macOS, where the single thing is the `.app` bundle. Depend on
  `Nuitka[onefile]`, whose extra compresses the file.
- Compile with Zig (`--zig`) on every system, whatever other C compiler the
  machine has, so that the same compiler builds every release. Do not switch to
  MSVC, MinGW, gcc, or clang.
- Run Nuitka with `-mcpu=baseline` added to `LDFLAGS` on Windows and Linux.
  Zig builds for the processor of the machine it runs on unless told
  otherwise, and Nuitka tells it the baseline processor only when it compiles,
  not when it links. Zig builds its own runtime, `memcpy` among it, at the
  link, so without the flag a program built on a recent PC uses AVX and dies at
  start, with no window and no log, on a processor without it, such as an
  Intel Pentium or Celeron.
- A GUI program opens no terminal: build it with
  `--windows-console-mode=disable`.
- Name the package data to carry: `--include-package=<package>` and
  `--include-package-data=<package>` for each package. Nuitka leaves some
  files out of package data, such as `.bin` files, so name each of those with
  `--include-data-files=<source>=<target>`, and check the build's
  `Included data file` lines.
- Stamp the version on the program: `--product-version`, `--file-version`,
  and `--macos-app-version`, all read from the package's metadata.
- Keep what the program writes, such as its configuration, its log, and its
  results, beside the executable, never beside its modules. A onefile program
  unpacks itself into a temporary folder that is deleted when it exits, and
  `__file__` points there. Find the executable through `sys.argv[0]` when
  `"__compiled__" in globals()`, and on macOS use the folder that holds the
  `.app`.
- Nuitka does not cross-compile, so build on each system the program runs on.
  A macOS build runs only on the processor of the Mac it was built on.

### Checking a Release

Before a release goes out, check that it is standalone:

- On Windows, every DLL that the program and its unpacked modules load is
  either inside the program or part of Windows. The Universal C Runtime
  (`api-ms-win-crt-*`) is part of Windows, and the Visual C++ runtime DLLs come
  with Python and with packages such as PySide6 and are packed into the
  program.
- The program contains no instructions beyond the baseline processor. Start it
  on the oldest processor available, or count the AVX instructions in its code.
- The program starts on the oldest version of each system it supports, with
  nothing else installed. That version follows from what the dependencies
  require, such as the GUI toolkit; write it down in `docs/development.md`.

A GUI build has no console, so an error before the program sets up its own log
shows nowhere. When a build does not start on some machine, make a diagnostic
copy with `--mode=standalone` and `--force-stderr-spec={PROGRAM_BASE}.err.txt`,
which writes the error to a file beside the executable. The executable is not
signed, so SmartScreen or an antivirus program may also stop it silently.

## Workflow

- Before committing, run `uv format` for Python, then
  `uvx rumdl@<version> fmt .` and `uvx rumdl@<version> check .` for Markdown.
  `uv format` only touches Python, so Markdown needs its own step.

[Back to the README](../README.md)
