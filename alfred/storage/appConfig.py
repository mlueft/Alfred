## Alfred's own settings (alfred.conf): sets folder and active set.
#  The file is an INI file with the section [alfred]; it is only created when a
#  value is stored for the first time.
#

import configparser
from pathlib import Path

from alfred.storage.layoutStore import getConfigDir

configFileName = "alfred.conf"
configSection = "alfred"


## Reads and writes Alfred's settings file.
#  A missing or unreadable file counts as empty.
#  @param  path   INI file to read and write; None = alfred.conf in the config folder
#
class AppConfig:

    ## Reads the file if it exists.
    #  @param  path   INI file to read and write; None = alfred.conf in the config folder
    #  @return nothing
    #
    def __init__(self, path=None):
        self.path = Path(path) if path else getConfigDir() / configFileName
        self.parser = configparser.ConfigParser(interpolation=None)
        self.parser.optionxform = str  # keep the case of the keys
        try:
            self.parser.read(self.path, encoding="utf-8")
        except configparser.Error:
            self.parser = configparser.ConfigParser(interpolation=None)
            self.parser.optionxform = str
        if not self.parser.has_section(configSection):
            self.parser.add_section(configSection)

    ## Returns the path of the settings file.
    #  @return Path   the file path
    #
    def getPath(self):
        return self.path

    ## Returns the stored sets folder.
    #  @return str    the folder path, or None if none is stored
    #
    def getSetsFolder(self):
        return self.parser.get(configSection, "setsFolder", fallback=None)

    ## Stores the sets folder and writes the file.
    #  @param  folder   the folder path (str or Path)
    #  @return nothing
    #
    def setSetsFolder(self, folder):
        self.parser.set(configSection, "setsFolder", str(folder))
        self.writeFile()

    ## Returns the name of the stored active set.
    #  @return str    the set name, or None if none is stored
    #
    def getActiveSet(self):
        return self.parser.get(configSection, "activeSet", fallback=None)

    ## Stores the active set and writes the file.
    #  @param  name   the set name; None removes the entry
    #  @return nothing
    #
    def setActiveSet(self, name):
        if name is None:
            self.parser.remove_option(configSection, "activeSet")
        else:
            self.parser.set(configSection, "activeSet", name)
        self.writeFile()

    ## Writes all values to the file; creates the folder if needed.
    #  @return nothing
    #
    def writeFile(self):
        self.path.parent.mkdir(parents=True, exist_ok=True)
        temporary = self.path.with_name(self.path.name + ".tmp")
        with open(temporary, "w", encoding="utf-8") as file:
            self.parser.write(file)
        temporary.replace(self.path)
