## Tests for alfred.storage.setStore, derived from its interface promises.
#

import pytest

from alfred.model.buddySet import SetSummary
from alfred.storage.setStore import SetStore

testSetNames = ["Empty", "LivingRoom", "Office", "Test"]


## A store for a copy of the test sets with a test trash.
#  @param  testSets      copy of the test sets
#  @param  makeTrash     factory for test trashes
#  @return SetStore      the store
#
@pytest.fixture
def store(testSets, makeTrash):
    return SetStore(testSets, makeTrash())


## getFolder returns the folder as a Path.
#  @param  testSets      copy of the test sets
#  @return nothing
#
def testGetFolder(testSets):
    assert SetStore(str(testSets)).getFolder() == testSets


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
#  @param  store   store for the test sets
#  @return nothing
#
def testGetNames(store):
    assert store.getNames() == testSetNames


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
#  @param  store   store for the test sets
#  @return nothing
#
def testFindName(store):
    assert store.findName("office") == "Office"
    assert store.findName("LIVINGROOM") == "LivingRoom"
    assert store.findName("Kitchen") is None
    assert store.findName("") is None


## summarize counts .rule and .action files only.
#  @param  store         store for the test sets
#  @param  testSets      copy of the test sets
#  @return nothing
#
def testSummarize(store, testSets):
    (testSets / "Office" / "rules" / "readme.txt").write_text("")
    assert store.summarize("Office") == SetSummary("Office", 7, 5, ())
    assert store.summarize("LivingRoom") == SetSummary("LivingRoom", 5, 5, ())
    assert store.summarize("Empty") == SetSummary("Empty", 0, 0, ())


## summarize lists missing folders in the order rules, actions; a missing
#  settings.conf does not count (it is not part of a set).
#  @param  tmp_path   pytest's temporary folder
#  @return nothing
#
def testSummarizeIncomplete(tmp_path):
    (tmp_path / "Bare").mkdir()
    (tmp_path / "Half" / "actions").mkdir(parents=True)
    (tmp_path / "Half" / "actions" / "a.action").write_text("")
    store = SetStore(tmp_path)
    assert store.summarize("Bare") == SetSummary("Bare", 0, 0, ("rules", "actions"))
    assert store.summarize("Half") == SetSummary("Half", 0, 1, ("rules",))


## A set with rules/ and actions/ but without settings.conf is complete.
#  @param  tmp_path   pytest's temporary folder
#  @return nothing
#
def testSummarizeCompleteWithoutSettings(tmp_path):
    (tmp_path / "Plain" / "rules").mkdir(parents=True)
    (tmp_path / "Plain" / "actions").mkdir()
    assert SetStore(tmp_path).summarize("Plain") == SetSummary("Plain", 0, 0, ())


## create without a template makes empty rules/ and actions/ folders only.
#  @param  store         store for the test sets
#  @param  testSets      copy of the test sets
#  @return nothing
#
def testCreate(store, testSets):
    store.create("Kitchen")
    folder = testSets / "Kitchen"
    assert (folder / "rules").is_dir()
    assert (folder / "actions").is_dir()
    assert sorted(p.name for p in folder.iterdir()) == ["actions", "rules"]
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
#  @param  store         store for the test sets
#  @param  testSets      copy of the test sets
#  @return nothing
#
def testCreateExisting(store, testSets):
    with pytest.raises(FileExistsError):
        store.create("Office")
    assert store.summarize("Office").ruleCount == 7


## copy copies all files of a set; the source stays.
#  @param  store         store for the test sets
#  @param  testSets      copy of the test sets
#  @return nothing
#
def testCopy(store, testSets):
    store.copy("Office", "Office 2")
    assert store.summarize("Office 2") == SetSummary("Office 2", 7, 5, ())
    assert ((testSets / "Office 2" / "rules" / "pomodoro.rule").read_text()
            == (testSets / "Office" / "rules" / "pomodoro.rule").read_text())
    assert store.summarize("Office").ruleCount == 7


