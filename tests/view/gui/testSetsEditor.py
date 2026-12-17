## Headless tests for the Sets editor (alfred.view.gui.setsEditor) and its
#  connection to workspace, menu and main window, derived from their interface
#  promises.
#

import pytest

pytest.importorskip("blenderui")

from blenderui.components import App, Editor  # noqa: E402

from alfred.controller.setController import SetController  # noqa: E402
from alfred.storage.appConfig import AppConfig  # noqa: E402
from alfred.view.gui import workspace  # noqa: E402
from alfred.view.gui.mainWindow import createMainWindow  # noqa: E402
from alfred.view.gui.menuBar import createMenuBar  # noqa: E402
from alfred.view.gui.setsEditor import (SetsEditor, SetsEditorFactory,  # noqa: E402
                                        completeIcon, incompleteIcon, noFolderHint, permanentQuestion,
                                        trashQuestion)

windowSize = (1280, 800)
exampleNames = ["Empty", "LivingRoom", "Office", "Test"]


## A headless window with the default workspace whose Sets areas come from a
#  SetsEditorFactory.
#  @param  controller   the SetController
#
class SetsWindow:

    ## Builds and renders the window once.
    #  @param  controller   the SetController
    #  @return nothing
    #
    def __init__(self, controller):
        self.controller = controller
        self.factory = SetsEditorFactory(controller)
        self.screen = workspace.createWorkspace(self.factory)
        self.app = App("test", windowSize, self.screen, padding=0, spacing=0)
        self.render()

    ## Renders the window, which also delivers pending events.
    #  @return nothing
    #
    def render(self):
        self.app.render_raster(*windowSize, full=True)

    ## Returns the Sets editor of the first Sets area.
    #  @return SetsEditor   the editor
    #
    def editor(self):
        return self.factory.getEditors()[0]


## A SetController for a copy of the example sets with an available test trash.
#  @param  tmp_path        pytest's temporary folder
#  @param  exampleSets     copy of the example sets
#  @param  makeTrash       factory for test trashes
#  @return SetController   the controller
#
@pytest.fixture
def controller(tmp_path, exampleSets, makeTrash):
    config = AppConfig(tmp_path / "alfred.conf")
    config.setSetsFolder(exampleSets)
    return SetController(config, makeTrash())


## A SetController without a sets folder.
#  @param  tmp_path        pytest's temporary folder
#  @param  makeTrash       factory for test trashes
#  @return SetController   the controller
#
@pytest.fixture
def emptyController(tmp_path, makeTrash):
    return SetController(AppConfig(tmp_path / "alfred.conf"), makeTrash())


## A window for the example sets.
#  @param  controller   the controller fixture
#  @return SetsWindow   the window
#
@pytest.fixture
def window(controller):
    return SetsWindow(controller)


# ---------------------------------------------------------------- workspace


## With a factory, the Sets area shows a SetsEditor; the factory knows it.
#  @param  window   window for the example sets
#  @return nothing
#
def testWorkspaceUsesFactory(window):
    assert len(window.factory.getEditors()) == 1
    assert isinstance(window.editor(), SetsEditor)


## createEditor returns a BUI Editor.
#  @param  controller   controller for the example sets
#  @return nothing
#
def testCreateEditorReturnsEditor(controller):
    assert isinstance(SetsEditor(controller).createEditor(), Editor)


## Without a factory, the workspace still works (placeholder).
#  @return nothing
#
def testWorkspaceWithoutFactory():
    screen = workspace.createWorkspace()
    App("test", windowSize, screen).render_raster(*windowSize, full=True)
    assert "Sets" in [area.editor for area in screen.areas]


# ---------------------------------------------------------------- folder


## Without a sets folder, the editor shows the hint and hides the list.
#  @param  emptyController   controller without a sets folder
#  @return nothing
#
def testNoFolderShowsHint(emptyController):
    editor = SetsWindow(emptyController).editor()
    assert editor.hintLabel.visible
    assert editor.hintLabel.text == noFolderHint
    assert not editor.setList.visible
    assert editor.getNames() == []


## A typed folder becomes the sets folder; the list shows its sets.
#  @param  emptyController   controller without a sets folder
#  @param  exampleSets       copy of the example sets
#  @return nothing
#
def testTypedFolder(emptyController, exampleSets):
    window = SetsWindow(emptyController)
    editor = window.editor()
    editor.onFolderTyped(str(exampleSets))
    window.render()
    assert emptyController.getSetsFolder() == str(exampleSets)
    assert editor.getNames() == exampleNames
    assert editor.setList.visible
    assert not editor.hintLabel.visible


