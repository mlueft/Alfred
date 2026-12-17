# Project rules for Alfred

These rules apply in addition to the global rules in `~/.claude/CLAUDE.md`.
README.md describes the project in detail; this file holds the decisions that
must be followed.

## Purpose and scope

- Alfred manages **configuration sets** for **Buddy**, the user's own app for
  the Flipper Zero (Momentum firmware). Uploading a set to the Flipper comes
  later.
- Buddy's source code is in `/home/work/Documents/Buddy`. It is a **read-only
  reference** for the file formats: never change anything there.
- Buddy's README and source code are authoritative for the file formats. If
  they disagree, the source code wins (e.g. `core/settings.c` lists 22
  settings keys, the README example only 13).

## Language

- **Everything is in English:** code, comments, identifiers, GUI texts, CLI
  commands and help texts, README.md and this file.
- Talk to the user in the language they write in (usually German).

## Technology

- Python 3.11 or newer.
- GUI toolkit: **BUI**, PyPI package and import name `blenderui`. Never
  `pip install bui` or `import bui` in Alfred's code (that is an unrelated
  project on PyPI).
- In the GUI, use **only BUI's Blender components** (`blenderui.components`).
  No tkinter, Qt or Dear ImGui syntax.
- BUI is **never shipped** with Alfred: it is only a dependency. No vendored
  BUI files, no single-file builds (PyInstaller, Nuitka) that embed it.
- Development happens in the virtual environment `.venv` in the project
  folder. Alfred is installed there with `pip install -e .`.

## Architecture (MVC)

- Layers: `alfred/model/`, `alfred/controller/`, `alfred/storage/`,
  `alfred/view/gui/`, `alfred/view/cli/`.
- **Only `alfred/view/gui/` imports BUI.** The CLI must run without BUI and
  without a display.
- GUI and CLI share model and controllers for the Buddy configuration.
  Controllers that only concern the GUI (e.g. `layoutController`) are used by
  the GUI only.
- Business logic belongs in model and controllers, never in a view.

## CLI

- Command name: `alfred` (also `python -m alfred`).
- Single commands **and** an interactive shell (`alfred` without a command,
  or `alfred shell`).
- Output as text or as JSON with `--json` (allowed before or after the
  command). Errors as `{"error": "..."}` in JSON mode.
- Exit codes: 0 = success, 1 = error, 2 = wrong usage.
- Built with `argparse` (standard library only).
- The CLI edits **only the Buddy configuration**. Nothing that only concerns
  the GUI (e.g. no layout commands).
- Commands return plain data; `view/cli/output.py` turns it into text or JSON.
- **Every new function for the Buddy configuration gets its CLI command in the
  same step** as the GUI (now and for all future extensions).

## GUI

- Command name: `alfred-gui`; `python Alfred.py` also starts the GUI.
- Blender-style **areas**: splittable, with a selectable editor per area
  (Sets, Rules, Actions, Settings, Info).
- A fixed **top bar** (BUI `MenuBar`) with the menus File, Set and Help. The
  layout selection (list, name field, plus button, delete button) sits at
  the **far right**. Deleting a layout needs two clicks ("Delete?"); the
  question is cancelled by Escape or after 3 seconds, and the button text
  reverts.
- The layout entry "Default" is reserved and always restores the starting
  layout.
- Menu entries for functions that do not exist yet are shown **disabled**.
- Tables (several columns) use BUI's Blender **`TreeView`** with column
  headers (`set("headers", ...)`) and `TreeItem.set_values(...)`, not Qt's
  `QTableView`.
- The **Rules editor** only shows the rules of the active set (no editing
  yet). Rules are checked like Buddy (`core/rule.c`), with Buddy's error texts.

## Data and storage

- Sets live in a **sets folder chosen by the user**: one subfolder per set
  with the folders `rules/` and `actions/` of `apps_data/buddy/`.
- Buddy's `settings.conf` is **not part of a set**: it holds Buddy's global
  settings. Sets, the template and the example sets contain no `settings.conf`.
- Set names: letters, digits, spaces, `-` and `_`, at most 31 characters;
  names are compared case-insensitively (FAT SD cards).
- Deleting a set moves it to the system trash (`gio trash`). If no trash is
  available, Alfred asks whether to delete it for good (CLI: `--permanent`).
- The sets folder is chosen in the **settings dialog** (File > Settings, a
  window of its own). Without a sets folder (none chosen or missing), the Sets
  editor shows a hint and, instead of its four buttons, one button that opens
  the same folder dialog (no start dialog).
- New sets are copies of the **template set** `alfred/templates/sets/Default/`
  (Buddy's first-start actions Buzz and Demo, no rules).
- Alfred's own config lives in `~/.config/alfred/` (`layouts.json`, later
  `alfred.conf`). Only the running program writes there. During development,
  do not create or change files there; tests use temporary paths.

## Tests

The global rules for writing tests apply. In this project:

- pytest; run the suite with `.venv/bin/python -m pytest` from the project
  folder. Install with `pip install -e ".[dev]"`.
- Tests live in `tests/`, mirroring `alfred/` (e.g.
  `tests/storage/testLayoutStore.py` for `alfred/storage/layoutStore.py`). camelCase file and function names;
  the comment-block rule applies to tests too.
- `tests/conftest.py` redirects HOME and XDG_CONFIG_HOME to a temporary
  folder for every test. Never weaken this; tests must not touch real user data.
- Tests never use the real system trash: use the `makeTrash` fixture
  (conftest.py). Tests that need sets use the `testSets` fixture, a copy of
  the fixed test data in `tests/data/sets/`. Tests never use `examples/sets/`:
  those sets are for trying Alfred out and may be changed at any time.
- CLI tests call `main([...])` or `runCommand(...)` directly and check text,
  JSON and exit codes. `testCliDoesNotImportBui` guards the MVC rule.
- GUI tests are headless (`App.render_raster`); a component must be part of
  the rendered window to receive events. Check state (editors, values), not
  pixels.
- To prove that tests for already existing code can fail, run them against
  deliberately broken copies of the code (mutations) in the scratchpad, never
  by breaking the project itself.

## Working on this project

- Keep README.md up to date with every change (features, structure, usage).
- Test GUI changes headlessly (`App.render_raster`) and check the rendered
  image; also start the real window briefly. Test scripts and screenshots go
  to the scratchpad, not into the project.
