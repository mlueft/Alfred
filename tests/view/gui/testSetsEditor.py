## Headless tests for the Sets editor (alfred.view.gui.setsEditor) and its
#  connection to workspace, menu and main window, derived from their interface
#  promises.
#

import pytest

pytest.importorskip("blenderui")

from blenderui.components import App, Editor, ListView  # noqa: E402

from alfred.controller.setController import SetController  # noqa: E402
from alfred.storage.appConfig import AppConfig  # noqa: E402
from alfred.view.gui import workspace  # noqa: E402
from alfred.view.gui.mainWindow import createMainWindow  # noqa: E402
from alfred.view.gui.menuBar import createMenuBar  # noqa: E402
from alfred.view.gui.folderDialog import askFolderInWindow  # noqa: E402
from alfred.view.gui.setsEditor import (SetsEditor, SetsEditorFactory,  # noqa: E402
                                        chooseFolderText,
                                        missingFolderHint, noFolderHint, permanentQuestion,
                                        permanentTooltip, trashQuestion, trashTooltip)

windowSize = (1280, 800)
testSetNames = ["Empty", "LivingRoom", "Office", "Test"]


## Plays the folder dialog: records the start folders and gives a fixed answer.
#  @param  answer   the folder the "user" chooses; None = cancelled
#
class FakeFolderDialog:

    ## Remembers the answer; no dialog was opened yet.
    #  @param  answer   the folder the "user" chooses; None = cancelled
    #  @return nothing
    #
    def __init__(self, answer=None):
        self.answer = answer
        self.initialDirs = []

    ## Records the start folder and returns the answer.
    #  @param  initialDir   the folder the dialog starts in
    #  @return str          the answer given to the constructor
    #
    def __call__(self, initialDir):
        self.initialDirs.append(initialDir)
        return self.answer


## A headless window with the default workspace whose Sets areas come from a
#  SetsEditorFactory.
#  @param  controller   the SetController
#  @param  askFolder    the folder dialog; None = a FakeFolderDialog that cancels
#
class SetsWindow:

    ## Builds and renders the window once.
    #  @param  controller   the SetController
    #  @param  askFolder    the folder dialog; None = a FakeFolderDialog that cancels
    #  @return nothing
    #
    def __init__(self, controller, askFolder=None):
        self.controller = controller
        self.askFolder = askFolder or FakeFolderDialog()
        self.factory = SetsEditorFactory(controller, askFolder=self.askFolder)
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


## A SetController for a copy of the test sets with an available test trash.
#  @param  tmp_path        pytest's temporary folder
#  @param  testSets        copy of the test sets
#  @param  makeTrash       factory for test trashes
#  @return SetController   the controller
#
@pytest.fixture
def controller(tmp_path, testSets, makeTrash):
    config = AppConfig(tmp_path / "alfred.conf")
    config.setSetsFolder(testSets)
    return SetController(config, makeTrash())


## A SetController without a sets folder.
#  @param  tmp_path        pytest's temporary folder
#  @param  makeTrash       factory for test trashes
#  @return SetController   the controller
#
@pytest.fixture
def emptyController(tmp_path, makeTrash):
    return SetController(AppConfig(tmp_path / "alfred.conf"), makeTrash())


## A window for the test sets.
#  @param  controller   the controller fixture
#  @return SetsWindow   the window
#
@pytest.fixture
def window(controller):
    return SetsWindow(controller)


# ---------------------------------------------------------------- workspace


## With a factory, the Sets area shows a SetsEditor; the factory knows it.
#  @param  window   window for the test sets
#  @return nothing
#
def testWorkspaceUsesFactory(window):
    assert len(window.factory.getEditors()) == 1
    assert isinstance(window.editor(), SetsEditor)


## createEditor returns a BUI Editor.
#  @param  controller   controller for the test sets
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


## Without a sets folder, the name field and the four buttons are hidden; one
#  button for choosing the sets folder is shown instead.
#  @param  emptyController   controller without a sets folder
#  @return nothing
#
def testNoFolderShowsChooseButton(emptyController):
    editor = SetsWindow(emptyController).editor()
    assert editor.chooseFolderButton.visible
    assert editor.chooseFolderButton.text == chooseFolderText
    assert not editor.buttons.visible
    assert not editor.nameField.visible