## An invalid typed folder shows an error and changes nothing.
#  @param  emptyController   controller without a sets folder
#  @param  tmp_path          pytest's temporary folder
#  @return nothing
#
def testTypedFolderError(emptyController, tmp_path):
    (tmp_path / "file").write_text("")
    editor = SetsWindow(emptyController).editor()
    editor.onFolderTyped(str(tmp_path / "file"))
    assert emptyController.getSetsFolder() is None
    assert editor.messageLabel.text != ""


## chooseFolder shows the folder browser instead of the set view.
#  @param  window   window for the example sets
#  @return nothing
#
def testChooseFolderShowsBrowser(window):
    editor = window.editor()
    assert editor.chooseFolder() is None
    window.render()
    assert editor.browser.visible
    assert not editor.setView.visible


## A cancelled browser returns to the set view and keeps the folder.
#  @param  window        window for the example sets
#  @param  exampleSets   copy of the example sets
#  @return nothing
#
def testFolderBrowserCancel(window, exampleSets):
    editor = window.editor()
    editor.chooseFolder()
    editor.onFolderChosen([])
    assert not editor.browser.visible
    assert editor.setView.visible
    assert window.controller.getSetsFolder() == str(exampleSets)


## A chosen folder becomes the sets folder and the set view returns.
#  @param  window     window for the example sets
#  @param  tmp_path   pytest's temporary folder
#  @return nothing
#
def testFolderBrowserChoose(window, tmp_path):
    editor = window.editor()
    editor.chooseFolder()
    editor.onFolderChosen([str(tmp_path / "other")])
    assert window.controller.getSetsFolder() == str(tmp_path / "other")
    assert editor.setView.visible
    assert editor.getNames() == []
    assert editor.folderField.value == str(tmp_path / "other")


# ---------------------------------------------------------------- list


## The list shows all sets; the folder field shows the folder.
#  @param  window        window for the example sets
#  @param  exampleSets   copy of the example sets
#  @return nothing
#
def testListShowsSets(window, exampleSets):
    editor = window.editor()
    assert editor.getNames() == exampleNames
    assert len(editor.setList.items) == 4
    assert all(name in item for name, item in zip(exampleNames, editor.setList.items))
    assert editor.folderField.value == str(exampleSets)


## An incomplete set gets the warning icon.
#  @param  controller    controller for the example sets
#  @param  exampleSets   copy of the example sets
#  @return nothing
#
def testIncompleteSetHasWarningIcon(controller, exampleSets):
    (exampleSets / "Bare").mkdir()
    editor = SetsWindow(controller).editor()
    index = editor.getNames().index("Bare")
    assert len(editor.getIcons()) == len(editor.getNames())
    assert editor.getIcons()[index] == incompleteIcon
    assert editor.getIcons()[editor.getNames().index("Office")] == completeIcon


## Selecting a list entry makes the set active and puts its name in the name field.
#  @param  window   window for the example sets
#  @return nothing
#
def testSelectIndex(window):
    editor = window.editor()
    editor.selectIndex(2)
    assert window.controller.getActiveSet() == "Office"
    assert editor.nameField.value == "Office"
    assert editor.setList.value == 2


## Changing the list value (as a click does) selects the set.
#  @param  window   window for the example sets
#  @return nothing
#
def testListChangeSelects(window):
    editor = window.editor()
    editor.setList.set_value(3)
    window.render()
    assert window.controller.getActiveSet() == "Test"


## The list starts at the stored active set.
#  @param  controller   controller for the example sets
#  @return nothing
#
def testListStartsAtActiveSet(controller):
    controller.setActiveSet("Office")
    editor = SetsWindow(controller).editor()
    assert editor.setList.value == 2
    assert editor.nameField.value == "Office"


# ---------------------------------------------------------------- create, duplicate, rename


## createSet uses the name field and makes the new set active.
#  @param  window   window for the example sets
#  @return nothing
#
def testCreateSetWithName(window):
    editor = window.editor()
    editor.nameField.set_value("Kitchen")
    editor.createSet()
    assert "Kitchen" in editor.getNames()
    assert window.controller.getActiveSet() == "Kitchen"
    assert editor.setList.value == editor.getNames().index("Kitchen")


## With an empty or used name, createSet uses an automatic name.
#  @param  window   window for the example sets
#  @return nothing
#
def testCreateSetAutomaticName(window):
    editor = window.editor()
    editor.nameField.set_value("")
    editor.createSet()
    editor.nameField.set_value("office")
    editor.createSet()
    assert "New Set" in editor.getNames()
    assert "New Set 2" in editor.getNames()


## An invalid name shows an error and creates nothing.
#  @param  window   window for the example sets
#  @return nothing
#
def testCreateSetInvalidName(window):
    editor = window.editor()
    editor.nameField.set_value("a/b")
    editor.createSet()
    assert editor.getNames() == exampleNames
    assert editor.messageLabel.text != ""


