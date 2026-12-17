## The Sets editor: chooses the sets folder and lists, creates, duplicates,
#  renames and deletes sets. The selected set in the list is the active set.
#

import weakref

from blenderui.components import Button, Column, Editor, Label, ListView, Row, TextField

from alfred.controller.setController import SetError
from alfred.view.gui.confirmButton import ConfirmButton
from alfred.view.gui.folderDialog import askFolderInWindow, getDialogStart

noFolderHint = "Choose a sets folder to start."
missingFolderHint = "The sets folder was not found:"
chooseFolderText = "Choose Sets Folder …"
noSetsHint = "No sets yet. Click + to create one."
trashQuestion = "Trash?"
permanentQuestion = "Delete?"
trashTooltip = "Delete the selected set: moves it to the trash (click twice)"
permanentTooltip = ("Delete the selected set for good: there is no trash on this "
                    "system (click twice)")
listRows = 3  # minimum height of the set list in rows; it fills the rest
## Returns the list text of a set: its name with the number of rules and actions.
#  @param  summary   the SetSummary
#  @return str       e.g. "Office   7 rules, 5 actions"
#
def describeSet(summary):
    text = f"{summary.name}   {summary.ruleCount} rules, {summary.actionCount} actions"
    if not summary.isComplete:
        text += "   (missing: " + ", ".join(summary.missing) + ")"
    return text


## Registers a method of an object as listener of the controller without
#  keeping the object alive: once the object is gone, the listener does nothing.
#  @param  controller   the SetController
#  @param  method       bound method without parameters
#  @return nothing
#
def addWeakListener(controller, method):
    reference = weakref.WeakMethod(method)

    ## Calls the method if its object still exists.
    #  @return nothing
    #
    def call():
        target = reference()
        if target is not None:
            target()

    controller.addListener(call)


