## Headless tests for the settings dialog (alfred.view.gui.settingsDialog) and
#  its connection to the main window, derived from their interface promises.
#  No real window is opened: show() is not called, the folder dialog is a fake.
#

import pytest

pytest.importorskip("blenderui")

from blenderui.components import App  # noqa: E402

from alfred.controller.setController import SetController  # noqa: E402
from alfred.storage.appConfig import AppConfig  # noqa: E402
from alfred.view.gui.mainWindow import createMainWindow  # noqa: E402
from alfred.view.gui.folderDialog import askFolderInWindow  # noqa: E402
from alfred.view.gui.settingsDialog import (SettingsDialog, noFolderText,  # noqa: E402
                                            settingsSize)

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


## Renders the dialog's window content headlessly.
#  @param  dialog   the SettingsDialog
#  @return nothing
#
def render(dialog):
    dialog.app.render_raster(*settingsSize, full=True)


## By default, the folder dialog opens in its own window.
#  @param  controller   controller for the test sets
#  @return nothing
#
def testDefaultFolderDialogIsWindow(controller):
    assert SettingsDialog(controller).askFolder is askFolderInWindow


# ---------------------------------------------------------------- content


## The dialog has a BUI App as its window; it renders headlessly and is not open.
#  @param  controller   controller for the test sets
#  @return nothing
#
def testDialogBuildsWindowWithoutOpening(controller):
    dialog = SettingsDialog(controller, FakeFolderDialog())
    assert isinstance(dialog.app, App)
    render(dialog)
    assert not dialog.isOpen()


## close() on a dialog that is not open does nothing.
#  @param  controller   controller for the test sets
#  @return nothing
#
def testCloseWhenNotOpen(controller):
    dialog = SettingsDialog(controller, FakeFolderDialog())
    dialog.close()
    dialog.closeButton.click()
    assert not dialog.isOpen()


## The dialog shows the sets folder.
#  @param  controller    controller for the test sets
#  @param  testSets      copy of the test sets
#  @return nothing
#
def testShowsFolder(controller, testSets):
    assert SettingsDialog(controller).folderLabel.text == str(testSets)


## Without a sets folder, the dialog shows a note.
#  @param  emptyController   controller without a sets folder
#  @return nothing
#
def testShowsNoFolder(emptyController):
    assert SettingsDialog(emptyController).folderLabel.text == noFolderText


## The dialog follows changes of the sets folder made elsewhere (e.g. the CLI context).
#  @param  emptyController   controller without a sets folder
#  @param  tmp_path          pytest's temporary folder
#  @return nothing
#
def testFollowsController(emptyController, tmp_path):
    dialog = SettingsDialog(emptyController)
    emptyController.setSetsFolder(tmp_path / "other")
    assert dialog.folderLabel.text == str(tmp_path / "other")


# ---------------------------------------------------------------- choose folder


## chooseFolder opens the folder dialog at the current sets folder.
#  @param  controller    controller for the test sets
#  @param  testSets      copy of the test sets
#  @return nothing
#
def testChooseFolderStartsAtCurrentFolder(controller, testSets):
    folderDialog = FakeFolderDialog()
    SettingsDialog(controller, folderDialog).chooseFolder()
    assert folderDialog.initialDirs == [str(testSets)]


## A cancelled folder dialog changes nothing and shows no message.
#  @param  controller    controller for the test sets
#  @param  testSets      copy of the test sets
#  @return nothing
#
def testChooseFolderCancel(controller, testSets):
    dialog = SettingsDialog(controller, FakeFolderDialog(None))
    dialog.chooseFolder()
    assert controller.getSetsFolder() == str(testSets)
    assert dialog.messageLabel.text == ""


## A chosen folder becomes the sets folder and is shown.
#  @param  controller   controller for the test sets
#  @param  tmp_path     pytest's temporary folder
#  @return nothing
#
def testChooseFolderTakesFolder(controller, tmp_path):
    other = str(tmp_path / "other")
    dialog = SettingsDialog(controller, FakeFolderDialog(other))
    dialog.chooseFolder()
    assert controller.getSetsFolder() == other
    assert dialog.folderLabel.text == other


## A chosen file is refused with a message; a later success clears it.
#  @param  controller    controller for the test sets
#  @param  testSets      copy of the test sets
#  @param  tmp_path      pytest's temporary folder
#  @return nothing
#
def testChooseFolderError(controller, testSets, tmp_path):
    (tmp_path / "file").write_text("")
    folderDialog = FakeFolderDialog(str(tmp_path / "file"))
    dialog = SettingsDialog(controller, folderDialog)
    dialog.chooseFolder()
    assert controller.getSetsFolder() == str(testSets)
    assert dialog.messageLabel.text != ""
    folderDialog.answer = str(tmp_path / "other")
    dialog.chooseFolder()
    assert dialog.messageLabel.text == ""


## The Choose button opens the folder dialog.
#  @param  controller   controller for the test sets
#  @param  tmp_path     pytest's temporary folder
#  @return nothing
#
def testChooseButton(controller, tmp_path):
    folderDialog = FakeFolderDialog(str(tmp_path / "other"))
    dialog = SettingsDialog(controller, folderDialog)
    dialog.chooseButton.click()
    assert len(folderDialog.initialDirs) == 1
    assert controller.getSetsFolder() == str(tmp_path / "other")


## Escape in the dialog window closes it.
#  @param  controller   controller for the test sets
#  @return nothing
#
def testEscapeCloses(controller):
    dialog = SettingsDialog(controller, FakeFolderDialog())
    calls = []
    dialog.close = lambda: calls.append(1)
    render(dialog)
    dialog.app.key("", "Escape")
    render(dialog)
    assert calls == [1]


# ---------------------------------------------------------------- main window


## The main window has a settings dialog for its controller; a folder chosen
#  there is shown in the Sets editor.
#  @param  emptyController   controller without a sets folder
#  @param  testSets          copy of the test sets
#  @return nothing
#
def testMainWindowSettingsDialog(emptyController, testSets):
    app = createMainWindow(setController=emptyController,
                           askFolder=FakeFolderDialog(str(testSets)))
    app.render_raster(1280, 800, full=True)
    assert isinstance(app.settingsDialog, SettingsDialog)
    assert not app.settingsDialog.isOpen()
    app.settingsDialog.chooseFolder()
    app.render_raster(1280, 800, full=True)
    assert app.setsFactory.getEditors()[0].getNames() == testSetNames


## In the main window, File > Settings is enabled.
#  @param  controller   controller for the test sets
#  @return nothing
#
def testMainWindowSettingsMenu(controller):
    app = createMainWindow(setController=controller)
    fileButton = [b for b in app.header.buttons if b.get_str("text") == "File"][0]
    item = [i for i in fileButton.items if getattr(i, "text", None) == "Settings …"][0]
    assert item.enabled


## In the main window, the folder dialog given to createMainWindow is also used
#  by the choose button of the Sets editor.
#  @param  emptyController   controller without a sets folder
#  @param  testSets          copy of the test sets
#  @return nothing
#
def testMainWindowSetsEditorUsesFolderDialog(emptyController, testSets):
    folderDialog = FakeFolderDialog(str(testSets))
    app = createMainWindow(setController=emptyController, askFolder=folderDialog)
    app.render_raster(1280, 800, full=True)
    app.setsFactory.getEditors()[0].chooseFolderButton.click()
    assert folderDialog.initialDirs
    assert emptyController.getSetsFolder() == str(testSets)
