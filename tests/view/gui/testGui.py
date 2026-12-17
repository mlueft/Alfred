## Headless tests for the GUI (alfred.view.gui), derived from its interface promises.
#

import pytest

pytest.importorskip("blenderui")

from blenderui.components import App, MenuBar, Screen  # noqa: E402

from alfred.controller.layoutController import LayoutController, defaultLayoutName  # noqa: E402
from alfred.storage.layoutStore import LayoutStore  # noqa: E402
from alfred.view.gui.layoutSelector import LayoutSelector, deleteTimeoutMs  # noqa: E402
from alfred.view.gui.mainWindow import createMainWindow, scheduleOnWindow  # noqa: E402
from alfred.view.gui.menuBar import createMenuBar, quitShortcut  # noqa: E402
from alfred.view.gui import workspace  # noqa: E402

windowSize = (1280, 800)
startEditors = sorted(["Sets", "Rules", "Actions", "Settings", "Info"])


## A main window with a layout selector in its top bar, rendered headlessly.
#  Holds the app, its workspace (screen) and the selector for the tests.
#  @param  controller   the LayoutController the selector uses
#  @param  schedule     timer function passed to the selector, or None
#
class HeadlessWindow:

    ## Builds and renders the window once.
    #  @param  controller   the LayoutController the selector uses
    #  @param  schedule     timer function passed to the selector, or None
    #  @return nothing
    #
    def __init__(self, controller, schedule=None):
        self.screen = workspace.createWorkspace()
        self.selector = LayoutSelector(self.screen, controller, schedule)
        self.app = App("test", windowSize, self.screen, padding=0, spacing=0,
                       header=createMenuBar(self.selector.getComponents()))
        self.render()

    ## Renders the window, which also delivers pending events to the components.
    #  @return nothing
    #
    def render(self):
        self.app.render_raster(*windowSize, full=True)

    ## Returns the sorted editor names of all areas.
    #  @return list   the editor names
    #
    def editors(self):
        return sorted(area.editor for area in self.screen.areas)


## Creates a layout controller with an empty store in a temporary folder.
#  @param  tmp_path           pytest's temporary folder for the current test
#  @return LayoutController   the controller
#
@pytest.fixture
def controller(tmp_path):
    return LayoutController(LayoutStore(tmp_path / "layouts.json"))


## Creates a headless window with an empty layout store.
#  @param  controller       the LayoutController fixture
#  @return HeadlessWindow   the window
#
@pytest.fixture
def window(controller):
    return HeadlessWindow(controller)


## createWorkspace returns a screen that shows each Alfred editor once.
#  @param  window    headless window fixture
#  @return nothing
#
def testWorkspaceShowsAllEditorsOnce(window):
    assert isinstance(window.screen, Screen)
    assert window.editors() == startEditors


## The editor names of the workspace are all in English.
#  @return nothing
#
def testEditorNamesAreEnglish():
    assert sorted(workspace.editorIcons) == startEditors


## createMenuBar returns a menu bar with File, Set and Help.
#  @return nothing
#
def testMenuBarHasFileSetHelp():
    menuBar = createMenuBar()
    assert isinstance(menuBar, MenuBar)
    assert [button.get_str("text") for button in menuBar.buttons] == ["File", "Set", "Help"]


## The quit shortcut is Ctrl+Q.
#  @return nothing
#
def testQuitShortcutIsCtrlQ():
    assert quitShortcut == "ctrl+q"


## createMainWindow returns an app with the requested title and size.
#  @param  isolatedHome   temporary home, so the default layout store stays empty
#  @return nothing
#
def testCreateMainWindowUsesTitleAndSize(isolatedHome):
    app = createMainWindow("Test title", (900, 600))
    assert app.title == "Test title"
    assert app.size == (900, 600)


## createMainWindow does not create a layouts file just by starting.
#  @param  isolatedHome   temporary home folder
#  @return nothing
#
def testCreateMainWindowWritesNoFile(isolatedHome):
    createMainWindow()
    assert not (isolatedHome / ".config").exists()


## The selector starts with only "Default" in the list and in the name field.
#  @param  window    headless window fixture
#  @return nothing
#
def testSelectorStartsWithDefault(window):
    assert window.selector.getItems() == [defaultLayoutName]
    assert window.selector.browse.value == defaultLayoutName
    assert window.selector.nameField.value == defaultLayoutName