## With a sets folder, the four buttons are shown and the choose button is hidden.
#  @param  window   window for the test sets
#  @return nothing
#
def testFolderShowsFourButtons(window):
    editor = window.editor()
    assert editor.buttons.visible
    assert not editor.chooseFolderButton.visible
    assert editor.buttons.children == [editor.newButton, editor.copyButton,
                                       editor.renameButton, editor.deleteButton.button]


## If the chosen sets folder does not exist, the choose button is shown and the
#  hint names the missing folder.
#  @param  controller   controller for the test sets
#  @param  testSets     copy of the test sets
#  @return nothing
#
def testMissingFolderShowsChooseButton(controller, testSets):
    import shutil
    shutil.rmtree(testSets)
    editor = SetsWindow(controller).editor()
    assert editor.chooseFolderButton.visible
    assert not editor.buttons.visible
    assert not editor.nameField.visible
    assert editor.hintLabel.visible
    assert missingFolderHint in editor.hintLabel.text
    assert str(testSets) in editor.hintLabel.text


## The four buttons have the same width.
#  @param  window   window for the test sets
#  @return nothing
#
def testFourButtonsSameWidth(window):
    editor = window.editor()
    window.render()
    widths = [button.w for button in editor.buttons.children]
    assert max(widths) - min(widths) <= 1
    assert min(widths) > 0


## The delete question stays short; the tooltip explains trash or for good.
#  @param  tmp_path    pytest's temporary folder
#  @param  testSets    copy of the test sets
#  @param  makeTrash   factory for test trashes
#  @return nothing
#
def testDeleteTooltip(tmp_path, testSets, makeTrash):
    config = AppConfig(tmp_path / "alfred.conf")
    config.setSetsFolder(testSets)
    withTrash = SetsEditor(SetController(config, makeTrash()))
    withoutTrash = SetsEditor(SetController(config, makeTrash(available=False)))
    assert withTrash.deleteButton.button.description == trashTooltip
    assert withoutTrash.deleteButton.button.description == permanentTooltip
    assert len(trashQuestion) <= 7 and len(permanentQuestion) <= 7


# ---------------------------------------------------------------- choose folder


## By default, the folder dialog opens in its own window.
#  @param  controller   controller for the test sets
#  @return nothing
#
def testDefaultFolderDialogIsWindow(controller):
    assert SetsEditor(controller).askFolder is askFolderInWindow
    assert SetsEditorFactory(controller).askFolder is askFolderInWindow


## chooseFolder starts the dialog in the home folder without a sets folder.
#  @param  emptyController   controller without a sets folder
#  @param  isolatedHome      the temporary home folder
#  @return nothing
#
def testChooseFolderStartsAtHome(emptyController, isolatedHome):
    folderDialog = FakeFolderDialog()
    SetsWindow(emptyController, folderDialog).editor().chooseFolder()
    assert folderDialog.initialDirs == [str(isolatedHome)]


## A chosen folder becomes the sets folder; list and four buttons appear.
#  @param  emptyController   controller without a sets folder
#  @param  testSets          copy of the test sets
#  @return nothing
#
def testChooseFolderShowsList(emptyController, testSets):
    window = SetsWindow(emptyController, FakeFolderDialog(str(testSets)))
    editor = window.editor()
    editor.chooseFolderButton.click()
    window.render()
    assert emptyController.getSetsFolder() == str(testSets)
    assert editor.getNames() == testSetNames
    assert editor.buttons.visible
    assert not editor.chooseFolderButton.visible


## A cancelled dialog changes nothing.
#  @param  emptyController   controller without a sets folder
#  @return nothing
#
def testChooseFolderCancel(emptyController):
    editor = SetsWindow(emptyController, FakeFolderDialog(None)).editor()
    editor.chooseFolder()
    assert emptyController.getSetsFolder() is None
    assert editor.chooseFolderButton.visible
    assert editor.messageLabel.text == ""


