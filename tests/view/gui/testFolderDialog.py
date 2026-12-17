## Tests for alfred.view.gui.folderDialog, derived from its interface promises.
#  The real dialog (a window) is not opened.
#

import pytest

pytest.importorskip("blenderui")

from alfred.controller.setController import SetController  # noqa: E402
from alfred.storage.appConfig import AppConfig  # noqa: E402
from alfred.view.gui.folderDialog import askFolderInWindow, getDialogStart  # noqa: E402


## A SetController for a copy of the test sets.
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


## askFolderInWindow is a function taking the start folder.
#  @return nothing
#
def testAskFolderInWindowIsCallable():
    assert callable(askFolderInWindow)


## The dialog starts in the sets folder if it exists.
#  @param  controller    controller for the test sets
#  @param  testSets      copy of the test sets
#  @return nothing
#
def testDialogStartIsSetsFolder(controller, testSets):
    assert getDialogStart(controller) == str(testSets)


## Without a sets folder, the dialog starts at home.
#  @param  emptyController   controller without a sets folder
#  @param  isolatedHome      the temporary home folder
#  @return nothing
#
def testDialogStartIsHomeWithoutFolder(emptyController, isolatedHome):
    assert getDialogStart(emptyController) == str(isolatedHome)


## If the sets folder was removed, the dialog starts at home.
#  @param  controller     controller for the test sets
#  @param  testSets       copy of the test sets
#  @param  isolatedHome   the temporary home folder
#  @return nothing
#
def testDialogStartIsHomeForRemovedFolder(controller, testSets, isolatedHome):
    import shutil
    shutil.rmtree(testSets)
    assert getDialogStart(controller) == str(isolatedHome)
