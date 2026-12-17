## Tests for alfred.storage.setStore, derived from its interface promises.
#

import pytest

from alfred.model.buddySet import SetSummary
from alfred.model.buddySettings import formatSettings
from alfred.storage.setStore import SetStore

exampleNames = ["Empty", "LivingRoom", "Office", "Test"]


## A store for a copy of the example sets with a test trash.
#  @param  exampleSets   copy of the example sets
#  @param  makeTrash     factory for test trashes
#  @return SetStore      the store
#
@pytest.fixture
def store(exampleSets, makeTrash):
    return SetStore(exampleSets, makeTrash())


## getFolder returns the folder as a Path.
#  @param  exampleSets   copy of the example sets
#  @return nothing
#
def testGetFolder(exampleSets):
    assert SetStore(str(exampleSets)).getFolder() == exampleSets


## exists tells whether the sets folder is a folder.
#  @param  tmp_path   pytest's temporary folder
#  @return nothing
#
def testExists(tmp_path):
    assert SetStore(tmp_path).exists()
    assert not SetStore(tmp_path / "missing").exists()
    (tmp_path / "file").write_text("")
    assert not SetStore(tmp_path / "file").exists()


## getNames lists the set folders sorted without regard to case.
#  @param  store   store for the example sets
#  @return nothing
#
def testGetNames(store):
    assert store.getNames() == exampleNames


## Files and hidden folders are not sets; the order ignores case.
#  @param  tmp_path   pytest's temporary folder
#  @return nothing
#
def testGetNamesSkipsFilesAndHidden(tmp_path):
    folder = tmp_path / "sets"
    for name in ["beta", "Alpha", ".git", "Gamma"]:
        (folder / name).mkdir(parents=True)
    (folder / "notes.txt").write_text("")
    assert SetStore(folder).getNames() == ["Alpha", "beta", "Gamma"]


## A missing sets folder has no sets.
#  @param  tmp_path   pytest's temporary folder
#  @return nothing
#
def testGetNamesOfMissingFolder(tmp_path):
    assert SetStore(tmp_path / "missing").getNames() == []


## findName ignores case and returns the name as on disk.
#  @param  store   store for the example sets
#  @return nothing
#
def testFindName(store):
    assert store.findName("office") == "Office"
    assert store.findName("LIVINGROOM") == "LivingRoom"
    assert store.findName("Kitchen") is None
    assert store.findName("") is None


## summarize counts .rule and .action files only.
#  @param  store         store for the example sets
#  @param  exampleSets   copy of the example sets
#  @return nothing
#
def testSummarize(store, exampleSets):
    (exampleSets / "Office" / "rules" / "readme.txt").write_text("")
    assert store.summarize("Office") == SetSummary("Office", 7, 5, ())
    assert store.summarize("LivingRoom") == SetSummary("LivingRoom", 5, 5, ())
    assert store.summarize("Empty") == SetSummary("Empty", 0, 0, ())


## summarize lists missing parts in the order rules, actions, settings.conf.
#  @param  tmp_path   pytest's temporary folder
#  @return nothing
#
def testSummarizeIncomplete(tmp_path):
    (tmp_path / "Bare").mkdir()
    (tmp_path / "Half" / "actions").mkdir(parents=True)
    (tmp_path / "Half" / "actions" / "a.action").write_text("")
    store = SetStore(tmp_path)
    assert store.summarize("Bare") == SetSummary("Bare", 0, 0, ("rules", "actions", "settings.conf"))
    assert store.summarize("Half") == SetSummary("Half", 0, 1, ("rules", "settings.conf"))


## create makes rules/, actions/ and a settings.conf with default values.
#  @param  store         store for the example sets
#  @param  exampleSets   copy of the example sets
#  @return nothing
#
def testCreate(store, exampleSets):
    store.create("Kitchen")
    folder = exampleSets / "Kitchen"
    assert (folder / "rules").is_dir()
    assert (folder / "actions").is_dir()
    assert (folder / "settings.conf").read_text() == formatSettings()
    assert store.summarize("Kitchen").isComplete


