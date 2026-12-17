## Top bar of the main window: the menus File, Set and Help.
#

from blenderui.components import MenuBar, MenuItem
from blenderui.host import quit as quitHost

quitShortcut = "ctrl+q"


## Quits Alfred: closes the window and ends the event loop.
#  @return nothing
#
def quitApp():
    quitHost()


## Creates the top bar with the menus File, Set and Help on the left.
#  Entries for functions that are not implemented yet are disabled; so are the
#  set entries whose function is not given.
#  @param  rightComponents   components shown at the right edge (e.g. the layout selection)
#  @param  onNewSet          function for File > New Set; None = disabled
#  @param  onDuplicateSet    function for Set > Duplicate; None = disabled
#  @param  onSettings        function for File > Settings; None = disabled
#  @return MenuBar           the top bar
#
def createMenuBar(rightComponents=(), onNewSet=None, onDuplicateSet=None, onSettings=None):
    fileMenu = [
        MenuItem("New Set", onNewSet, enabled=onNewSet is not None),
        MenuItem("Import Set …", enabled=False),
        "-",
        MenuItem("Settings …", onSettings, enabled=onSettings is not None),
        "-",
        MenuItem("Quit", quitApp, shortcut="Ctrl Q"),
    ]
    setMenu = [
        MenuItem("Rename …", enabled=False),
        MenuItem("Duplicate", onDuplicateSet, enabled=onDuplicateSet is not None),
        MenuItem("Delete", enabled=False),
        "-",
        MenuItem("Upload to Flipper …", enabled=False),
    ]
    helpMenu = [
        MenuItem("About Alfred", enabled=False),
    ]
    return MenuBar(("File", fileMenu), ("Set", setMenu), ("Help", helpMenu),
                   right=list(rightComponents))
