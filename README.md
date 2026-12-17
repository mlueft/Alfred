# Alfred

Alfred is a desktop application for managing **configuration sets** for the
**Buddy app** on a computer. Buddy is a self-developed app for the
[Flipper Zero](https://flipperzero.one/).

Alfred is written in Python and comes in two variants: a graphical user
interface (`alfred-gui`) and a command line interface (`alfred`). The GUI is
built with [BUI](https://github.com/ppmpreetham/BUI), a standalone UI toolkit
based on the engine that draws Blender's interface. Alfred therefore looks and
works like Blender without Blender being installed.

> **Status:** Early stage. The GUI has its main window with Blender-style
> areas and saveable layouts; the CLI has its framework (shell, `--json`).
> Editing the Buddy configuration is not implemented yet.

## Features

### Configuration sets

A **set** is a set of rules for Buddy: the rules and the actions they use, as
Buddy expects them on the SD card under `apps_data/buddy/`:

| Folder             | Content                                         |
|--------------------|-------------------------------------------------|
| `rules/*.rule`     | rules (one trigger and one action each)         |
| `actions/*.action` | actions (sequence of steps)                     |

Buddy's `settings.conf` is **not** part of a set: it holds Buddy's global
settings (on/off switches), which apply whatever set is on the Flipper.

Alfred manages any number of sets **locally** on the computer, e.g.
"LivingRoom", "Office" or "Test". Each set is a folder with exactly this
structure, so a set can be copied to the SD card unchanged at any time.

### Where sets are stored

All sets live in a **sets folder of your choice**, e.g.
`~/Documents/Buddy-Sets/`:

```
Buddy-Sets/
├── LivingRoom/
│   ├── rules/
│   └── actions/
└── Office/
    ├── rules/
    └── actions/
```

- As long as no folder is chosen, the Sets editor shows a hint and a button
  **Choose Sets Folder …**. Choose the folder with that button, in
  **File > Settings** (see below) or with `alfred folder PATH`; a missing
  folder is created.
- Alfred remembers the path and the active set in its own config file
  `~/.config/alfred/alfred.conf` (created when a folder is chosen).
- Since sets are plain folders with text files, they are easy to back up, copy
  between computers or put under Git version control.

### Example sets

`examples/sets/` contains sets for trying Alfred out; choose this folder (or
better a copy of it) as the sets folder. The tests do not use these sets, so
they may be changed freely:

| Set          | Content                                                        |
|--------------|----------------------------------------------------------------|
| `LivingRoom` | IR remote, evening routine (calendar, idle, startup, `call`, `exit`) |
| `Office`     | countdown with limit, interval, battery, charging, key, sequence |
| `Test`       | edge cases: missing and faulty actions, a step that is not supported yet, an action without steps, Sub-GHz, IR RAW, unknown lines |
| `Empty`      | no rules and no actions                                        |

### User interface

At the top is a fixed **top bar** with the menus File, Set and Help, and the
layout selection at the far right (see below).

Below it, the main window is divided into **areas**, as in Blender. Each area
shows an **editor**: Sets, Rules, Actions, Settings or Info. The editor is
changed with the icon at the left of the area's header.

As in Blender:

- **Drag an edge:** resize areas
- **Drag a corner:** split an area, join it with a neighbour or dock it
- **Ctrl + drag a corner:** swap two areas
- **Right-click an edge or header:** the same functions as a menu
- **Ctrl+Space:** maximize the area under the mouse pointer

Starting layout: Sets on the left, Rules above Actions in the middle, Settings
on the right, Info at the bottom.

### Sets editor

The Sets editor manages the sets in the sets folder:

```
[ set name                         ]
[   +   ] [   ⧉   ] [   ✎   ] [   ×   ]
 LivingRoom   5 rules, 5 actions
 Office       7 rules, 5 actions      ← active set (selected)
 Bare         0 rules, 0 actions   (missing: rules, actions)
```

- The four buttons are equally wide.
- Without a sets folder (none chosen, or the chosen folder no longer exists,
  e.g. a removed drive), the name field and the four buttons are replaced by
  one button **Choose Sets Folder …**. It opens the folder dialog in a window
  of its own, like the settings dialog. The hint below names the missing
  folder.
- **List:** fills the rest of the panel's height; one line per set with its
  number of rules and actions, without icons. A set whose folder structure is incomplete says what is missing. A
  click makes a set the **active set**; its name (only the name) is shown in
  the editor header, and later the Rules and Actions editors show it. Double-click or F2 renames a set in the list.
- **Name field:** shows the name of the active set; enter a name for + or ✎.
- **+ (new):** creates a set with the name in the field as a copy of the
  **template set** (see below). With an empty field or a name that is already
  used, Alfred picks "New Set", "New Set 2" …
- **⧉ (duplicate):** copies the active set ("Office copy", "Office copy 2" …).
- **✎ (rename):** renames the active set to the name in the field.
- **× (delete):** needs two clicks. The first shows "Trash?" (in place of the
  icon), the second moves the set to the system trash. Without a trash (no
  `gio` program), the question is "Delete?" and the set is deleted for good;
  the tooltip of the button says which of the two happens. Escape, selecting
  another set or 3 seconds without a click cancel the question.
- **Names:** letters, digits, spaces, `-` and `_`, at most 31 characters.
  Upper and lower case do not count when comparing names (FAT SD cards), so
  "office" and "Office" cannot exist side by side.
- Errors (e.g. an invalid name) are shown below the buttons, above the list.
- Menu **File > New Set** and **Set > Duplicate** do the same as + and ⧉.

### Rules editor

The Rules editor shows the rules of the **active set** as a table (Blender's
tree list with columns). For now it only shows them; editing comes later.

```
 8 rules, 1 error
 Name                 Trigger                    Action              Limit
 ☑ Christmas          Calendar 18:00 Every day…  Buzz
 ☐ IR RAW 01          IR RAW 12 timings          Buzz
 ⚠ def2               Manual                     No action Teleport
 ☑ Too warm           Temp above 40 °C           Buzz                1/3
```

- One row per rule file, in Buddy's order (by file name). The icon shows
  whether the rule is enabled (☑), disabled (☐) or faulty (⚠).
- **Trigger:** the trigger in short form, e.g. `TIME 07:30`, `Key Up long`,
  `Sequence ^^vvo* 1.5 s`, `RF 433.92 MHz Princeton 123456`.
- **Limit:** runs left and the limit (`Times`/`Left`), e.g. `1/3`.
- **Errors:** Alfred checks the rules like Buddy and shows the same error
  texts: `Bad header`, `Name missing`, `Trigger missing`, `Bad trigger X`,
  `Bad <kind> trigger` (a value is missing or out of range; the values must
  follow `Trigger:` in Buddy's order), `Action missing` and `No action X`. The
  error is shown in the trigger column, or in the action column if the action
  is the problem. (`Bad action X` follows with the actions editor.)
- The editor header shows the number of rules and errors. More than 32 rules
  (Buddy loads at most 32) are reported above the table.
- Without a sets folder, without an active set or without rules, a hint is
  shown instead of the table. Another active set shows its rules at once.

### Template set

Every new set (GUI and `alfred set new`) is a copy of the template set that
comes with Alfred: `alfred/templates/sets/Default/`. It holds the actions
Buddy creates on its first start:

| File                     | Content                                         |
|--------------------------|-------------------------------------------------|
| `actions/buzz.action`    | action "Buzz" (one vibration, used by new rules on the Flipper) |
| `actions/demo.action`    | action "Demo" (backlight, sound, vibration)     |
| `rules/`                 | empty                                           |

Hidden files of the template (e.g. `rules/.gitkeep`) are not copied.

### Settings dialog

**File > Settings …** opens Alfred's settings in a window of its own:

- **Sets folder:** shows the current sets folder. **Choose …** opens Blender's
  file browser in another window "Choose Sets Folder" (Accept takes the
  folder the browser shows; Cancel or closing it changes nothing). Errors are
  shown in the dialog.
- **Close** or Escape closes the dialog. Choosing the menu entry again while
  the dialog is open does not open a second one.

### Saving layouts

The layout selection at the far right of the top bar works like Blender's
data-block selector:

```
[▾] [ layout name ] [+] [×]
```

- **▾ (list):** restores a saved layout and shows its name in the field. The
  entry **Default** always restores the starting layout.
- **Name field:** enter the name for the new layout.
- **+ (plus button):** saves the current arrangement under the name in the
  field. An existing layout with the same name is overwritten. If the field is
  empty or contains "Default", Alfred picks a name ("Layout 1", "Layout 2" …).
- **× (delete button):** deletes the layout named in the field. It needs two
  clicks: the first changes the button to "Delete?", the second deletes the
  layout and restores the starting layout. Pressing Escape, picking another
  layout, saving or editing the name cancels the question; without a second
  click it is cancelled after 3 seconds and the button shows × again.
  "Default" cannot be deleted; the
  button is greyed out then.
- Saved layouts are stored in `~/.config/alfred/layouts.json`. The file is
  created when the first layout is saved.

### Planned

- **Import sets:** take over an existing `apps_data/buddy` folder, e.g. from
  the SD card or from qFlipper
- **Edit rules:** create, edit (trigger depending on its type),
  enable/disable, delete (the Rules editor shows them already)
- **Edit actions:** add, edit, reorder and delete steps; renaming an action
  updates the rules and `call` steps that use it
- **Edit Buddy's global settings:** all switches of `settings.conf`; they are
  not part of a set
- **Validate actions:** show the errors Buddy would report for actions (rules
  are checked already), and `Bad action X` for rules that use a faulty action

### Later

- **Upload a set to the Flipper:** transfer a set via USB directly to
  `/ext/apps_data/buddy/`

### File format

Alfred reads and writes the files in the Flipper format exactly as Buddy
expects them. Buddy's README and source code are authoritative (e.g.
`core/settings.c` for the list of settings).

## Requirements

- **CPython 3.11 or newer**
- An operating system for which BUI provides prebuilt packages (wheels):
  Windows, Linux (x86_64) or macOS
- On Linux, **X11** is supported. Wayland support in BUI is still experimental.

## Installation

```bash
# Change to the project folder
cd Alfred

# Create and activate a virtual environment
python3 -m venv .venv
source .venv/bin/activate        # Windows: .venv\Scripts\activate

# Install Alfred with all dependencies (including blenderui)
pip install -e .
```

`pip install -e .` installs Alfred in development mode: code changes take
effect immediately without reinstalling. It also creates the commands
`alfred` and `alfred-gui` in the virtual environment.

> **Beware of the name clash:** the PyPI package `bui` is a different,
> unrelated project. Alfred needs `blenderui` and always imports `blenderui`,
> never `bui`.

## Running

Alfred comes in two variants. Both use the same data and the same logic (see
[Architecture](#architecture-mvc)).

| Command      | Variant                           |
|--------------|-----------------------------------|
| `alfred-gui` | graphical user interface (BUI)    |
| `alfred`     | command line interface (CLI)      |

Without an activated environment: `.venv/bin/alfred-gui` or `.venv/bin/alfred`.

The GUI also starts with `python Alfred.py`, so in VS Code with the play
button, provided `.venv/bin/python` is selected as interpreter.

On Linux, BUI opens a native X11 window; tkinter is not needed. Under Wayland
this runs through XWayland.

### Command line

The CLI edits **only the Buddy configuration** (sets, rules, actions,
settings). Things that only concern the GUI, such as area layouts, are not
part of it.

It works in two ways:

- **Single commands**, e.g. for scripts: `alfred <command> …`
- **Interactive shell**: `alfred` without a command (or `alfred shell`). The
  same commands apply there without the leading `alfred`; `help` shows the
  help, `exit` or Ctrl+D leaves the shell.

`--json` prints the result as JSON. It may come before or after the command.
Errors are then printed as `{"error": "..."}`.

Exit codes: `0` = success, `1` = error, `2` = wrong usage.

Every function for the Buddy configuration gets its CLI command together
with the GUI. Commands so far:

| Command                              | Effect                                                    |
|--------------------------------------|-----------------------------------------------------------|
| `alfred folder`                      | show the sets folder                                      |
| `alfred folder PATH`                 | choose the sets folder (created if missing)               |
| `alfred sets` / `alfred set list`    | list the sets; `*` marks the active set                   |
| `alfred set new [NAME]`              | create a set from the template set (default name "New Set") |
| `alfred set copy SOURCE [TARGET]`    | duplicate a set (default name "SOURCE copy")              |
| `alfred set rename OLD NEW`          | rename a set                                              |
| `alfred set delete NAME [--permanent]` | move a set to the trash; `--permanent` deletes for good |
| `alfred set use NAME`                | make a set the active set                                 |
| `alfred rules` / `alfred rule list` [`--set NAME`] | list the rules of the active set (or of NAME) with status, trigger, action, limit and errors |

Set names are found regardless of case; names with spaces need quotes
(`alfred set new "Living Room"`). New, copied and renamed sets become the
active set. If no trash is available, `set delete` asks in an interactive
terminal whether to delete for good; otherwise (scripts, `--json`) it fails
with a hint to `--permanent`.

In the rule list, `ST` is `on` (enabled), `off` (disabled) or `!` (faulty);
a summary line counts rules and errors.

```bash
alfred folder ~/Documents/Buddy-Sets
alfred set new Kitchen
alfred --json sets
alfred rules --set Office
```

## Tests

The tests use [pytest](https://pytest.org/). Install it once with the
development extras, then run the whole suite from the project folder:

```bash
pip install -e ".[dev]"
python -m pytest
```

- The tests live in `tests/`, mirroring the package structure
  (`tests/storage/`, `tests/controller/`, `tests/view/cli/`, `tests/view/gui/`).
- Test files and functions use camelCase (`testLayoutStore.py`,
  `testSaveOverwritesExistingName`); `pyproject.toml` configures pytest for
  that.
- Every test runs with a temporary home folder (`tests/conftest.py`), so no
  test can touch the real `~/.config/alfred`.
- Tests that need sets get a copy of the fixed test data in
  `tests/data/sets/` (fixture `testSets`). They never use `examples/sets/`,
  which is meant for trying Alfred out.
- Tests never use the real system trash (fixture `makeTrash`).
- GUI tests run headless (no window opens) and are skipped if `blenderui` is
  not installed.

## GUI programming with BUI

Alfred uses only BUI's **Blender components**:

```python
from blenderui.components import App, Panel, Button  # etc.
```

The interface is built from Blender building blocks such as `App`, `Panel`,
`NumberSlider`, `VectorField`, `Checkbox`, `ColorSwatch` and `Button`.

The other syntaxes BUI offers (tkinter, Qt and Dear ImGui) are **not** used in
Alfred and are not mixed with the Blender components.

The Blender components were chosen because

- they are BUI's native syntax and, according to BUI, complete,
- they give direct access to the Blender style (collapsible panels, draggable
  number fields, etc.).

Examples are in the section on Blender components in
[BUI's README](https://github.com/ppmpreetham/BUI#readme).

## Architecture (MVC)

Alfred follows the **Model-View-Controller** pattern. GUI and CLI are two views
that share model and controllers:

```
  View         view/gui/ (BUI)        view/cli/ (argparse)
                    │                        │
  Controller   controller/   use cases, shared by both views
                    │
  Model        model/        Buddy data, schema, validation
                    │
               storage/      reading and writing files
```

- **Model:** the Buddy data and its rules. Knows neither GUI nor CLI.
- **Controller:** one use case per method, e.g. "rename action". GUI and CLI
  call the same methods for the Buddy configuration. Controllers that only
  concern the GUI (e.g. for layouts) are used by the GUI only.
- **View:** shows data and takes input. CLI commands return plain data; only
  the view turns it into text or JSON.
- **storage:** persistence of the model (Flipper format, sets folder, Alfred
  config).

**Rule:** only `alfred/view/gui/` imports BUI. The CLI therefore also runs
without a display, e.g. over SSH.

## Project structure

```
Alfred/
├── Alfred.py               # starts the GUI (python Alfred.py)
├── pyproject.toml          # package, dependencies, commands, pytest config
├── requirements.txt        # dependencies (blenderui)
├── CLAUDE.md               # project rules for Claude Code
├── TODO.md                 # postponed technical points
├── alfred/
│   ├── __init__.py         # app name and version
│   ├── __main__.py         # python -m alfred = CLI
│   ├── model/
│   │   ├── flipperFormat.py      # reads Flipper format text like the Flipper
│   │   ├── buddyRule.py          # rule files: read, check like Buddy, short texts
│   │   ├── buddyAction.py        # action files: name (more later)
│   │   ├── buddySet.py           # SetSummary: overview of one set
│   │   └── buddySettings.py      # Buddy's global settings.conf: keys, defaults
│   ├── controller/
│   │   ├── layoutController.py   # layouts: list, save, naming rules
│   │   ├── ruleController.py     # rules of a set (checked, with missing actions)
│   │   └── setController.py      # sets: folder, active set, names, create …
│   ├── storage/
│   │   ├── appConfig.py          # alfred.conf (sets folder, active set)
│   │   ├── layoutStore.py        # saved layouts (layouts.json)
│   │   ├── setStore.py           # set folders on disk
│   │   ├── templates.py          # where the template set is
│   │   └── trash.py              # system trash (gio trash)
│   ├── templates/
│   │   └── sets/Default/         # template set for new sets
│   └── view/
│       ├── gui/
│       │   ├── main.py           # entry point alfred-gui
│       │   ├── mainWindow.py     # main window
│       │   ├── menuBar.py        # top bar with the menus
│       │   ├── layoutSelector.py # layout selection (list, name field, plus)
│       │   ├── setsEditor.py     # Sets editor
│       │   ├── rulesEditor.py    # Rules editor (table of the rules)
│       │   ├── settingsDialog.py # settings window (sets folder)
│       │   ├── folderDialog.py   # folder dialog in its own window
│       │   ├── confirmButton.py  # button with a two-click question
│       │   └── workspace.py      # splittable areas (editors, starting layout)
│       └── cli/
│           ├── main.py           # entry point alfred, command registration
│           ├── setCommands.py    # commands folder, set, sets
│           ├── ruleCommands.py   # commands rules, rule list
│           ├── shell.py          # interactive shell
│           └── output.py         # output as text or JSON
├── examples/sets/          # example sets for trying Alfred out
├── tests/                  # pytest tests, mirroring alfred/
│   ├── conftest.py         # temporary HOME, test trash, copy of the test sets
│   ├── data/sets/          # fixed test data (sets); never changed by the tests
│   ├── model/
│   ├── storage/
│   ├── controller/
│   └── view/  (cli/, gui/)
└── README.md
```

## Code conventions

- Comments and identifiers in the code are in **English**.
- Names are written in **camelCase**. This deliberately differs from PEP 8
  (`snake_case`).
- Directly before every class and every function there is a comment block of
  at least three lines in Doxygen style: `##` with a short description, then
  one `@param` line per parameter and one `@return` line, with names and
  descriptions each left-aligned in one column, closed by an empty `#` line.
  Functions without a return value use `@return nothing`; classes list the
  constructor parameters and have no `@return` line.
- Every Python file starts with a module description in the same style
  (`## description`, closed by `#`), not with a `"""` docstring.

```python
## Builds the main window of the application.
#  @param  title    text shown in the title bar
#  @param  size     window size as (width, height) in pixels
#  @return App      the created window
#
def buildMainWindow(title, size):
    ...
```

## Troubleshooting

- **`ImportError` when importing `blenderui`:** check that the virtual
  environment is active and `pip install -e .` was run in it.
- **No window appears on Linux:** check that an X11 session is running. Wayland
  support in BUI is still experimental.

## Distribution

Alfred is distributed **without** BUI. The package contains only Alfred's own
code. BUI is declared as a dependency (`pyproject.toml`, `requirements.txt`)
and installed from PyPI on the user's machine.

Consequently:

- Do not copy any BUI files into the repository or into release archives.
- Do not build single-file packages that embed dependencies (e.g. with
  PyInstaller or Nuitka). They would ship BUI.
- Declare the required BUI version as a dependency, e.g. `blenderui>=0.6.0`.

## Links

- BUI on GitHub: https://github.com/ppmpreetham/BUI

## License

<!-- TODO: choose a license. -->
Not decided yet.

**Note on BUI:** BUI is licensed under the **GPL-3.0-or-later** and is **not**
shipped with Alfred (see [Distribution](#distribution)). Whether a program that
only imports a GPL library falls under the GPL itself is not clearly settled
legally; the Free Software Foundation holds that it does. This should be
checked before publishing under a license that is not GPL-compatible.