## create also creates a missing sets folder.
#  @param  tmp_path   pytest's temporary folder
#  @return nothing
#
def testCreateMakesSetsFolder(tmp_path):
    store = SetStore(tmp_path / "new" / "sets")
    store.create("First")
    assert store.getNames() == ["First"]


## create refuses an existing folder and keeps its files.
#  @param  store         store for the example sets
#  @param  exampleSets   copy of the example sets
#  @return nothing
#
def testCreateExisting(store, exampleSets):
    with pytest.raises(FileExistsError):
        store.create("Office")
    assert store.summarize("Office").ruleCount == 7


## copy copies all files of a set; the source stays.
#  @param  store         store for the example sets
#  @param  exampleSets   copy of the example sets
#  @return nothing
#
def testCopy(store, exampleSets):
    store.copy("Office", "Office 2")
    assert store.summarize("Office 2") == SetSummary("Office 2", 7, 5, ())
    assert ((exampleSets / "Office 2" / "settings.conf").read_text()
            == (exampleSets / "Office" / "settings.conf").read_text())
    assert store.summarize("Office").ruleCount == 7


## copy refuses a missing source and an existing target.
#  @param  store   store for the example sets
#  @return nothing
#
def testCopyErrors(store):
    with pytest.raises(FileNotFoundError):
        store.copy("Kitchen", "Kitchen 2")
    with pytest.raises(FileExistsError):
        store.copy("Office", "Test")
    assert store.summarize("Test").ruleCount == 8


## rename moves the folder with its files.
#  @param  store   store for the example sets
#  @return nothing
#
def testRename(store):
    store.rename("Office", "Work")
    assert store.getNames() == ["Empty", "LivingRoom", "Test", "Work"]
    assert store.summarize("Work").ruleCount == 7


## rename may change only upper and lower case.
#  @param  store   store for the example sets
#  @return nothing
#
def testRenameCaseOnly(store):
    store.rename("Office", "OFFICE")
    assert store.getNames() == ["Empty", "LivingRoom", "OFFICE", "Test"]
    assert store.summarize("OFFICE").ruleCount == 7


## rename refuses a missing set and a name of another set (in any case).
#  @param  store   store for the example sets
#  @return nothing
#
def testRenameErrors(store):
    with pytest.raises(FileNotFoundError):
        store.rename("Kitchen", "Cellar")
    with pytest.raises(FileExistsError):
        store.rename("Office", "test")
    assert store.getNames() == exampleNames


## The store passes on whether the trash is available.
#  @param  exampleSets   copy of the example sets
#  @param  makeTrash     factory for test trashes
#  @return nothing
#
def testTrashAvailability(exampleSets, makeTrash):
    assert SetStore(exampleSets, makeTrash()).isTrashAvailable()
    assert not SetStore(exampleSets, makeTrash(available=False)).isTrashAvailable()


## moveToTrash gives the set folder to the trash.
#  @param  exampleSets   copy of the example sets
#  @param  makeTrash     factory for test trashes
#  @return nothing
#
def testMoveToTrash(exampleSets, makeTrash):
    trash = makeTrash()
    store = SetStore(exampleSets, trash)
    assert store.moveToTrash("Office") is True
    assert trash.moved == [exampleSets / "Office"]
    assert "Office" not in store.getNames()


## A failing trash returns False and keeps the set.
#  @param  exampleSets   copy of the example sets
#  @param  makeTrash     factory for test trashes
#  @return nothing
#
def testMoveToTrashFails(exampleSets, makeTrash):
    store = SetStore(exampleSets, makeTrash(succeed=False))
    assert store.moveToTrash("Office") is False
    assert "Office" in store.getNames()


## deletePermanently removes the set with all files; others stay.
#  @param  store         store for the example sets
#  @param  exampleSets   copy of the example sets
#  @return nothing
#
def testDeletePermanently(store, exampleSets):
    store.deletePermanently("Test")
    assert not (exampleSets / "Test").exists()
    assert store.getNames() == ["Empty", "LivingRoom", "Office"]


## deletePermanently refuses a missing set.
#  @param  store   store for the example sets
#  @return nothing
#
def testDeletePermanentlyMissing(store):
    with pytest.raises(FileNotFoundError):
        store.deletePermanently("Kitchen")
