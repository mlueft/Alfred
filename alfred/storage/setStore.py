## The sets folder on disk: one subfolder per set with the folders rules/ and
#  actions/ of apps_data/buddy/. Buddy's global settings (settings.conf) are not
#  part of a set.
#  The store checks no names; that is the job of the set controller.
#

import shutil
from pathlib import Path

from alfred.model.buddySet import SetSummary
from alfred.storage.trash import Trash

rulesDirName = "rules"
actionsDirName = "actions"
ruleFileExt = ".rule"
actionFileExt = ".action"


## Counts the files with an extension in a folder.
#  @param  folder      the folder (Path)
#  @param  extension   the extension including the dot, e.g. ".rule"
#  @return int         the number of files; 0 if the folder does not exist
#
def countFiles(folder, extension):
    if not folder.is_dir():
        return 0
    return sum(1 for entry in folder.iterdir()
               if entry.is_file() and entry.suffix == extension)


## Lists, creates, copies, renames and deletes the set folders in a sets folder.
#  @param  folder   the sets folder (str or Path)
#  @param  trash    the Trash used for deleting; None = the system trash
#
class SetStore:

    ## Remembers the sets folder; nothing is read or created yet.
    #  @param  folder   the sets folder (str or Path)
    #  @param  trash    the Trash used for deleting; None = the system trash
    #  @return nothing
    #
    def __init__(self, folder, trash=None):
        self.folder = Path(folder)
        self.trash = trash or Trash()

    ## Returns the sets folder.
    #  @return Path   the folder path
    #
    def getFolder(self):
        return self.folder

    ## Tells whether the sets folder exists as a folder.
    #  @return True   if it exists and is a folder
    #
    def exists(self):
        return self.folder.is_dir()

    ## Returns the names of all sets: the subfolders that do not start with ".".
    #  @return list   the names, sorted case-insensitively; empty if the sets
    #                 folder does not exist
    #
    def getNames(self):
        if not self.exists():
            return []
        names = [entry.name for entry in self.folder.iterdir()
                 if entry.is_dir() and not entry.name.startswith(".")]
        return sorted(names, key=lambda name: (name.casefold(), name))

    ## Finds a set by name, ignoring upper and lower case.
    #  @param  name   the name to look for
    #  @return str    the name as stored on disk, or None if there is no such set
    #
    def findName(self, name):
        wanted = name.casefold()
        for existing in self.getNames():
            if existing.casefold() == wanted:
                return existing
        return None

    ## Counts the rules and actions of a set and checks its folder structure.
    #  @param  name         the exact name of an existing set
    #  @return SetSummary   the overview of the set
    #
    def summarize(self, name):
        folder = self.folder / name
        rules = folder / rulesDirName
        actions = folder / actionsDirName
        missing = []
        if not rules.is_dir():
            missing.append(rulesDirName)
        if not actions.is_dir():
            missing.append(actionsDirName)
        return SetSummary(name, countFiles(rules, ruleFileExt),
                          countFiles(actions, actionFileExt), tuple(missing))

    ## Reads the files with an extension from a folder of a set, as Buddy lists
    #  them: regular files whose name ends with the extension (and is longer),
    #  sorted by name with upper case before lower case.
    #  @param  name        the exact name of an existing set
    #  @param  dirName     the folder inside the set, e.g. rulesDirName
    #  @param  extension   the extension including the dot, e.g. ".rule"
    #  @return list        (fileName, text) pairs; text is None if the file cannot
    #                      be read; empty if the folder does not exist
    #
    def readFiles(self, name, dirName, extension):
        folder = self.folder / name / dirName
        if not folder.is_dir():
            return []
        files = []
        for entry in folder.iterdir():
            if (not entry.is_file() or len(entry.name) <= len(extension)
                    or not entry.name.endswith(extension)):
                continue
            try:
                text = entry.read_text(encoding="utf-8", errors="replace")
            except OSError:
                text = None
            files.append((entry.name, text))
        return sorted(files, key=lambda item: item[0].encode("utf-8"))

    ## Creates a new set: a copy of a template set, or empty rules/ and actions/
    #  folders.
    #  Hidden files of the template (e.g. .gitkeep) are not copied; missing
    #  rules/ and actions/ folders are created. Creates the sets folder if it
    #  does not exist.
    #  @param  name       the name of the new set
    #  @param  template   folder of the template set (str or Path); None = empty set
    #  @return nothing    (raises FileExistsError if the folder exists,
    #                     FileNotFoundError if the template is missing; then no
    #                     set folder is created)
    #
    def create(self, name, template=None):
        folder = self.folder / name
        if folder.exists():
            raise FileExistsError(name)
        if template is not None and not Path(template).is_dir():
            raise FileNotFoundError(str(template))
        self.folder.mkdir(parents=True, exist_ok=True)
        if template is None:
            folder.mkdir()
        else:
            shutil.copytree(template, folder, ignore=shutil.ignore_patterns(".*"))
        (folder / rulesDirName).mkdir(exist_ok=True)
        (folder / actionsDirName).mkdir(exist_ok=True)

    ## Copies a set with all its files.
    #  @param  source    the exact name of an existing set
    #  @param  target    the name of the copy
    #  @return nothing   (raises FileNotFoundError if source is missing,
    #                    FileExistsError if target exists)
    #
    def copy(self, source, target):
        if not (self.folder / source).is_dir():
            raise FileNotFoundError(source)
        shutil.copytree(self.folder / source, self.folder / target)  # FileExistsError

    ## Renames a set; a change of upper and lower case only is allowed.
    #  @param  oldName   the exact name of an existing set
    #  @param  newName   the new name
    #  @return nothing   (raises FileNotFoundError if oldName is missing,
    #                    FileExistsError if another set has the new name)
    #
    def rename(self, oldName, newName):
        old = self.folder / oldName
        if not old.is_dir():
            raise FileNotFoundError(oldName)
        if oldName == newName:
            return
        if oldName.casefold() == newName.casefold():
            # case only: go through a temporary name (case-insensitive file systems)
            temporary = self.folder / f".{oldName}.renaming"
            old.rename(temporary)
            temporary.rename(self.folder / newName)
            return
        if self.findName(newName) is not None or (self.folder / newName).exists():
            raise FileExistsError(newName)
        old.rename(self.folder / newName)

    ## Tells whether sets can be moved to the trash.
    #  @return True   if the trash is available
    #
    def isTrashAvailable(self):
        return self.trash.isAvailable()

    ## Moves a set to the trash.
    #  @param  name   the exact name of an existing set
    #  @return True   if it was moved, False if the trash failed (the set stays)
    #
    def moveToTrash(self, name):
        return self.trash.moveToTrash(self.folder / name)

    ## Deletes a set with all its files for good.
    #  @param  name      the exact name of an existing set
    #  @return nothing   (raises FileNotFoundError if the set is missing)
    #
    def deletePermanently(self, name):
        folder = self.folder / name
        if not folder.is_dir():
            raise FileNotFoundError(name)
        shutil.rmtree(folder)