## A chosen file is refused with a message.
#  @param  emptyController   controller without a sets folder
#  @param  tmp_path          pytest's temporary folder
#  @return nothing
#
def testChooseFolderError(emptyController, tmp_path):
    (tmp_path / "file").write_text("")
    editor = SetsWindow(emptyController, FakeFolderDialog(str(tmp_path / "file"))).editor()
    editor.chooseFolder()
    assert emptyController.getSetsFolder() is None
    assert editor.messageLabel.text != ""


## A folder chosen elsewhere (e.g. in the settings dialog) shows the list.
#  @param  emptyController   controller without a sets folder
#  @param  testSets          copy of the test sets
#  @return nothing
#
def testFolderChosenElsewhereShowsList(emptyController, testSets):
    window = SetsWindow(emptyController)
    editor = window.editor()
    emptyController.setSetsFolder(testSets)
    window.render()
    assert editor.getNames() == testSetNames
    assert editor.setList.visible
    assert editor.nameField.visible
    assert editor.buttons.visible
    assert not editor.hintLabel.visible


## The buttons and the name field are above the list.
#  @param  window   window for the test sets
#  @return nothing
#
def testControlsAboveList(window):
    editor = window.editor()
    window.render()
    assert editor.nameField.y < editor.setList.y
    assert editor.newButton.y < editor.setList.y


# ---------------------------------------------------------------- list


## The list shows all sets.
#  @param  window        window for the test sets
#  @param  testSets      copy of the test sets
#  @return nothing
#
def testListShowsSets(window, testSets):
    editor = window.editor()
    assert editor.getNames() == testSetNames
    assert len(editor.setList.items) == 4
    assert all(name in item for name, item in zip(testSetNames, editor.setList.items))


## The list shows no icons in front of the sets; an incomplete set is marked
#  by its text ("missing: ...").
#  @param  controller    controller for the test sets
#  @param  testSets      copy of the test sets
#  @param  monkeypatch   pytest's monkeypatch fixture
#  @return nothing
#
def testListHasNoIcons(controller, testSets, monkeypatch):
    setKeys = []
    originalSet = ListView.set

    ## Records the property name and passes the call on to BUI.
    #  @param  view    the ListView
    #  @param  key     name of the property
    #  @param  value   the new value
    #  @return nothing
    #
    def spySet(view, key, value):
        setKeys.append(key)
        originalSet(view, key, value)

    monkeypatch.setattr(ListView, "set", spySet)
    (testSets / "Bare").mkdir()
    editor = SetsWindow(controller).editor()
    assert "icons" not in setKeys
    bare = editor.setList.items[editor.getNames().index("Bare")]
    assert "missing: rules, actions" in bare
    assert "missing" not in editor.setList.items[editor.getNames().index("Office")]


## The editor header shows only the name of the active set, empty without one.
#  @param  window            window for the test sets
#  @param  emptyController   controller without a sets folder
#  @return nothing
#
def testHeaderShowsOnlyActiveName(window, emptyController):
    editor = window.editor()
    editor.selectIndex(editor.getNames().index("Office"))
    assert editor.activeLabel.text == "Office"
    assert SetsWindow(emptyController).editor().activeLabel.text == ""


## Selecting a list entry makes the set active and puts its name in the name field.
#  @param  window   window for the test sets
#  @return nothing
#
def testSelectIndex(window):
    editor = window.editor()
    editor.selectIndex(2)
    assert window.controller.getActiveSet() == "Office"
    assert editor.nameField.value == "Office"
    assert editor.setList.value == 2


## Changing the list value (as a click does) selects the set.
#  @param  window   window for the test sets
#  @return nothing
#
def testListChangeSelects(window):
    editor = window.editor()
    editor.setList.set_value(3)
    window.render()
    assert window.controller.getActiveSet() == "Test"


## The list starts at the stored active set.
#  @param  controller   controller for the test sets
#  @return nothing
#
def testListStartsAtActiveSet(controller):
    controller.setActiveSet("Office")
    editor = SetsWindow(controller).editor()
    assert editor.setList.value == 2
    assert editor.nameField.value == "Office"


