## Set management for GUI and CLI: sets folder, active set, naming rules and
#  creating, copying, renaming and deleting sets.
#

import re
from pathlib import Path

from alfred.storage.setStore import SetStore
from alfred.storage.templates import getTemplateSetFolder
from alfred.storage.trash import Trash

maxNameLength = 31
newSetName = "New Set"
copySuffix = " copy"
deletedToTrash = "trash"
deletedPermanently = "permanent"

# letters, digits, "_" (all in \w), spaces and "-"
namePattern = re.compile(r"[\w -]+")


## Error of a set operation that is reported to the user.
#  @param  message   text that describes what went wrong
#
class SetError(Exception):
    pass


## The trash is not available; the caller must ask whether to delete for good.
#  @param  message   text that describes what went wrong
#
class TrashUnavailableError(SetError):
    pass


## Manages the sets in the sets folder stored in Alfred's config.
#  Listeners are called after every change (folder, sets, active set).
#  @param  config     the AppConfig with the sets folder and the active set
#  @param  trash      the Trash used for deleting; None = the system trash
#  @param  template   folder of the template set for new sets; None = the
#                     template shipped with Alfred
#
class SetController:

    ## Remembers config, trash and template; nothing is read or written yet.
    #  @param  config     the AppConfig with the sets folder and the active set
    #  @param  trash      the Trash used for deleting; None = the system trash
    #  @param  template   folder of the template set for new sets; None = the
    #                     template shipped with Alfred
    #  @return nothing
    #
    def __init__(self, config, trash=None, template=None):
        self.config = config
        self.trash = trash or Trash()
        self.template = Path(template) if template else getTemplateSetFolder()
        self.listeners = []

    ## Registers a function that is called after every change.
    #  @param  listener   function without parameters
    #  @return nothing
    #
    def addListener(self, listener):
        self.listeners.append(listener)

    ## Calls all listeners.
    #  @return nothing
    #
    def notify(self):
        for listener in list(self.listeners):
            listener()

    ## Returns the store for the chosen sets folder.
    #  @return SetStore   the store (raises SetError if no sets folder is chosen)
    #
    def getStore(self):
        folder = self.config.getSetsFolder()
        if not folder:
            raise SetError("No sets folder chosen.")
        return SetStore(folder, self.trash)

    ## Returns the sets folder.
    #  @return str    the folder path, or None if none is chosen
    #
    def getSetsFolder(self):
        return self.config.getSetsFolder() or None

    ## Tells whether a sets folder is chosen and exists as a folder.
    #  @return True   if the chosen sets folder exists; False if none is chosen
    #                 or it is missing (e.g. a removed drive)
    #
    def hasSetsFolder(self):
        folder = self.getSetsFolder()
        return bool(folder) and Path(folder).is_dir()

    ## Chooses the sets folder and stores it; a missing folder is created.
    #  The active set is kept only if the new folder has a set with its name.
    #  @param  folder   the folder path (str or Path); "~" is expanded
    #  @return str      the absolute folder path that was stored
    #                   (raises SetError if folder is empty or is a file)
    #
    def setSetsFolder(self, folder):
        text = str(folder).strip()
        if not text:
            raise SetError("The folder path is empty.")
        path = Path(text).expanduser().absolute()
        if path.exists() and not path.is_dir():
            raise SetError(f"{path} is not a folder.")
        try:
            path.mkdir(parents=True, exist_ok=True)
        except OSError as error:
            raise SetError(f"Cannot create {path}: {error.strerror or error}") from error
        active = self.config.getActiveSet()
        self.config.setSetsFolder(path)
        if active is not None:
            self.config.setActiveSet(SetStore(path, self.trash).findName(active))
        self.notify()
        return str(path)

    ## Returns an overview of all sets in the sets folder.
    #  @return list   SetSummary objects sorted by name (case-insensitively)
    #                 (raises SetError if no sets folder is chosen)
    #
    def listSets(self):
        store = self.getStore()
        return [store.summarize(name) for name in store.getNames()]

    ## Checks a name for a new or renamed set.
    #  @param  name      the name; spaces at both ends are removed
    #  @param  ignore    name of a set that may have the same name (for renaming)
    #  @return str       the cleaned name (raises SetError if it is empty, too long,
    #                    contains other characters than letters, digits, spaces,
    #                    "-" and "_", or another set has it, ignoring case)
    #
    def validateName(self, name, ignore=None):
        cleaned = (name or "").strip()
        if not cleaned:
            raise SetError("The name is empty.")
        if len(cleaned) > maxNameLength:
            raise SetError(f"The name is longer than {maxNameLength} characters.")
        if not namePattern.fullmatch(cleaned):
            raise SetError("The name may only contain letters, digits, spaces, '-' and '_'.")
        existing = self.getStore().findName(cleaned)
        if existing is not None and (ignore is None or existing.casefold() != ignore.casefold()):
            raise SetError(f'A set named "{existing}" already exists.')
        return cleaned

    ## Finds an existing set, ignoring upper and lower case.
    #  @param  name   the set name; spaces at both ends are removed
    #  @return str    the name as stored on disk (raises SetError if there is no
    #                 such set or no sets folder is chosen)
    #
    def resolveName(self, name):
        cleaned = (name or "").strip()
        existing = self.getStore().findName(cleaned) if cleaned else None
        if existing is None:
            raise SetError(f'There is no set named "{cleaned}".')
        return existing

    ## Returns the first free name "<base>", "<base> 2", "<base> 3", …
    #  The base is shortened so that the name fits into 31 characters.
    #  @param  base     the wanted name
    #  @param  suffix   text between base and number, e.g. " copy"
    #  @return str      the free name
    #
    def findFreeName(self, base, suffix=""):
        store = self.getStore()
        number = 1
        while True:
            ending = suffix + ("" if number == 1 else f" {number}")
            name = base[:maxNameLength - len(ending)].rstrip() + ending
            if store.findName(name) is None:
                return name
            number += 1

    ## Creates a new set as a copy of the template set and makes it the active set.
    #  @param  name   the name; None = "New Set", "New Set 2", … (first free one)
    #  @return str    the name of the new set (raises SetError on an invalid name)
    #
    def createSet(self, name=None):
        store = self.getStore()
        name = self.findFreeName(newSetName) if name is None else self.validateName(name)
        try:
            store.create(name, self.template)
        except OSError as error:
            raise SetError(f'Cannot create "{name}": {error.strerror or error}') from error
        self.config.setActiveSet(name)
        self.notify()
        return name

    ## Copies a set and makes the copy the active set.
    #  @param  source   name of an existing set
    #  @param  target   name of the copy; None = "<source> copy", "<source> copy 2",
    #                   … (shortened so that it fits into 31 characters)
    #  @return str      the name of the copy (raises SetError if source is missing
    #                   or target is invalid)
    #
    def duplicateSet(self, source, target=None):
        source = self.resolveName(source)
        if target is None:
            target = self.findFreeName(source, copySuffix)
        else:
            target = self.validateName(target)
        try:
            self.getStore().copy(source, target)
        except OSError as error:
            raise SetError(f'Cannot copy "{source}": {error.strerror or error}') from error
        self.config.setActiveSet(target)
        self.notify()
        return target

    ## Renames a set; the active set follows the new name.
    #  @param  oldName   name of an existing set
    #  @param  newName   the new name (a change of upper and lower case only is allowed)
    #  @return str       the new name (raises SetError if oldName is missing or
    #                    newName is invalid)
    #
    def renameSet(self, oldName, newName):
        oldName = self.resolveName(oldName)
        newName = self.validateName(newName, ignore=oldName)
        active = self.getActiveSet()
        try:
            self.getStore().rename(oldName, newName)
        except OSError as error:
            raise SetError(f'Cannot rename "{oldName}": {error.strerror or error}') from error
        if active == oldName:
            self.config.setActiveSet(newName)
        self.notify()
        return newName

    ## Tells whether sets can be moved to the trash.
    #  @return True   if the trash is available
    #
    def isTrashAvailable(self):
        return self.trash.isAvailable()

    ## Deletes a set: moves it to the trash, or deletes it for good.
    #  If it was the active set, there is no active set afterwards.
    #  @param  name        name of an existing set
    #  @param  permanent   True = delete for good without the trash
    #  @return str         deletedToTrash or deletedPermanently (raises
    #                      TrashUnavailableError if permanent is False and the trash
    #                      is not available, SetError if the set is missing or the
    #                      trash failed; the set then stays)
    #
    def deleteSet(self, name, permanent=False):
        name = self.resolveName(name)
        store = self.getStore()
        active = self.getActiveSet()
        if permanent:
            try:
                store.deletePermanently(name)
            except OSError as error:
                raise SetError(f'Cannot delete "{name}": {error.strerror or error}') from error
            method = deletedPermanently
        else:
            if not store.isTrashAvailable():
                raise TrashUnavailableError(
                    f'The trash is not available; "{name}" can only be deleted for good.')
            if not store.moveToTrash(name):
                raise SetError(f'Cannot move "{name}" to the trash.')
            method = deletedToTrash
        if active == name:
            self.config.setActiveSet(None)
        self.notify()
        return method

    ## Returns the active set.
    #  @return str    its name, or None if none is chosen or it no longer exists
    #
    def getActiveSet(self):
        active = self.config.getActiveSet()
        folder = self.config.getSetsFolder()
        if not active or not folder:
            return None
        return SetStore(folder, self.trash).findName(active)

    ## Makes a set the active set and stores it.
    #  @param  name   name of an existing set; None = no active set
    #  @return str    the name as stored on disk, or None (raises SetError if
    #                 there is no such set)
    #
    def setActiveSet(self, name):
        resolved = None if name is None else self.resolveName(name)
        self.config.setActiveSet(resolved)
        self.notify()
        return resolved
