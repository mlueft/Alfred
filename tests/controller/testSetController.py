## Tests for alfred.controller.setController, derived from its interface promises.
#

import pytest

from alfred.controller.setController import (SetController, SetError, TrashUnavailableError,
                                             deletedPermanently, deletedToTrash, maxNameLength)
from alfred.storage.appConfig import AppConfig


## A controller whose config points to a copy of the test sets.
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


## A controller without a sets folder.
#  @param  tmp_path        pytest's temporary folder
#  @param  makeTrash       factory for test trashes
#  @return SetController   the controller
#
@pytest.fixture
def emptyController(tmp_path, makeTrash):
    return SetController(AppConfig(tmp_path / "alfred.conf"), makeTrash())


## Records how often the controller called its listener.
#  @param  controller   the controller to listen to
#  @return list         grows by one entry per call
#
def countCalls(controller):
    calls = []
    controller.addListener(lambda: calls.append(1))
    return calls


# ---------------------------------------------------------------- sets folder


## Without a stored folder, getSetsFolder returns None.
#  @param  emptyController   controller without a sets folder
#  @return nothing
#
def testNoSetsFolder(emptyController):
    assert emptyController.getSetsFolder() is None


## setSetsFolder stores the absolute path, creates a missing folder and calls listeners.
#  @param  emptyController   controller without a sets folder
#  @param  tmp_path          pytest's temporary folder
#  @param  monkeypatch       pytest helper to change the working folder
#  @return nothing
#
def testSetSetsFolder(emptyController, tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    calls = countCalls(emptyController)
    result = emptyController.setSetsFolder("relative/sets")
    assert result == str(tmp_path / "relative" / "sets")
    assert (tmp_path / "relative" / "sets").is_dir()
    assert emptyController.getSetsFolder() == result
    assert AppConfig(tmp_path / "alfred.conf").getSetsFolder() == result
    assert calls


## "~" in the folder path is the home folder.
#  @param  emptyController   controller without a sets folder
#  @param  isolatedHome      the temporary home folder
#  @return nothing
#
def testSetSetsFolderExpandsHome(emptyController, isolatedHome):
    assert emptyController.setSetsFolder("~/Buddy-Sets") == str(isolatedHome / "Buddy-Sets")


## An empty path or a file is refused; nothing is stored.
#  @param  emptyController   controller without a sets folder
#  @param  tmp_path          pytest's temporary folder
#  @return nothing
#
def testSetSetsFolderErrors(emptyController, tmp_path):
    (tmp_path / "file").write_text("")
    for bad in ["", "   ", tmp_path / "file"]:
        with pytest.raises(SetError):
            emptyController.setSetsFolder(bad)
    assert emptyController.getSetsFolder() is None


## Changing the folder keeps the active set only if the new folder has it.
#  @param  controller   controller for the test sets
#  @param  tmp_path     pytest's temporary folder
#  @return nothing
#
def testSetSetsFolderChecksActiveSet(controller, tmp_path):
    controller.setActiveSet("Office")
    other = tmp_path / "other"
    (other / "office").mkdir(parents=True)
    controller.setSetsFolder(other)
    assert controller.getActiveSet() == "office"
    controller.setSetsFolder(tmp_path / "empty")
    assert controller.getActiveSet() is None


# ---------------------------------------------------------------- listing


## listSets returns a summary per set, sorted by name.
#  @param  controller   controller for the test sets
#  @return nothing
#
def testListSets(controller):
    sets = controller.listSets()
    assert [s.name for s in sets] == ["Empty", "LivingRoom", "Office", "Test"]
    office = sets[2]
    assert (office.ruleCount, office.actionCount, office.isComplete) == (7, 5, True)


## Without a sets folder, listSets raises SetError.
#  @param  emptyController   controller without a sets folder
#  @return nothing
#
def testListSetsWithoutFolder(emptyController):
    with pytest.raises(SetError):
        emptyController.listSets()


## A stored folder that was removed later has no sets.
#  @param  controller    controller for the test sets
#  @param  testSets      copy of the test sets
#  @return nothing
#
def testListSetsOfRemovedFolder(controller, testSets):
    import shutil
    shutil.rmtree(testSets)
    assert controller.listSets() == []


# ---------------------------------------------------------------- names


## validateName returns the name without spaces at both ends.
#  @param  controller   controller for the test sets
#  @return nothing
#
def testValidateNameStrips(controller):
    assert controller.validateName("  Kitchen 2_b-c ") == "Kitchen 2_b-c"


## Letters with umlauts and digits are allowed.
#  @param  controller   controller for the test sets
#  @return nothing
#
def testValidateNameAllowsUmlauts(controller):
    assert controller.validateName("Küche 1") == "Küche 1"


## Exactly 31 characters are allowed, 32 are not.
#  @param  controller   controller for the test sets
#  @return nothing
#
def testValidateNameLength(controller):
    assert maxNameLength == 31
    assert controller.validateName("a" * 31) == "a" * 31
    with pytest.raises(SetError):
        controller.validateName("a" * 32)


## Empty names and other characters are refused.
#  @param  controller   controller for the test sets
#  @param  name         an invalid name
#  @return nothing
#
@pytest.mark.parametrize("name", ["", "   ", "a/b", "a\\b", "..", ".hidden", "a.b",
                                  "a:b", "a*b", "tab\there", "line\nbreak"])
def testValidateNameRefusesInvalid(controller, name):
    with pytest.raises(SetError):
        controller.validateName(name)


## A name of an existing set is refused, ignoring case.
#  @param  controller   controller for the test sets
#  @return nothing
#
def testValidateNameRefusesDuplicates(controller):
    for name in ["Office", "office", " OFFICE "]:
        with pytest.raises(SetError):
            controller.validateName(name)


## With ignore, the name of that set is allowed (renaming, also case only).
#  @param  controller   controller for the test sets
#  @return nothing
#
def testValidateNameIgnore(controller):
    assert controller.validateName("OFFICE", ignore="Office") == "OFFICE"
    with pytest.raises(SetError):
        controller.validateName("Test", ignore="Office")


## resolveName finds a set ignoring case and spaces at both ends.
#  @param  controller   controller for the test sets
#  @return nothing
#
def testResolveName(controller):
    assert controller.resolveName(" office ") == "Office"
    with pytest.raises(SetError):
        controller.resolveName("Kitchen")


## Without a sets folder, resolveName raises SetError.
#  @param  emptyController   controller without a sets folder
#  @return nothing
#
def testResolveNameWithoutFolder(emptyController):
    with pytest.raises(SetError):
        emptyController.resolveName("Office")


# ---------------------------------------------------------------- create


## createSet creates the set, makes it active and calls listeners.
#  @param  controller   controller for the test sets
#  @return nothing
#
def testCreateSet(controller):
    calls = countCalls(controller)
    assert controller.createSet(" Kitchen ") == "Kitchen"
    assert "Kitchen" in [s.name for s in controller.listSets()]
    assert controller.getActiveSet() == "Kitchen"
    assert calls


## Without a name, createSet uses the first free automatic name.
#  @param  controller   controller for the test sets
#  @return nothing
#
def testCreateSetAutomaticNames(controller):
    assert controller.createSet() == "New Set"
    assert controller.createSet() == "New Set 2"
    assert controller.createSet() == "New Set 3"
    controller.deleteSet("New Set 2", permanent=True)
    assert controller.createSet() == "New Set 2"


## createSet refuses invalid and used names.
#  @param  controller   controller for the test sets
#  @return nothing
#
def testCreateSetErrors(controller):
    for bad in ["office", "a/b", ""]:
        with pytest.raises(SetError):
            controller.createSet(bad)


## Without a sets folder, createSet raises SetError.
#  @param  emptyController   controller without a sets folder
#  @return nothing
#
def testCreateSetWithoutFolder(emptyController):
    with pytest.raises(SetError):
        emptyController.createSet("Kitchen")


# ---------------------------------------------------------------- duplicate


## duplicateSet copies under the given name and makes the copy active.
#  @param  controller   controller for the test sets
#  @return nothing
#
def testDuplicateSet(controller):
    assert controller.duplicateSet("office", "Work") == "Work"
    work = [s for s in controller.listSets() if s.name == "Work"][0]
    assert work.ruleCount == 7
    assert controller.getActiveSet() == "Work"


## Without a target, the copy is named "<source> copy", then "… copy 2".
#  @param  controller   controller for the test sets
#  @return nothing
#
def testDuplicateSetAutomaticNames(controller):
    assert controller.duplicateSet("Office") == "Office copy"
    assert controller.duplicateSet("Office") == "Office copy 2"


## An automatic copy name is shortened so that it fits into 31 characters.
#  @param  controller   controller for the test sets
#  @return nothing
#
def testDuplicateSetShortensLongNames(controller):
    longName = controller.createSet("x" * 31)
    first = controller.duplicateSet(longName)
    second = controller.duplicateSet(longName)
    assert first.endswith(" copy") and len(first) <= 31
    assert second.endswith(" copy 2") and len(second) <= 31


## duplicateSet refuses a missing source and an invalid target.
#  @param  controller   controller for the test sets
#  @return nothing
#
def testDuplicateSetErrors(controller):
    with pytest.raises(SetError):
        controller.duplicateSet("Kitchen")
    with pytest.raises(SetError):
        controller.duplicateSet("Office", "test")


# ---------------------------------------------------------------- rename


## renameSet renames; the active set follows; listeners are called.
#  @param  controller   controller for the test sets
#  @return nothing
#
def testRenameSet(controller):
    controller.setActiveSet("Office")
    calls = countCalls(controller)
    assert controller.renameSet("office", " Work ") == "Work"
    assert controller.getActiveSet() == "Work"
    assert calls


## Renaming another set keeps the active set.
#  @param  controller   controller for the test sets
#  @return nothing
#
def testRenameOtherSetKeepsActive(controller):
    controller.setActiveSet("Office")
    controller.renameSet("Test", "Lab")
    assert controller.getActiveSet() == "Office"


## renameSet allows a change of case only.
#  @param  controller   controller for the test sets
#  @return nothing
#
def testRenameSetCaseOnly(controller):
    assert controller.renameSet("Office", "OFFICE") == "OFFICE"
    assert "OFFICE" in [s.name for s in controller.listSets()]


## renameSet refuses a missing set and an invalid or used new name.
#  @param  controller   controller for the test sets
#  @return nothing
#
def testRenameSetErrors(controller):
    with pytest.raises(SetError):
        controller.renameSet("Kitchen", "Cellar")
    for bad in ["test", "", "a/b"]:
        with pytest.raises(SetError):
            controller.renameSet("Office", bad)


# ---------------------------------------------------------------- delete


## deleteSet moves the set to the trash by default.
#  @param  tmp_path      pytest's temporary folder
#  @param  testSets      copy of the test sets
#  @param  makeTrash     factory for test trashes
#  @return nothing
#
def testDeleteSetToTrash(tmp_path, testSets, makeTrash):
    trash = makeTrash()
    config = AppConfig(tmp_path / "alfred.conf")
    config.setSetsFolder(testSets)
    controller = SetController(config, trash)
    calls = countCalls(controller)
    assert controller.deleteSet("office") == deletedToTrash
    assert trash.moved == [testSets / "Office"]
    assert "Office" not in [s.name for s in controller.listSets()]
    assert calls


## With permanent=True, the set is deleted without the trash.
#  @param  tmp_path      pytest's temporary folder
#  @param  testSets      copy of the test sets
#  @param  makeTrash     factory for test trashes
#  @return nothing
#
def testDeleteSetPermanently(tmp_path, testSets, makeTrash):
    trash = makeTrash()
    config = AppConfig(tmp_path / "alfred.conf")
    config.setSetsFolder(testSets)
    controller = SetController(config, trash)
    assert controller.deleteSet("Office", permanent=True) == deletedPermanently
    assert trash.moved == []
    assert not (testSets / "Office").exists()


## Without a trash, deleteSet raises TrashUnavailableError and keeps the set.
#  @param  tmp_path      pytest's temporary folder
#  @param  testSets      copy of the test sets
#  @param  makeTrash     factory for test trashes
#  @return nothing
#
def testDeleteSetWithoutTrash(tmp_path, testSets, makeTrash):
    config = AppConfig(tmp_path / "alfred.conf")
    config.setSetsFolder(testSets)
    controller = SetController(config, makeTrash(available=False))
    assert not controller.isTrashAvailable()
    with pytest.raises(TrashUnavailableError):
        controller.deleteSet("Office")
    assert (testSets / "Office").exists()
    assert controller.deleteSet("Office", permanent=True) == deletedPermanently


## A failing trash raises SetError and keeps the set.
#  @param  tmp_path      pytest's temporary folder
#  @param  testSets      copy of the test sets
#  @param  makeTrash     factory for test trashes
#  @return nothing
#
def testDeleteSetTrashFails(tmp_path, testSets, makeTrash):
    config = AppConfig(tmp_path / "alfred.conf")
    config.setSetsFolder(testSets)
    controller = SetController(config, makeTrash(succeed=False))
    with pytest.raises(SetError) as error:
        controller.deleteSet("Office")
    assert not isinstance(error.value, TrashUnavailableError)
    assert (testSets / "Office").exists()


## Deleting the active set leaves no active set; deleting another keeps it.
#  @param  controller   controller for the test sets
#  @return nothing
#
def testDeleteSetActive(controller):
    controller.setActiveSet("Office")
    controller.deleteSet("Test")
    assert controller.getActiveSet() == "Office"
    controller.deleteSet("Office")
    assert controller.getActiveSet() is None


## deleteSet refuses a missing set.
#  @param  controller   controller for the test sets
#  @return nothing
#
def testDeleteSetMissing(controller):
    with pytest.raises(SetError):
        controller.deleteSet("Kitchen")


# ---------------------------------------------------------------- active set


## Without a choice, there is no active set.
#  @param  controller   controller for the test sets
#  @return nothing
#
def testNoActiveSet(controller):
    assert controller.getActiveSet() is None


## setActiveSet stores the name as on disk and calls listeners.
#  @param  controller   controller for the test sets
#  @param  tmp_path     pytest's temporary folder
#  @return nothing
#
def testSetActiveSet(controller, tmp_path):
    calls = countCalls(controller)
    assert controller.setActiveSet("office") == "Office"
    assert controller.getActiveSet() == "Office"
    assert AppConfig(tmp_path / "alfred.conf").getActiveSet() == "Office"
    assert calls


## setActiveSet(None) removes the active set.
#  @param  controller   controller for the test sets
#  @return nothing
#
def testSetActiveSetNone(controller):
    controller.setActiveSet("Office")
    assert controller.setActiveSet(None) is None
    assert controller.getActiveSet() is None


## setActiveSet refuses a missing set and keeps the old one.
#  @param  controller   controller for the test sets
#  @return nothing
#
def testSetActiveSetMissing(controller):
    controller.setActiveSet("Office")
    with pytest.raises(SetError):
        controller.setActiveSet("Kitchen")
    assert controller.getActiveSet() == "Office"


## A stored active set whose folder was removed counts as no active set.
#  @param  controller    controller for the test sets
#  @param  testSets      copy of the test sets
#  @return nothing
#
def testActiveSetRemovedOutside(controller, testSets):
    import shutil
    controller.setActiveSet("Office")
    shutil.rmtree(testSets / "Office")
    assert controller.getActiveSet() is None


# ---------------------------------------------------------------- template


## By default, a new set is a copy of the template shipped with Alfred.
#  @param  controller    controller for the test sets
#  @param  testSets      copy of the test sets
#  @return nothing
#
def testCreateSetUsesShippedTemplate(controller, testSets):
    from alfred.storage.templates import getTemplateSetFolder
    controller.createSet("Kitchen")
    template = getTemplateSetFolder()
    for name in ["buzz.action", "demo.action"]:
        assert ((testSets / "Kitchen" / "actions" / name).read_text()
                == (template / "actions" / name).read_text())
    kitchen = [s for s in controller.listSets() if s.name == "Kitchen"][0]
    assert (kitchen.ruleCount, kitchen.actionCount, kitchen.isComplete) == (0, 2, True)


## A given template is used for new sets.
#  @param  tmp_path      pytest's temporary folder
#  @param  testSets      copy of the test sets
#  @param  makeTrash     factory for test trashes
#  @return nothing
#
def testCreateSetUsesGivenTemplate(tmp_path, testSets, makeTrash):
    config = AppConfig(tmp_path / "alfred.conf")
    config.setSetsFolder(testSets)
    controller = SetController(config, makeTrash(), template=testSets / "Office")
    controller.createSet("Work")
    work = [s for s in controller.listSets() if s.name == "Work"][0]
    assert (work.ruleCount, work.actionCount) == (7, 5)


## A missing template is a SetError; no set is created.
#  @param  tmp_path      pytest's temporary folder
#  @param  testSets      copy of the test sets
#  @param  makeTrash     factory for test trashes
#  @return nothing
#
def testCreateSetMissingTemplate(tmp_path, testSets, makeTrash):
    config = AppConfig(tmp_path / "alfred.conf")
    config.setSetsFolder(testSets)
    controller = SetController(config, makeTrash(), template=tmp_path / "missing")
    with pytest.raises(SetError):
        controller.createSet("Work")
    assert "Work" not in [s.name for s in controller.listSets()]


# ---------------------------------------------------------------- folder exists


## hasSetsFolder is False without a chosen folder.
#  @param  emptyController   controller without a sets folder
#  @return nothing
#
def testHasSetsFolderWithoutFolder(emptyController):
    assert emptyController.hasSetsFolder() is False


## hasSetsFolder is True for a chosen, existing folder.
#  @param  controller   controller for the test sets
#  @return nothing
#
def testHasSetsFolderExisting(controller):
    assert controller.hasSetsFolder() is True


## hasSetsFolder is False if the chosen folder was removed; the choice stays.
#  @param  controller   controller for the test sets
#  @param  testSets     copy of the test sets
#  @return nothing
#
def testHasSetsFolderRemoved(controller, testSets):
    import shutil
    shutil.rmtree(testSets)
    assert controller.hasSetsFolder() is False
    assert controller.getSetsFolder() == str(testSets)