# ---------------------------------------------------------------- create, duplicate, rename


## createSet uses the name field and makes the new set active.
#  @param  window   window for the test sets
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
#  @param  window   window for the test sets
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
#  @param  window   window for the test sets
#  @return nothing
#
def testCreateSetInvalidName(window):
    editor = window.editor()
    editor.nameField.set_value("a/b")
    editor.createSet()
    assert editor.getNames() == testSetNames
    assert editor.messageLabel.text != ""


## A successful action clears an earlier error message.
#  @param  window   window for the test sets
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
#  @param  window   window for the test sets
#  @return nothing
#
def testDuplicateSet(window):
    editor = window.editor()
    editor.selectIndex(2)
    editor.duplicateSet()
    assert "Office copy" in editor.getNames()
    assert window.controller.getActiveSet() == "Office copy"


## Without an active set, duplicate shows an error.
#  @param  window   window for the test sets
#  @return nothing
#
def testDuplicateWithoutActiveSet(window):
    editor = window.editor()
    editor.duplicateSet()
    assert editor.getNames() == testSetNames
    assert editor.messageLabel.text != ""


## renameSet renames the active set to the name in the name field.
#  @param  window   window for the test sets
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
#  @param  window   window for the test sets
#  @return nothing
#
def testRenameSetError(window):
    editor = window.editor()
    editor.selectIndex(2)
    editor.nameField.set_value("Test")
    editor.renameSet()
    assert editor.getNames() == testSetNames
    assert editor.messageLabel.text != ""


## renameAt renames the set at a list position (double-click in the list).
#  @param  window   window for the test sets
#  @return nothing
#
def testRenameAt(window):
    editor = window.editor()
    editor.renameAt(0, "Blank")
    assert "Blank" in editor.getNames() and "Empty" not in editor.getNames()


## An invalid list rename shows an error; the list shows the old names.
#  @param  window   window for the test sets
#  @return nothing
#
def testRenameAtError(window):
    editor = window.editor()
    editor.renameAt(0, "a/b")
    assert editor.getNames() == testSetNames
    assert all(name in item for name, item in zip(testSetNames, editor.setList.items))
    assert editor.messageLabel.text != ""


# ---------------------------------------------------------------- delete


## With a trash, the delete question is "Trash?"; without, "Delete?".
#  @param  tmp_path      pytest's temporary folder
#  @param  testSets      copy of the test sets
#  @param  makeTrash     factory for test trashes
#  @return nothing
#
def testDeleteQuestion(tmp_path, testSets, makeTrash):
    config = AppConfig(tmp_path / "alfred.conf")
    config.setSetsFolder(testSets)
    config.setActiveSet("Office")
    withTrash = SetsEditor(SetController(config, makeTrash()))
    withoutTrash = SetsEditor(SetController(config, makeTrash(available=False)))
    assert withTrash.getDeleteQuestion() == trashQuestion
    assert withoutTrash.getDeleteQuestion() == permanentQuestion


## Without an active set, there is no delete question.
#  @param  window   window for the test sets
#  @return nothing
#
def testNoDeleteQuestionWithoutActiveSet(window):
    assert window.editor().getDeleteQuestion() is None


## Two clicks on the delete button move the active set to the trash.
#  @param  window        window for the test sets
#  @param  testSets      copy of the test sets
#  @return nothing
#
def testDeleteTwoClicks(window, testSets):
    editor = window.editor()
    editor.selectIndex(2)
    editor.deleteButton.click()
    assert editor.deleteButton.button.text == trashQuestion
    assert (testSets / "Office").exists()
    editor.deleteButton.click()
    assert not (testSets / "Office").exists()
    assert editor.getNames() == ["Empty", "LivingRoom", "Test"]
    assert window.controller.getActiveSet() is None
    assert editor.deleteButton.button.text == ""


