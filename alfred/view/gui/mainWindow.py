## Main window of Alfred.
#

from blenderui.components import App

from alfred import appName
from alfred.controller.layoutController import LayoutController
from alfred.controller.ruleController import RuleController
from alfred.controller.setController import SetController
from alfred.storage.appConfig import AppConfig
from alfred.storage.layoutStore import LayoutStore
from alfred.view.gui.layoutSelector import LayoutSelector, cancelKey
from alfred.view.gui.menuBar import createMenuBar, quitApp, quitShortcut
from alfred.view.gui.rulesEditor import RulesEditorFactory
from alfred.view.gui.setsEditor import SetsEditorFactory
from alfred.view.gui.settingsDialog import SettingsDialog
from alfred.view.gui.workspace import createWorkspace

defaultSize = (1280, 800)


## Runs a function once after a delay on the app's window.
#  Does nothing while the window is not open (e.g. in headless tests).
#  @param  app   the BUI app (main window)
#  @param  ms    delay in milliseconds
#  @param  fn    function without parameters to run
#  @return True  if fn was scheduled, False if the window is not open
#
def scheduleOnWindow(app, ms, fn):
    if app.window is None:
        return False
    app.window.after(ms, fn)
    return True


## Creates the main window: top bar with menus and layout selection, workspace below.
#  Escape cancels pending delete questions (layout and sets); they also time out
#  by themselves.
#  @param  title           text shown in the title bar
#  @param  size            window size as (width, height) in pixels
#  @param  layoutStore     where saved layouts are kept; None = layouts.json in the config folder
#  @param  setController   the SetController; None = one for alfred.conf in the config folder
#  @param  askFolder       folder dialog of the settings dialog and the Sets editors,
#                          function(initialDir) -> path or None; None = Blender's file
#                          browser in its own window
#  @return App             the main window; its attribute setsFactory holds the
#                          SetsEditorFactory of the Sets areas, rulesFactory the
#                          RulesEditorFactory of the Rules areas, settingsDialog
#                          the SettingsDialog (File > Settings)
#
def createMainWindow(title=appName, size=defaultSize, layoutStore=None, setController=None,
                     askFolder=None):

    ## Runs a function once after a delay on the main window (for timeouts).
    #  @param  ms     delay in milliseconds
    #  @param  fn     function without parameters to run
    #  @return bool   True if fn was scheduled
    #
    def schedule(ms, fn):
        return scheduleOnWindow(mainWindow, ms, fn)

    setController = setController or SetController(AppConfig())
    setsFactory = SetsEditorFactory(setController, schedule, askFolder)
    settingsDialog = SettingsDialog(setController, askFolder)
    rulesFactory = RulesEditorFactory(RuleController(setController))
    workspace = createWorkspace(setsFactory, rulesFactory)
    layoutController = LayoutController(layoutStore or LayoutStore())
    layoutSelector = LayoutSelector(workspace, layoutController, schedule)

    ## Cancels all pending delete questions (layout and sets); bound to Escape.
    #  @return nothing
    #
    def cancelPendingDeletes():
        layoutSelector.cancelDelete()
        setsFactory.cancelDeletes()

    menuBar = createMenuBar(layoutSelector.getComponents(), onNewSet=setsFactory.newSet,
                            onDuplicateSet=setsFactory.duplicateActiveSet,
                            onSettings=settingsDialog.show)
    mainWindow = App(title, size, workspace, padding=0, spacing=0, header=menuBar)
    mainWindow.bind(quitShortcut, quitApp)
    mainWindow.bind(cancelKey, cancelPendingDeletes)
    mainWindow.setsFactory = setsFactory
    mainWindow.rulesFactory = rulesFactory
    mainWindow.settingsDialog = settingsDialog
    return mainWindow