## The selector lists layouts that are already saved after "Default".
#  @param  controller   the LayoutController fixture
#  @return nothing
#
def testSelectorListsSavedLayouts(controller):
    controller.saveLayout("Saved", '{"bui_screen": 1, "areas": []}')
    window = HeadlessWindow(controller)
    assert window.selector.getItems() == [defaultLayoutName, "Saved"]


## getComponents returns the selector's components for the top bar.
#  @param  window    headless window fixture
#  @return nothing
#
def testGetComponentsReturnsOneRow(window):
    assert window.selector.getComponents() == [window.selector.row]


## saveCurrent saves under the entered name and selects it in list and field.
#  @param  window       headless window fixture
#  @param  controller   the LayoutController fixture
#  @return nothing
#
def testSaveCurrentUsesEnteredName(window, controller):
    window.selector.nameField.set_value("My layout")
    window.selector.saveCurrent()
    assert controller.getNames() == ["My layout"]
    assert window.selector.browse.items == [defaultLayoutName, "My layout"]
    assert window.selector.browse.value == "My layout"
    assert window.selector.nameField.value == "My layout"


## saveCurrent with an empty name field saves under an automatic name.
#  @param  window       headless window fixture
#  @param  controller   the LayoutController fixture
#  @return nothing
#
def testSaveCurrentWithEmptyNameUsesAutomaticName(window, controller):
    window.selector.nameField.set_value("")
    window.selector.saveCurrent()
    assert controller.getNames() == ["Layout 1"]
    assert window.selector.nameField.value == "Layout 1"


## Picking a saved layout restores its areas; picking "Default" restores the start layout.
#  @param  window    headless window fixture
#  @return nothing
#
def testPickingLayoutsRestoresThem(window):
    window.screen.areas[0].split("v", 0.5)
    window.render()
    splitEditors = window.editors()
    assert len(splitEditors) == len(startEditors) + 1
    window.selector.nameField.set_value("Split")
    window.selector.saveCurrent()

    window.selector.browse.set_value(defaultLayoutName)
    window.render()
    assert window.editors() == startEditors
    assert window.selector.nameField.value == defaultLayoutName

    window.selector.browse.set_value("Split")
    window.render()
    assert window.editors() == splitEditors
    assert window.selector.nameField.value == "Split"


## Saves the current arrangement of the window under a name, after splitting one area.
#  @param  window    the HeadlessWindow
#  @param  name      the layout name
#  @return nothing
#
def saveSplitLayout(window, name):
    window.screen.areas[0].split("v", 0.5)
    window.render()
    window.selector.nameField.set_value(name)
    window.selector.saveCurrent()
    window.render()


## The delete button is part of the selector row, after the plus button.
#  @param  window    headless window fixture
#  @return nothing
#
def testDeleteButtonIsInRow(window):
    children = window.selector.row.children
    assert children[-1] is window.selector.deleteButton
    assert children[-2] is window.selector.addButton


## The delete button is disabled for "Default" and enabled for a saved layout.
#  @param  window    headless window fixture
#  @return nothing
#
def testDeleteButtonEnabledOnlyForSavedLayouts(window):
    assert window.selector.deleteButton.enabled is False
    saveSplitLayout(window, "Split")
    assert window.selector.deleteButton.enabled is True
    window.selector.browse.set_value(defaultLayoutName)
    window.render()
    assert window.selector.deleteButton.enabled is False


## updateDeleteButton follows the name field (unknown names cannot be deleted).
#  @param  window    headless window fixture
#  @return nothing
#
def testUpdateDeleteButtonFollowsNameField(window):
    saveSplitLayout(window, "Split")
    window.selector.nameField.set_value("Unknown", notify=False)
    window.selector.updateDeleteButton()
    assert window.selector.deleteButton.enabled is False
    window.selector.nameField.set_value("Split", notify=False)
    window.selector.updateDeleteButton()
    assert window.selector.deleteButton.enabled is True


## The first requestDelete only asks for confirmation and deletes nothing.
#  @param  window       headless window fixture
#  @param  controller   the LayoutController fixture
#  @return nothing
#
def testFirstDeleteClickAsksForConfirmation(window, controller):
    saveSplitLayout(window, "Split")
    assert window.selector.isDeletePending() is False
    window.selector.requestDelete()
    assert window.selector.isDeletePending() is True
    assert window.selector.deleteButton.text == "Delete?"
    assert controller.getNames() == ["Split"]