## Without a trash, two clicks delete for good.
#  @param  tmp_path      pytest's temporary folder
#  @param  testSets      copy of the test sets
#  @param  makeTrash     factory for test trashes
#  @return nothing
#
def testDeleteWithoutTrash(tmp_path, testSets, makeTrash):
    config = AppConfig(tmp_path / "alfred.conf")
    config.setSetsFolder(testSets)
    trash = makeTrash(available=False)
    editor = SetsWindow(SetController(config, trash)).editor()
    editor.selectIndex(2)
    editor.deleteButton.click()
    assert editor.deleteButton.button.text == permanentQuestion
    editor.deleteButton.click()
    assert not (testSets / "Office").exists()


## cancelDelete resets the question; the set stays.
#  @param  window        window for the test sets
#  @param  testSets      copy of the test sets
#  @return nothing
#
def testCancelDelete(window, testSets):
    editor = window.editor()
    editor.selectIndex(2)
    editor.deleteButton.click()
    editor.cancelDelete()
    assert editor.deleteButton.button.text == ""
    assert (testSets / "Office").exists()


## Selecting another set cancels a pending delete question.
#  @param  window        window for the test sets
#  @param  testSets      copy of the test sets
#  @return nothing
#
def testSelectCancelsDelete(window, testSets):
    editor = window.editor()
    editor.selectIndex(2)
    editor.deleteButton.click()
    editor.selectIndex(3)
    assert not editor.deleteButton.isPending()
    editor.deleteButton.click()
    assert (testSets / "Office").exists()


# ---------------------------------------------------------------- factory


## A change in one Sets editor is shown in all of them.
#  @param  controller   controller for the test sets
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
#  @param  controller   controller for the test sets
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
#  @param  window   window for the test sets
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
#  @param  window   window for the test sets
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


## Without functions, New Set, Duplicate and Settings are disabled.
#  @return nothing
#
def testMenuSetEntriesDisabledWithoutFunctions():
    menuBar = createMenuBar()
    assert not findItem(menuBar, "File", "New Set").enabled
    assert not findItem(menuBar, "Set", "Duplicate").enabled
    assert not findItem(menuBar, "File", "Settings …").enabled


## The menu has no entry "Choose Sets Folder" any more (it is in the settings).
#  @return nothing
#
def testMenuHasNoChooseFolderEntry():
    menuBar = createMenuBar()
    fileButton = [b for b in menuBar.buttons if b.get_str("text") == "File"][0]
    texts = [getattr(item, "text", "") for item in fileButton.items]
    assert not [text for text in texts if "Folder" in text]


## With functions, New Set, Duplicate and Settings are enabled and call them.
#  @return nothing
#
def testMenuSetEntriesCallFunctions():
    calls = []
    menuBar = createMenuBar(onNewSet=lambda: calls.append("new"),
                            onDuplicateSet=lambda: calls.append("copy"),
                            onSettings=lambda: calls.append("settings"))
    newItem = findItem(menuBar, "File", "New Set")
    copyItem = findItem(menuBar, "Set", "Duplicate")
    folderItem = findItem(menuBar, "File", "Settings …")
    assert newItem.enabled and copyItem.enabled and folderItem.enabled
    newItem.on_click()
    copyItem.on_click()
    folderItem.on_click()
    assert calls == ["new", "copy", "settings"]


## The main window shows the sets of the given controller and its menu creates sets.
#  @param  controller    controller for the test sets
#  @param  testSets      copy of the test sets
#  @return nothing
#
def testMainWindowUsesSetController(controller, testSets):
    app = createMainWindow(setController=controller)
    app.render_raster(*windowSize, full=True)
    findItem(app.header, "File", "New Set").on_click()
    assert (testSets / "New Set").is_dir()


## In the main window, Escape also cancels a pending set delete.
#  @param  controller   controller for the test sets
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


## The set list takes the remaining height of the panel: it reaches down to the
#  bottom of the editor body and grows with the window.
#  @param  window   window for the test sets
#  @return nothing
#
def testListFillsRemainingHeight(window):
    editor = window.editor()
    width, height = windowSize
    window.app.render_raster(width, height, full=True)
    smallHeight = editor.setList.h
    assert abs((editor.setList.y + editor.setList.h)
               - (editor.setView.y + editor.setView.h)) <= 16
    window.app.render_raster(width, height + 300, full=True)
    assert editor.setList.h >= smallHeight + 150
