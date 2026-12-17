## The settings dialog: a window of its own for Alfred's settings (so far the
#  sets folder). The folder is chosen with Blender's file browser, which also
#  opens in a window of its own.
#

from blenderui.components import App, Button, Column, Label, Row

from alfred.controller.setController import SetError
from alfred.view.gui.folderDialog import askFolderInWindow, getDialogStart
from alfred.view.gui.setsEditor import addWeakListener

settingsTitle = "Alfred Settings"
settingsSize = (720, 200)
noFolderText = "No sets folder chosen."
closeKey = "escape"


## The settings window. It is built at once but only opened by show().
#  @param  controller   the SetController (sets folder)
#  @param  askFolder    folder dialog function(initialDir) -> path or None;
#                       None = askFolderInWindow
#
class SettingsDialog:

    ## Builds the window content and fills it from the controller; the content
    #  follows every later change of the controller.
    #  @param  controller   the SetController (sets folder)
    #  @param  askFolder    folder dialog function(initialDir) -> path or None;
    #                       None = askFolderInWindow
    #  @return nothing
    #
    def __init__(self, controller, askFolder=None):
        self.controller = controller
        self.askFolder = askFolder or askFolderInWindow
        self.folderLabel = Label("", weight=4)
        self.chooseButton = Button("Choose …", self.chooseFolder, icon="FILE_FOLDER",
                                   description="Choose the folder that holds the sets",
                                   weight=1)
        self.messageLabel = Label("")
        self.closeButton = Button("Close", self.close, weight=1)
        content = Column(
            Label("Sets folder", bold=True),
            Label("Every set is a subfolder of this folder."),
            Row(self.folderLabel, self.chooseButton),
            self.messageLabel,
            Row(Label("", weight=4), self.closeButton),
            padding=12)
        self.app = App(settingsTitle, settingsSize, content)
        self.app.bind(closeKey, lambda: self.close())
        addWeakListener(controller, self.refresh)
        self.refresh()

    ## Opens the window; if it is already open, nothing happens.
    #  @return nothing
    #
    def show(self):
        if self.isOpen():
            return
        self.messageLabel.text = ""
        self.app.open()

    ## Tells whether the window is open.
    #  @return True   if the window is open
    #
    def isOpen(self):
        window = self.app.window
        return window is not None and window.is_open

    ## Closes the window (Close button, Escape); does nothing if it is not open.
    #  @return nothing
    #
    def close(self):
        if self.isOpen():
            self.app.window.close()

    ## Shows the current sets folder.
    #  @return nothing
    #
    def refresh(self):
        folder = self.controller.getSetsFolder()
        self.folderLabel.text = folder or noFolderText
        self.folderLabel.description = folder or ""

    ## Opens the folder dialog (at the current sets folder, or the home folder)
    #  and makes the chosen folder the sets folder. Cancelling changes nothing;
    #  errors are shown in the dialog.
    #  @return nothing
    #
    def chooseFolder(self):
        chosen = self.askFolder(getDialogStart(self.controller))
        if not chosen:
            return
        try:
            self.controller.setSetsFolder(chosen)
        except SetError as error:
            self.messageLabel.text = str(error)
            return
        self.messageLabel.text = ""