## Content of one Sets area. All Sets areas share the same SetController.
#  With a sets folder it shows the name field, four equally wide buttons (new,
#  duplicate, rename, delete) and the list; without one (none chosen or not
#  found) only a hint and one button that chooses the sets folder.
#  @param  controller   the SetController
#  @param  schedule     function(ms, fn) for the timeout of the delete question;
#                       None = no timeout
#  @param  askFolder    folder dialog function(initialDir) -> path or None;
#                       None = askFolderInWindow
#
class SetsEditor:

    ## Builds the components and fills them from the controller.
    #  @param  controller   the SetController
    #  @param  schedule     function(ms, fn) for the timeout of the delete question;
    #                       None = no timeout
    #  @param  askFolder    folder dialog function(initialDir) -> path or None;
    #                       None = askFolderInWindow
    #  @return nothing
    #
    def __init__(self, controller, schedule=None, askFolder=None):
        self.controller = controller
        self.askFolder = askFolder or askFolderInWindow
        self.names = []
        self.deleteButton = ConfirmButton("X", self.getDeleteQuestion, self.deleteActiveSet,
                                          schedule)
        self.hintLabel = Label(noFolderHint)
        self.setList = ListView([], 0, rows=listRows, fill=True, on_change=self.selectIndex,
                                on_rename=self.renameAt)
        self.nameField = TextField("", placeholder="Set name")
        self.newButton = Button("", self.createSet, icon="ADD",
                                description="Create a set with the name in the field")
        self.copyButton = Button("", self.duplicateSet, icon="DUPLICATE",
                                 description="Duplicate the selected set")
        self.renameButton = Button("", self.renameSet, icon="GREASEPENCIL",
                                   description="Rename the selected set to the name in the field")
        self.buttons = Row(self.newButton, self.copyButton,
                           self.renameButton, self.deleteButton.button, align=True)
        self.chooseFolderButton = Button(chooseFolderText, self.chooseFolder, icon="FILE_FOLDER",
                                         description="Choose the folder that holds the sets")
        self.messageLabel = Label("")
        self.activeLabel = Label("")
        self.setView = Column(self.nameField, self.buttons, self.chooseFolderButton,
                              self.messageLabel,
                              self.hintLabel, self.setList, padding=8)
        self.body = self.setView
        addWeakListener(controller, self.refresh)
        self.refresh()

    ## Returns the BUI editor for an area.
    #  @return Editor   the editor with the set view
    #
    def createEditor(self):
        return Editor(self.body, header=[self.activeLabel])

    ## Shows the current state of the controller: folder, sets, active set.
    #  Without a sets folder (none chosen or missing), shows a hint and the
    #  choose button instead of the name field and the four buttons.
    #  @return nothing
    #
    def refresh(self):
        folder = self.controller.getSetsFolder()
        hasFolder = self.controller.hasSetsFolder()
        summaries = []
        if hasFolder:
            try:
                summaries = self.controller.listSets()
            except SetError as error:
                self.showMessage(str(error))
        self.names = [summary.name for summary in summaries]
        self.setList.items = [describeSet(summary) for summary in summaries]
        active = self.controller.getActiveSet() if hasFolder else None
        index = self.names.index(active) if active in self.names else -1
        self.setList.set_value(index, notify=False)
        self.nameField.set_value(active or "", notify=False)
        self.activeLabel.text = active or ""
        hasSets = bool(self.names)
        if hasFolder:
            self.hintLabel.text = noSetsHint
        elif folder:
            self.hintLabel.text = f"{missingFolderHint} {folder}"
        else:
            self.hintLabel.text = noFolderHint
        self.hintLabel.visible = not hasSets
        self.setList.visible = hasSets
        self.nameField.visible = hasFolder
        self.buttons.visible = hasFolder
        self.chooseFolderButton.visible = not hasFolder
        self.deleteButton.button.description = (trashTooltip if self.controller.isTrashAvailable()
                                                 else permanentTooltip)
        self.copyButton.enabled = active is not None
        self.renameButton.enabled = active is not None
        self.deleteButton.button.enabled = active is not None
        if active is None:
            self.cancelDelete()

    ## Returns the set names in the order of the list.
    #  @return list   the names (empty without a sets folder)
    #
    def getNames(self):
        return list(self.names)

    ## Shows a message below the buttons (e.g. an error); "" clears it.
    #  @param  text   the message
    #  @return nothing
    #
    def showMessage(self, text):
        self.messageLabel.text = text
        self.messageLabel.description = text  # the full text as tooltip

    ## Runs a controller call; shows its error, or clears the message on success.
    #  @param  action   function without parameters that calls the controller
    #  @return True     if it worked, False if it raised a SetError
    #
    def run(self, action):
        try:
            action()
        except SetError as error:
            self.showMessage(str(error))
            return False
        self.showMessage("")
        return True

    ## Returns the active set or fails with a message for the user.
    #  @return str   the name of the active set (raises SetError if there is none)
    #
    def requireActiveSet(self):
        active = self.controller.getActiveSet()
        if active is None:
            raise SetError("No set selected.")
        return active

    ## Tells whether a set in the list has this name (ignoring case).
    #  @param  name   the name
    #  @return True   if a set has this name
    #
    def isUsedName(self, name):
        return name.casefold() in (existing.casefold() for existing in self.names)

    ## Makes the set at a list position the active set (list selection).
    #  @param  index   position in the list
    #  @return nothing
    #
    def selectIndex(self, index):
        if not 0 <= index < len(self.names):
            return
        self.cancelDelete()
        self.run(lambda: self.controller.setActiveSet(self.names[index]))

    ## Creates a set named as in the name field; with an empty field or a name
    #  that is already used, an automatic name ("New Set", "New Set 2", …).
    #  @return nothing
    #
    def createSet(self):
        name = self.nameField.value.strip()
        if not name or self.isUsedName(name):
            name = None
        self.cancelDelete()
        self.run(lambda: self.controller.createSet(name))

    ## Duplicates the active set.
    #  @return nothing
    #
    def duplicateSet(self):
        self.cancelDelete()
        self.run(lambda: self.controller.duplicateSet(self.requireActiveSet()))

    ## Renames the active set to the name in the name field.
    #  @return nothing
    #
    def renameSet(self):
        self.cancelDelete()
        self.run(lambda: self.controller.renameSet(self.requireActiveSet(),
                                                   self.nameField.value))

    ## Renames the set at a list position (double-click or F2 in the list).
    #  @param  index   position in the list
    #  @param  name    the new name
    #  @return nothing
    #
    def renameAt(self, index, name):
        if not 0 <= index < len(self.names):
            return
        self.cancelDelete()
        if not self.run(lambda: self.controller.renameSet(self.names[index], name)):
            message = self.messageLabel.text
            self.refresh()  # the list shows the old name again
            self.showMessage(message)

    ## Returns the question for deleting the active set.
    #  @return str    "Trash?" or, without a trash, "Delete?";
    #                 None if there is no active set
    #
    def getDeleteQuestion(self):
        if self.controller.getActiveSet() is None:
            return None
        return trashQuestion if self.controller.isTrashAvailable() else permanentQuestion

    ## Deletes the active set (second click on the delete button).
    #  @return nothing
    #
    def deleteActiveSet(self):
        permanent = not self.controller.isTrashAvailable()
        self.run(lambda: self.controller.deleteSet(self.requireActiveSet(), permanent))

    ## Cancels a pending delete question.
    #  @return nothing
    #
    def cancelDelete(self):
        self.deleteButton.cancel()

    ## Opens the folder dialog in its own window (at the current sets folder, or
    #  the home folder) and makes the chosen folder the sets folder.
    #  Cancelling changes nothing; errors are shown below the button.
    #  @return nothing
    #
    def chooseFolder(self):
        self.cancelDelete()
        folder = self.askFolder(getDialogStart(self.controller))
        if folder:
            self.run(lambda: self.controller.setSetsFolder(folder))