## A successful action clears an earlier error message.
#  @param  window   window for the example sets
#  @return nothing
#
def testSuccessClearsMessage(window):
    editor = window.editor()
    editor.nameField.set_value("a/b")
    editor.createSet()
    editor.nameField.set_value("Kitchen")
    editor.createSet()
    assert editor.messageLabel.text == ""


## duplicateSet copies the active set and makes the copy active.
#  @param  window   window for the example sets
#  @return nothing
#
def testDuplicateSet(window):
    editor = window.editor()
    editor.selectIndex(2)
    editor.duplicateSet()
    assert "Office copy" in editor.getNames()
    assert window.controller.getActiveSet() == "Office copy"


## Without an active set, duplicate shows an error.
#  @param  window   window for the example sets
#  @return nothing
#
def testDuplicateWithoutActiveSet(window):
    editor = window.editor()
    editor.duplicateSet()
    assert editor.getNames() == exampleNames
    assert editor.messageLabel.text != ""


## renameSet renames the active set to the name in the name field.
#  @param  window   window for the example sets
#  @return nothing
#
def testRenameSet(window):
    editor = window.editor()
    editor.selectIndex(2)
    editor.nameField.set_value("Work")
    editor.renameSet()
    assert "Work" in editor.getNames() and "Office" not in editor.getNames()
    assert window.controller.getActiveSet() == "Work"


## A used name shows an error and renames nothing.
#  @param  window   window for the example sets
#  @return nothing
#
def testRenameSetError(window):
    editor = window.editor()
    editor.selectIndex(2)
    editor.nameField.set_value("Test")
    editor.renameSet()
    assert editor.getNames() == exampleNames
    assert editor.messageLabel.text != ""


## renameAt renames the set at a list position (double-click in the list).
#  @param  window   window for the example sets
#  @return nothing
#
def testRenameAt(window):
    editor = window.editor()
    editor.renameAt(0, "Blank")
    assert "Blank" in editor.getNames() and "Empty" not in editor.getNames()


## An invalid list rename shows an error; the list shows the old names.
#  @param  window   window for the example sets
#  @return nothing
#
def testRenameAtError(window):
    editor = window.editor()
    editor.renameAt(0, "a/b")
    assert editor.getNames() == exampleNames
    assert all(name in item for name, item in zip(exampleNames, editor.setList.items))
    assert editor.messageLabel.text != ""


# ---------------------------------------------------------------- delete


## With a trash, the delete question is "To trash?"; without, "Delete for good?".
#  @param  tmp_path      pytest's temporary folder
#  @param  exampleSets   copy of the example sets
#  @param  makeTrash     factory for test trashes
#  @return nothing
#
def testDeleteQuestion(tmp_path, exampleSets, makeTrash):
    config = AppConfig(tmp_path / "alfred.conf")
    config.setSetsFolder(exampleSets)
    config.setActiveSet("Office")
    withTrash = SetsEditor(SetController(config, makeTrash()))
    withoutTrash = SetsEditor(SetController(config, makeTrash(available=False)))
    assert withTrash.getDeleteQuestion() == trashQuestion
    assert withoutTrash.getDeleteQuestion() == permanentQuestion


## Without an active set, there is no delete question.
#  @param  window   window for the example sets
#  @return nothing
#
def testNoDeleteQuestionWithoutActiveSet(window):
    assert window.editor().getDeleteQuestion() is None


## Two clicks on the delete button move the active set to the trash.
#  @param  window        window for the example sets
#  @param  exampleSets   copy of the example sets
#  @return nothing
#
def testDeleteTwoClicks(window, exampleSets):
    editor = window.editor()
    editor.selectIndex(2)
    editor.deleteButton.click()
    assert editor.deleteButton.button.text == trashQuestion
    assert (exampleSets / "Office").exists()
    editor.deleteButton.click()
    assert not (exampleSets / "Office").exists()
    assert editor.getNames() == ["Empty", "LivingRoom", "Test"]
    assert window.controller.getActiveSet() is None
    assert editor.deleteButton.button.text == ""


## Without a trash, two clicks delete for good.
#  @param  tmp_path      pytest's temporary folder
#  @param  exampleSets   copy of the example sets
#  @param  makeTrash     factory for test trashes
#  @return nothing
#
def testDeleteWithoutTrash(tmp_path, exampleSets, makeTrash):
    config = AppConfig(tmp_path / "alfred.conf")
    config.setSetsFolder(exampleSets)
    trash = makeTrash(available=False)
    editor = SetsWindow(SetController(config, trash)).editor()
    editor.selectIndex(2)
    editor.deleteButton.click()
    assert editor.deleteButton.button.text == permanentQuestion
    editor.deleteButton.click()
    assert not (exampleSets / "Office").exists()


## cancelDelete resets the question; the set stays.
#  @param  window        window for the example sets
#  @param  exampleSets   copy of the example sets
#  @return nothing
#
def testCancelDelete(window, exampleSets):
    editor = window.editor()
    editor.selectIndex(2)
    editor.deleteButton.click()
    editor.cancelDelete()
    assert editor.deleteButton.button.text == ""
    assert (exampleSets / "Office").exists()