## The second requestDelete deletes the layout, selects "Default" and restores the start layout.
#  @param  window       headless window fixture
#  @param  controller   the LayoutController fixture
#  @return nothing
#
def testSecondDeleteClickDeletesAndRestoresDefault(window, controller):
    saveSplitLayout(window, "Split")
    window.selector.requestDelete()
    window.selector.requestDelete()
    window.render()
    assert controller.getNames() == []
    assert window.selector.getItems() == [defaultLayoutName]
    assert window.selector.browse.items == [defaultLayoutName]
    assert window.selector.browse.value == defaultLayoutName
    assert window.selector.nameField.value == defaultLayoutName
    assert window.editors() == startEditors
    assert window.selector.isDeletePending() is False
    assert window.selector.deleteButton.text == ""
    assert window.selector.deleteButton.enabled is False


## Deleting one layout keeps the others in the list.
#  @param  window       headless window fixture
#  @param  controller   the LayoutController fixture
#  @return nothing
#
def testDeleteKeepsOtherLayouts(window, controller):
    saveSplitLayout(window, "First")
    saveSplitLayout(window, "Second")
    window.selector.requestDelete()
    window.selector.requestDelete()
    assert controller.getNames() == ["First"]
    assert window.selector.browse.items == [defaultLayoutName, "First"]


## requestDelete does nothing for "Default": no confirmation, nothing deleted.
#  @param  window    headless window fixture
#  @return nothing
#
def testRequestDeleteDoesNothingForDefault(window):
    window.selector.requestDelete()
    window.selector.requestDelete()
    assert window.selector.isDeletePending() is False
    assert window.selector.getItems() == [defaultLayoutName]


## cancelDelete ends a pending delete; the next click asks again.
#  @param  window       headless window fixture
#  @param  controller   the LayoutController fixture
#  @return nothing
#
def testCancelDeleteResetsConfirmation(window, controller):
    saveSplitLayout(window, "Split")
    window.selector.requestDelete()
    window.selector.cancelDelete()
    assert window.selector.isDeletePending() is False
    assert window.selector.deleteButton.text == ""
    window.selector.requestDelete()
    assert controller.getNames() == ["Split"]


## Picking another layout or saving cancels a pending delete.
#  @param  window       headless window fixture
#  @param  controller   the LayoutController fixture
#  @return nothing
#
def testPickingOrSavingCancelsPendingDelete(window, controller):
    saveSplitLayout(window, "Split")
    window.selector.requestDelete()
    window.selector.browse.set_value(defaultLayoutName)
    window.render()
    assert window.selector.isDeletePending() is False

    window.selector.browse.set_value("Split")
    window.render()
    window.selector.requestDelete()
    window.selector.saveCurrent()
    assert window.selector.isDeletePending() is False
    assert controller.getNames() == ["Split"]


## Editing the name field cancels a pending delete and updates the delete button.
#  @param  window    headless window fixture
#  @return nothing
#
def testEditingNameCancelsDeleteAndUpdatesButton(window):
    saveSplitLayout(window, "Split")
    window.selector.requestDelete()
    window.selector.nameField.set_value("Unknown")
    window.render()
    assert window.selector.isDeletePending() is False
    assert window.selector.deleteButton.enabled is False
    window.selector.nameField.set_value("Split")
    window.render()
    assert window.selector.deleteButton.enabled is True


## Fake timer for tests: records scheduled functions instead of running them.
#  Tests run the recorded functions on purpose to simulate the time running out.
#
class FakeScheduler:

    ## Creates a scheduler without recorded calls.
    #  @return nothing
    #
    def __init__(self):
        self.calls = []

    ## Records a function to run after a delay (the selector's schedule interface).
    #  @param  ms    delay in milliseconds
    #  @param  fn    function to run later
    #  @return nothing
    #
    def __call__(self, ms, fn):
        self.calls.append((ms, fn))


## Creates a headless window whose selector uses a FakeScheduler, with one saved layout.
#  @param  controller   the LayoutController fixture
#  @return tuple        (window, scheduler)
#
@pytest.fixture
def timedWindow(controller):
    scheduler = FakeScheduler()
    window = HeadlessWindow(controller, scheduler)
    saveSplitLayout(window, "Split")
    return window, scheduler


## A pending delete times out after 3 seconds.
#  @return nothing
#
def testDeleteTimeoutIsThreeSeconds():
    assert deleteTimeoutMs == 3000


## The first delete click schedules exactly one timeout of deleteTimeoutMs.
#  @param  timedWindow   window with a fake scheduler and the saved layout "Split"
#  @return nothing
#
def testFirstDeleteClickSchedulesTimeout(timedWindow):
    window, scheduler = timedWindow
    window.selector.requestDelete()
    assert [ms for ms, fn in scheduler.calls] == [deleteTimeoutMs]