## Creates the Sets editors for the areas and keeps track of them, so that
#  pending deletes can be cancelled and menu commands reach all of them.
#  Each editor refreshes itself after every change of the controller.
#  @param  controller   the SetController
#  @param  schedule     function(ms, fn) for the timeout of the delete question;
#                       None = no timeout
#  @param  askFolder    folder dialog function(initialDir) -> path or None;
#                       None = askFolderInWindow
#
class SetsEditorFactory:

    ## Remembers controller and schedule; no editor exists yet.
    #  @param  controller   the SetController
    #  @param  schedule     function(ms, fn) for the timeout of the delete question;
    #                       None = no timeout
    #  @param  askFolder    folder dialog function(initialDir) -> path or None;
    #                       None = askFolderInWindow
    #  @return nothing
    #
    def __init__(self, controller, schedule=None, askFolder=None):
        self.controller = controller
        self.schedule = schedule
        self.askFolder = askFolder or askFolderInWindow
        self.editors = weakref.WeakSet()

    ## Creates the editor for one area (called by BUI's Screen).
    #  @param  area     the BUI area that will show the editor
    #  @return Editor   the Sets editor
    #
    def __call__(self, area):
        editor = SetsEditor(self.controller, self.schedule, self.askFolder)
        self.editors.add(editor)
        return editor.createEditor()

    ## Returns the Sets editors of the areas that still exist.
    #  @return list   the SetsEditor objects
    #
    def getEditors(self):
        return list(self.editors)

    ## Refreshes all Sets editors.
    #  @return nothing
    #
    def refreshAll(self):
        for editor in self.getEditors():
            editor.refresh()

    ## Cancels the pending delete questions of all Sets editors.
    #  @return nothing
    #
    def cancelDeletes(self):
        for editor in self.getEditors():
            editor.cancelDelete()

    ## Runs a controller call; shows its error in all Sets editors.
    #  @param  action   function without parameters that calls the controller
    #  @return nothing
    #
    def run(self, action):
        self.cancelDeletes()
        try:
            action()
        except SetError as error:
            message = str(error)
        else:
            message = ""
        for editor in self.getEditors():
            editor.showMessage(message)

    ## Creates a set with an automatic name (menu File > New Set).
    #  Errors are shown in all Sets editors.
    #  @return nothing
    #
    def newSet(self):
        self.run(self.controller.createSet)

    ## Duplicates the active set (menu Set > Duplicate).
    #  Errors are shown in all Sets editors.
    #  @return nothing
    #
    def duplicateActiveSet(self):

        ## Duplicates the active set or reports that there is none.
        #  @return nothing (raises SetError without an active set)
        #
        def duplicate():
            active = self.controller.getActiveSet()
            if active is None:
                raise SetError("No set selected.")
            self.controller.duplicateSet(active)

        self.run(duplicate)
