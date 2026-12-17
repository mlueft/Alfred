## The folder dialog: Blender's file browser in a window of its own, used to
#  choose the sets folder (settings dialog and Sets editor).
#

from pathlib import Path

from blenderui import filebrowser

folderDialogTitle = "Choose Sets Folder"


## Asks for a folder with Blender's file browser in its own window and waits
#  for the answer.
#  @param  initialDir   the folder the browser starts in
#  @return str          the chosen folder, or None if the dialog was cancelled
#
def askFolderInWindow(initialDir):
    return filebrowser.ask("directory", title=folderDialogTitle, initialdir=initialDir)


## Returns the folder the folder dialog starts in.
#  @param  controller   the SetController
#  @return str          the sets folder if it exists, otherwise the home folder
#
def getDialogStart(controller):
    folder = controller.getSetsFolder()
    return folder if folder and Path(folder).is_dir() else str(Path.home())