## When the time is up, the pending delete is cancelled and the button text resets.
#  @param  timedWindow   window with a fake scheduler and the saved layout "Split"
#  @param  controller    the LayoutController fixture
#  @return nothing
#
def testTimeoutCancelsPendingDelete(timedWindow, controller):
    window, scheduler = timedWindow
    window.selector.requestDelete()
    scheduler.calls[0][1]()
    assert window.selector.isDeletePending() is False
    assert window.selector.deleteButton.text == ""
    window.selector.requestDelete()
    assert controller.getNames() == ["Split"]


## An old timeout does not cancel a newer question that was asked after a cancel.
#  @param  timedWindow   window with a fake scheduler and the saved layout "Split"
#  @return nothing
#
def testOldTimeoutDoesNotCancelNewerQuestion(timedWindow):
    window, scheduler = timedWindow
    window.selector.requestDelete()
    window.selector.cancelDelete()
    window.selector.requestDelete()
    scheduler.calls[0][1]()
    assert window.selector.isDeletePending() is True
    assert window.selector.deleteButton.text == "Delete?"
    scheduler.calls[1][1]()
    assert window.selector.isDeletePending() is False


## A timeout that runs after the layout was deleted changes nothing.
#  @param  timedWindow   window with a fake scheduler and the saved layout "Split"
#  @return nothing
#
def testTimeoutAfterDeleteChangesNothing(timedWindow):
    window, scheduler = timedWindow
    window.selector.requestDelete()
    window.selector.requestDelete()
    scheduler.calls[0][1]()
    assert window.selector.isDeletePending() is False
    assert window.selector.deleteButton.text == ""
    assert window.selector.getItems() == [defaultLayoutName]


## expireDelete with an unknown request id changes nothing.
#  @param  timedWindow   window with a fake scheduler and the saved layout "Split"
#  @return nothing
#
def testExpireDeleteIgnoresUnknownId(timedWindow):
    window, scheduler = timedWindow
    window.selector.requestDelete()
    window.selector.expireDelete(-1)
    assert window.selector.isDeletePending() is True


## Without a scheduler, the delete question still works (it just never times out).
#  @param  window   headless window fixture (no scheduler)
#  @return nothing
#
def testDeleteWorksWithoutScheduler(window):
    saveSplitLayout(window, "Split")
    window.selector.requestDelete()
    assert window.selector.isDeletePending() is True


## After bindKeys, the Escape key cancels a pending delete and resets the button text.
#  @param  timedWindow   window with a fake scheduler and the saved layout "Split"
#  @param  controller    the LayoutController fixture
#  @return nothing
#
def testEscapeCancelsPendingDelete(timedWindow, controller):
    window, scheduler = timedWindow
    window.selector.bindKeys(window.app)
    window.selector.requestDelete()
    window.app.key("", "Escape")
    window.render()
    assert window.selector.isDeletePending() is False
    assert window.selector.deleteButton.text == ""
    assert controller.getNames() == ["Split"]


## Escape without a pending delete changes nothing.
#  @param  timedWindow   window with a fake scheduler and the saved layout "Split"
#  @return nothing
#
def testEscapeWithoutPendingDeleteChangesNothing(timedWindow):
    window, scheduler = timedWindow
    window.selector.bindKeys(window.app)
    window.app.key("", "Escape")
    window.render()
    assert window.selector.isDeletePending() is False
    assert window.selector.deleteButton.enabled is True


## scheduleOnWindow does nothing and returns False while the window is not open.
#  @return nothing
#
def testScheduleOnWindowWithoutOpenWindow():
    app = App("test", windowSize)
    calls = []
    assert scheduleOnWindow(app, 10, lambda: calls.append(1)) is False
    assert calls == []


## In the main window, Escape cancels a pending layout delete.
#  @param  isolatedHome   temporary home, so the default layout store is empty
#  @return nothing
#
def testMainWindowEscapeCancelsPendingDelete(isolatedHome):
    app = createMainWindow()
    row = app.header.right[0]
    browse, nameField, addButton, deleteButton = row.children
    app.render_raster(*windowSize, full=True)
    nameField.set_value("Work")
    addButton.click()
    app.render_raster(*windowSize, full=True)
    deleteButton.click()
    app.render_raster(*windowSize, full=True)
    assert deleteButton.text == "Delete?"
    app.key("", "Escape")
    app.render_raster(*windowSize, full=True)
    assert deleteButton.text == ""