## copy refuses a missing source and an existing target.
#  @param  store   store for the test sets
#  @return nothing
#
def testCopyErrors(store):
    with pytest.raises(FileNotFoundError):
        store.copy("Kitchen", "Kitchen 2")
    with pytest.raises(FileExistsError):
        store.copy("Office", "Test")
    assert store.summarize("Test").ruleCount == 8


## rename moves the folder with its files.
#  @param  store   store for the test sets
#  @return nothing
#
def testRename(store):
    store.rename("Office", "Work")
    assert store.getNames() == ["Empty", "LivingRoom", "Test", "Work"]
    assert store.summarize("Work").ruleCount == 7


## rename may change only upper and lower case.
#  @param  store   store for the test sets
#  @return nothing
#
def testRenameCaseOnly(store):
    store.rename("Office", "OFFICE")
    assert store.getNames() == ["Empty", "LivingRoom", "OFFICE", "Test"]
    assert store.summarize("OFFICE").ruleCount == 7


## rename refuses a missing set and a name of another set (in any case).
#  @param  store   store for the test sets
#  @return nothing
#
def testRenameErrors(store):
    with pytest.raises(FileNotFoundError):
        store.rename("Kitchen", "Cellar")
    with pytest.raises(FileExistsError):
        store.rename("Office", "test")
    assert store.getNames() == testSetNames


## The store passes on whether the trash is available.
#  @param  testSets      copy of the test sets
#  @param  makeTrash     factory for test trashes
#  @return nothing
#
def testTrashAvailability(testSets, makeTrash):
    assert SetStore(testSets, makeTrash()).isTrashAvailable()
    assert not SetStore(testSets, makeTrash(available=False)).isTrashAvailable()


## moveToTrash gives the set folder to the trash.
#  @param  testSets      copy of the test sets
#  @param  makeTrash     factory for test trashes
#  @return nothing
#
def testMoveToTrash(testSets, makeTrash):
    trash = makeTrash()
    store = SetStore(testSets, trash)
    assert store.moveToTrash("Office") is True
    assert trash.moved == [testSets / "Office"]
    assert "Office" not in store.getNames()


## A failing trash returns False and keeps the set.
#  @param  testSets      copy of the test sets
#  @param  makeTrash     factory for test trashes
#  @return nothing
#
def testMoveToTrashFails(testSets, makeTrash):
    store = SetStore(testSets, makeTrash(succeed=False))
    assert store.moveToTrash("Office") is False
    assert "Office" in store.getNames()


## deletePermanently removes the set with all files; others stay.
#  @param  store         store for the test sets
#  @param  testSets      copy of the test sets
#  @return nothing
#
def testDeletePermanently(store, testSets):
    store.deletePermanently("Test")
    assert not (testSets / "Test").exists()
    assert store.getNames() == ["Empty", "LivingRoom", "Office"]


## deletePermanently refuses a missing set.
#  @param  store   store for the test sets
#  @return nothing
#
def testDeletePermanentlyMissing(store):
    with pytest.raises(FileNotFoundError):
        store.deletePermanently("Kitchen")


## Creates a small template set in the test's folder.
#  @param  folder   where to create the template
#  @return Path     the template folder
#
def makeTemplate(folder):
    template = folder / "template"
    (template / "actions").mkdir(parents=True)
    (template / "actions" / "buzz.action").write_text("Name: Buzz\n")
    (template / ".hidden").write_text("")
    (template / "settings.conf").write_text("Filetype: Buddy Settings\nVersion: 1\nShowSeconds: true\n")
    return template


