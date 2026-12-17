## Shared test setup: every test runs with a temporary home and config folder.
#

import shutil
from pathlib import Path

import pytest


## Redirects HOME and XDG_CONFIG_HOME to a temporary folder for every test.
#  @param  tmp_path      pytest's temporary folder for the current test
#  @param  monkeypatch   pytest helper that restores the environment after the test
#  @return Path          the temporary home folder (tests can request it as "isolatedHome")
#
@pytest.fixture(autouse=True)
def isolatedHome(tmp_path, monkeypatch):
    home = tmp_path / "home"
    home.mkdir()
    monkeypatch.setenv("HOME", str(home))
    monkeypatch.delenv("XDG_CONFIG_HOME", raising=False)
    return home


# Fixed test data. Never use examples/sets here: those sets are for trying
# Alfred out and may be changed at any time.
testDataFolder = Path(__file__).resolve().parent / "data" / "sets"


## A trash for tests: moves folders into a folder of the test instead of the
#  real system trash, so tests never touch the user's trash.
#  @param  folder      folder that plays the trash
#  @param  available   what isAvailable returns
#  @param  succeed     False = moveToTrash fails and leaves the folder in place
#
class FakeTrash:

    ## Remembers the settings; the trash folder is created on the first move.
    #  @param  folder      folder that plays the trash
    #  @param  available   what isAvailable returns
    #  @param  succeed     False = moveToTrash fails and leaves the folder in place
    #  @return nothing
    #
    def __init__(self, folder, available=True, succeed=True):
        self.folder = Path(folder)
        self.available = available
        self.succeed = succeed
        self.moved = []

    ## Tells whether the trash can be used.
    #  @return bool   the value given to the constructor
    #
    def isAvailable(self):
        return self.available

    ## Moves a file or folder into the trash folder and records its path.
    #  @param  path   the file or folder
    #  @return bool   True if it was moved
    #
    def moveToTrash(self, path):
        if not (self.available and self.succeed):
            return False
        self.folder.mkdir(parents=True, exist_ok=True)
        shutil.move(str(path), str(self.folder / Path(path).name))
        self.moved.append(Path(path))
        return True


## Creates trash objects for tests (each test gets its own trash folder).
#  @param  tmp_path   pytest's temporary folder for the current test
#  @return function   makeTrash(available=True, succeed=True) -> FakeTrash
#
@pytest.fixture
def makeTrash(tmp_path):

    ## Creates a FakeTrash in the test's folder.
    #  @param  available   what isAvailable returns
    #  @param  succeed     False = moveToTrash fails
    #  @return FakeTrash   the trash
    #
    def make(available=True, succeed=True):
        return FakeTrash(tmp_path / "trash", available, succeed)

    return make


## A copy of the test sets (tests/data/sets) in the test's folder.
#  Tests may change the copy; the test data in the project stay untouched.
#  @param  tmp_path   pytest's temporary folder for the current test
#  @return Path       the copied sets folder
#
@pytest.fixture
def testSets(tmp_path):
    target = tmp_path / "sets"
    shutil.copytree(testDataFolder, target)
    return target
