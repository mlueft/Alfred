## Stores named panel layouts in a JSON file in Alfred's config folder.
#

import json
import os
from pathlib import Path

layoutsFileName = "layouts.json"


## Returns Alfred's config folder (~/.config/alfred, or below $XDG_CONFIG_HOME).
#  @return Path   the config folder; it may not exist yet
#
def getConfigDir():
    configHome = os.environ.get("XDG_CONFIG_HOME") or Path.home() / ".config"
    return Path(configHome) / "alfred"


## Keeps named layouts (name -> layout text from BUI) and saves them to a JSON file.
#  The file is only created when the first layout is saved.
#  @param  path      JSON file to read and write; default: layouts.json in the config folder
#
class LayoutStore:

    ## Loads the saved layouts from the file, if it exists.
    #  @param  path      JSON file to read and write; None = default path
    #  @return nothing
    #
    def __init__(self, path=None):
        self.path = Path(path) if path else getConfigDir() / layoutsFileName
        self.layouts = {}
        if self.path.exists():
            data = json.loads(self.path.read_text(encoding="utf-8"))
            self.layouts = dict(data.get("layouts", {}))

    ## Returns the names of all saved layouts in the order they were saved.
    #  @return list   the names
    #
    def getNames(self):
        return list(self.layouts)

    ## Returns the layout text of a saved layout.
    #  @param  name   name of the layout
    #  @return str    the layout text, or None if there is no layout with this name
    #
    def getLayout(self, name):
        return self.layouts.get(name)

    ## Returns a name that is not used yet: "Layout 1", "Layout 2", ...
    #  @return str   the new name
    #
    def getNextName(self):
        number = 1
        while f"Layout {number}" in self.layouts:
            number += 1
        return f"Layout {number}"

    ## Saves a layout under a name and writes all layouts to the file.
    #  @param  name      name of the layout (an existing one is overwritten)
    #  @param  layout    layout text from BUI (Screen.layout)
    #  @return nothing
    #
    def save(self, name, layout):
        self.layouts[name] = layout
        self.writeFile()

    ## Deletes a saved layout and writes the remaining layouts to the file.
    #  @param  name   name of the layout to delete
    #  @return True   if the layout was deleted, False if there is no layout with
    #                 this name (then nothing is changed and no file is written)
    #
    def delete(self, name):
        if name not in self.layouts:
            return False
        del self.layouts[name]
        self.writeFile()
        return True

    ## Writes all layouts to the JSON file; creates the folder if needed.
    #  The file is written to a temporary file first, so a crash cannot leave half a file.
    #  @return nothing
    #
    def writeFile(self):
        self.path.parent.mkdir(parents=True, exist_ok=True)
        tempPath = self.path.with_suffix(".tmp")
        text = json.dumps({"layouts": self.layouts}, ensure_ascii=False, indent=2)
        tempPath.write_text(text, encoding="utf-8")
        tempPath.replace(self.path)