## create with a template copies its files; hidden files are left out and a
#  missing rules/ folder is created.
#  @param  store         store for the test sets
#  @param  testSets      copy of the test sets
#  @param  tmp_path      pytest's temporary folder
#  @return nothing
#
def testCreateFromTemplate(store, testSets, tmp_path):
    template = makeTemplate(tmp_path)
    store.create("Kitchen", template)
    folder = testSets / "Kitchen"
    assert (folder / "actions" / "buzz.action").read_text() == "Name: Buzz\n"
    assert "ShowSeconds: true" in (folder / "settings.conf").read_text()
    assert (folder / "rules").is_dir()
    assert not (folder / ".hidden").exists()
    assert store.summarize("Kitchen") == SetSummary("Kitchen", 0, 1, ())


## The template itself stays unchanged.
#  @param  store      store for the test sets
#  @param  tmp_path   pytest's temporary folder
#  @return nothing
#
def testCreateFromTemplateKeepsTemplate(store, tmp_path):
    template = makeTemplate(tmp_path)
    store.create("Kitchen", template)
    assert sorted(p.name for p in template.iterdir()) == [".hidden", "actions", "settings.conf"]


## A missing template raises FileNotFoundError and creates no set folder.
#  @param  store         store for the test sets
#  @param  testSets      copy of the test sets
#  @param  tmp_path      pytest's temporary folder
#  @return nothing
#
def testCreateFromMissingTemplate(store, testSets, tmp_path):
    with pytest.raises(FileNotFoundError):
        store.create("Kitchen", tmp_path / "missing")
    assert not (testSets / "Kitchen").exists()


## With a template, an existing set is refused as well.
#  @param  store      store for the test sets
#  @param  tmp_path   pytest's temporary folder
#  @return nothing
#
def testCreateFromTemplateExisting(store, tmp_path):
    with pytest.raises(FileExistsError):
        store.create("Office", makeTemplate(tmp_path))
    assert store.summarize("Office").ruleCount == 7


## readFiles returns the rule files of a set with their text, sorted by name.
#  @param  store      SetStore for the test sets
#  @param  testSets   copy of the test sets
#  @return nothing
#
def testReadFiles(store, testSets):
    files = store.readFiles("Office", "rules", ".rule")
    names = [fileName for fileName, _ in files]
    assert names == sorted(path.name for path in (testSets / "Office" / "rules").glob("*.rule"))
    lunch = dict(files)["lunch.rule"]
    assert lunch == (testSets / "Office" / "rules" / "lunch.rule").read_text(encoding="utf-8")


## readFiles sorts like Buddy (upper case first), skips folders, other
#  extensions and a file named only like the extension.
#  @param  tmp_path   pytest's temporary folder
#  @return nothing
#
def testReadFilesFilterAndOrder(tmp_path):
    rules = tmp_path / "sets" / "A" / "rules"
    rules.mkdir(parents=True)
    for name in ("b.rule", "B.rule", "a.rule", ".rule", "notes.txt", "c.rule.bak"):
        (rules / name).write_text("x", encoding="utf-8")
    (rules / "dir.rule").mkdir()
    store = SetStore(tmp_path / "sets")
    assert [name for name, _ in store.readFiles("A", "rules", ".rule")] == [
        "B.rule", "a.rule", "b.rule"]


## readFiles of a missing folder is empty; an unreadable file gives None as text;
#  bytes that are no UTF-8 do not stop reading.
#  @param  tmp_path   pytest's temporary folder
#  @return nothing
#
def testReadFilesMissingAndUnreadable(tmp_path):
    store = SetStore(tmp_path / "sets")
    (tmp_path / "sets" / "A").mkdir(parents=True)
    assert store.readFiles("A", "rules", ".rule") == []
    rules = tmp_path / "sets" / "A" / "rules"
    rules.mkdir()
    (rules / "bin.rule").write_bytes(b"Name: \xff\n")
    locked = rules / "locked.rule"
    locked.write_text("x", encoding="utf-8")
    locked.chmod(0)
    files = dict(store.readFiles("A", "rules", ".rule"))
    assert "Name: " in files["bin.rule"]
    import os
    if os.geteuid() != 0:
        assert files["locked.rule"] is None