## Selecting another set cancels a pending delete question.
#  @param  window        window for the example sets
#  @param  exampleSets   copy of the example sets
#  @return nothing
#
def testSelectCancelsDelete(window, exampleSets):
    editor = window.editor()
    editor.selectIndex(2)
    editor.deleteButton.click()
    editor.selectIndex(3)
    assert not editor.deleteButton.isPending()
    editor.deleteButton.click()
    assert (exampleSets / "Office").exists()


# ---------------------------------------------------------------- factory


## A change in one Sets editor is shown in all of them.
#  @param  controller   controller for the example sets
#  @return nothing
#
def testFactoryRefreshesAllEditors(controller):
    factory = SetsEditorFactory(controller)
    factory(None)
    factory(None)
    first, second = factory.getEditors()
    first.nameField.set_value("Kitchen")
    first.createSet()
    assert "Kitchen" in second.getNames()


## cancelDeletes cancels the questions of all Sets editors.
#  @param  controller   controller for the example sets
#  @return nothing
#
def testFactoryCancelDeletes(controller):
    controller.setActiveSet("Office")
    factory = SetsEditorFactory(controller)
    factory(None)
    editor = factory.getEditors()[0]
    editor.deleteButton.click()
    factory.cancelDeletes()
    assert not editor.deleteButton.isPending()


## newSet creates a set with an automatic name.
#  @param  window   window for the example sets
#  @return nothing
#
def testFactoryNewSet(window):
    window.factory.newSet()
    assert "New Set" in window.editor().getNames()
    assert window.controller.getActiveSet() == "New Set"


## Without a sets folder, newSet shows an error in the editors.
#  @param  emptyController   controller without a sets folder
#  @return nothing
#
def testFactoryNewSetWithoutFolder(emptyController):
    window = SetsWindow(emptyController)
    window.factory.newSet()
    assert window.editor().messageLabel.text != ""


## duplicateActiveSet copies the active set.
#  @param  window   window for the example sets
#  @return nothing
#
def testFactoryDuplicateActiveSet(window):
    window.controller.setActiveSet("Office")
    window.factory.duplicateActiveSet()
    assert "Office copy" in window.editor().getNames()


# ---------------------------------------------------------------- menu and main window


## Returns a menu entry of the top bar by menu and entry text.
#  @param  menuBar    the MenuBar
#  @param  menuText   text of the menu, e.g. "File"
#  @param  itemText   text of the entry
#  @return MenuItem   the entry
#
def findItem(menuBar, menuText, itemText):
    button = [b for b in menuBar.buttons if b.get_str("text") == menuText][0]
    return [item for item in button.items if getattr(item, "text", None) == itemText][0]


## Without functions, New Set and Duplicate are disabled.
#  @return nothing
#
def testMenuSetEntriesDisabledWithoutFunctions():
    menuBar = createMenuBar()
    assert not findItem(menuBar, "File", "New Set").enabled
    assert not findItem(menuBar, "Set", "Duplicate").enabled


## With functions, New Set and Duplicate are enabled and call them.
#  @return nothing
#
def testMenuSetEntriesCallFunctions():
    calls = []
    menuBar = createMenuBar(onNewSet=lambda: calls.append("new"),
                            onDuplicateSet=lambda: calls.append("copy"))
    newItem = findItem(menuBar, "File", "New Set")
    copyItem = findItem(menuBar, "Set", "Duplicate")
    assert newItem.enabled and copyItem.enabled
    newItem.on_click()
    copyItem.on_click()
    assert calls == ["new", "copy"]


## The main window shows the sets of the given controller and its menu creates sets.
#  @param  controller    controller for the example sets
#  @param  exampleSets   copy of the example sets
#  @return nothing
#
def testMainWindowUsesSetController(controller, exampleSets):
    app = createMainWindow(setController=controller)
    app.render_raster(*windowSize, full=True)
    findItem(app.header, "File", "New Set").on_click()
    assert (exampleSets / "New Set").is_dir()


## In the main window, Escape also cancels a pending set delete.
#  @param  controller   controller for the example sets
#  @return nothing
#
def testMainWindowEscapeCancelsSetDelete(controller):
    controller.setActiveSet("Office")
    app = createMainWindow(setController=controller)
    app.render_raster(*windowSize, full=True)
    editor = app.setsFactory.getEditors()[0]
    editor.deleteButton.click()
    app.render_raster(*windowSize, full=True)
    assert editor.deleteButton.isPending()
    app.key("", "Escape")
    app.render_raster(*windowSize, full=True)
    assert not editor.deleteButton.isPending()
    assert editor.deleteButton.button.text == ""
