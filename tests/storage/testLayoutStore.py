## Tests for alfred.storage.layoutStore, derived from its interface promises.
#

import json

from alfred.storage.layoutStore import LayoutStore, getConfigDir, layoutsFileName

sampleLayout = '{"bui_screen": 1, "areas": [{"editor": "Rules"}]}'
otherLayout = '{"bui_screen": 1, "areas": [{"editor": "Sets"}, {"editor": "Info"}]}'


## getConfigDir uses $XDG_CONFIG_HOME/alfred when the variable is set.
#  @param  monkeypatch   pytest helper to set environment variables
#  @param  tmp_path      temporary folder used as XDG_CONFIG_HOME
#  @return nothing
#
def testConfigDirUsesXdgConfigHome(monkeypatch, tmp_path):
    monkeypatch.setenv("XDG_CONFIG_HOME", str(tmp_path / "xdg"))
    assert getConfigDir() == tmp_path / "xdg" / "alfred"


## getConfigDir falls back to ~/.config/alfred when XDG_CONFIG_HOME is not set.
#  @param  isolatedHome   the temporary home folder from conftest.py
#  @return nothing
#
def testConfigDirFallsBackToHomeConfig(isolatedHome):
    assert getConfigDir() == isolatedHome / ".config" / "alfred"


## getConfigDir treats an empty XDG_CONFIG_HOME like a missing one.
#  @param  monkeypatch    pytest helper to set environment variables
#  @param  isolatedHome   the temporary home folder from conftest.py
#  @return nothing
#
def testConfigDirIgnoresEmptyXdgConfigHome(monkeypatch, isolatedHome):
    monkeypatch.setenv("XDG_CONFIG_HOME", "")
    assert getConfigDir() == isolatedHome / ".config" / "alfred"


## Without a path, the store uses layouts.json in the config folder.
#  @param  isolatedHome   the temporary home folder from conftest.py
#  @return nothing
#
def testDefaultPathIsInConfigDir(isolatedHome):
    store = LayoutStore()
    assert store.path == isolatedHome / ".config" / "alfred" / layoutsFileName


## A store whose file does not exist is empty and does not create the file.
#  @param  tmp_path   temporary folder for the layouts file
#  @return nothing
#
def testMissingFileGivesEmptyStoreAndCreatesNothing(tmp_path):
    path = tmp_path / "sub" / "layouts.json"
    store = LayoutStore(path)
    assert store.getNames() == []
    assert not path.exists()
    assert not path.parent.exists()


## Layouts saved by one store are loaded by a new store for the same file.
#  @param  tmp_path   temporary folder for the layouts file
#  @return nothing
#
def testSavedLayoutsAreLoadedAgain(tmp_path):
    path = tmp_path / "layouts.json"
    LayoutStore(path).save("Work", sampleLayout)
    reloaded = LayoutStore(path)
    assert reloaded.getNames() == ["Work"]
    assert reloaded.getLayout("Work") == sampleLayout


## getNames returns the names in the order the layouts were saved.
#  @param  tmp_path   temporary folder for the layouts file
#  @return nothing
#
def testNamesKeepSaveOrder(tmp_path):
    store = LayoutStore(tmp_path / "layouts.json")
    for name in ["Zeta", "Alpha", "Mid"]:
        store.save(name, sampleLayout)
    assert store.getNames() == ["Zeta", "Alpha", "Mid"]
    assert LayoutStore(store.path).getNames() == ["Zeta", "Alpha", "Mid"]


## getLayout returns None for a name that was never saved.
#  @param  tmp_path   temporary folder for the layouts file
#  @return nothing
#
def testGetLayoutOfUnknownNameIsNone(tmp_path):
    store = LayoutStore(tmp_path / "layouts.json")
    store.save("Known", sampleLayout)
    assert store.getLayout("Unknown") is None
    assert store.getLayout("") is None


## getNextName starts with "Layout 1" in an empty store.
#  @param  tmp_path   temporary folder for the layouts file
#  @return nothing
#
def testNextNameInEmptyStoreIsLayout1(tmp_path):
    assert LayoutStore(tmp_path / "layouts.json").getNextName() == "Layout 1"


## getNextName skips names that are taken and fills the first gap.
#  @param  tmp_path   temporary folder for the layouts file
#  @return nothing
#
def testNextNameSkipsUsedNamesAndFillsGaps(tmp_path):
    store = LayoutStore(tmp_path / "layouts.json")
    store.save("Layout 1", sampleLayout)
    assert store.getNextName() == "Layout 2"
    store.save("Layout 3", sampleLayout)
    assert store.getNextName() == "Layout 2"


## getNextName does not change the store (it only proposes a name).
#  @param  tmp_path   temporary folder for the layouts file
#  @return nothing
#
def testNextNameDoesNotSave(tmp_path):
    store = LayoutStore(tmp_path / "layouts.json")
    store.getNextName()
    assert store.getNames() == []


## save with an existing name overwrites the layout and keeps one entry in its place.
#  @param  tmp_path   temporary folder for the layouts file
#  @return nothing
#
def testSaveOverwritesExistingName(tmp_path):
    store = LayoutStore(tmp_path / "layouts.json")
    store.save("A", sampleLayout)
    store.save("B", sampleLayout)
    store.save("A", otherLayout)
    assert store.getNames() == ["A", "B"]
    assert LayoutStore(store.path).getLayout("A") == otherLayout


## save creates missing folders and leaves no temporary file behind.
#  @param  tmp_path   temporary folder for the layouts file
#  @return nothing
#
def testSaveCreatesFoldersAndLeavesNoTempFile(tmp_path):
    path = tmp_path / "a" / "b" / "layouts.json"
    LayoutStore(path).save("X", sampleLayout)
    assert path.exists()
    assert [p.name for p in path.parent.iterdir()] == ["layouts.json"]


## save writes a JSON file with the layouts under the key "layouts".
#  @param  tmp_path   temporary folder for the layouts file
#  @return nothing
#
def testSaveWritesJsonWithLayoutsKey(tmp_path):
    path = tmp_path / "layouts.json"
    LayoutStore(path).save("X", sampleLayout)
    data = json.loads(path.read_text(encoding="utf-8"))
    assert data == {"layouts": {"X": sampleLayout}}


## Names with umlauts and other non-ASCII characters survive saving and loading.
#  @param  tmp_path   temporary folder for the layouts file
#  @return nothing
#
def testNonAsciiNamesRoundTrip(tmp_path):
    path = tmp_path / "layouts.json"
    LayoutStore(path).save("Wohnzimmer – Übersicht ✓", sampleLayout)
    assert LayoutStore(path).getNames() == ["Wohnzimmer – Übersicht ✓"]


## delete removes a saved layout, returns True and writes the change to the file.
#  @param  tmp_path   temporary folder for the layouts file
#  @return nothing
#
def testDeleteRemovesLayoutAndWritesFile(tmp_path):
    path = tmp_path / "layouts.json"
    store = LayoutStore(path)
    store.save("A", sampleLayout)
    store.save("B", otherLayout)
    assert store.delete("A") is True
    assert store.getNames() == ["B"]
    assert store.getLayout("A") is None
    assert LayoutStore(path).getNames() == ["B"]


## delete of the last layout leaves an empty but valid file.
#  @param  tmp_path   temporary folder for the layouts file
#  @return nothing
#
def testDeleteLastLayoutLeavesEmptyFile(tmp_path):
    path = tmp_path / "layouts.json"
    store = LayoutStore(path)
    store.save("Only", sampleLayout)
    assert store.delete("Only") is True
    assert json.loads(path.read_text(encoding="utf-8")) == {"layouts": {}}


## delete of an unknown name returns False and changes nothing.
#  @param  tmp_path   temporary folder for the layouts file
#  @return nothing
#
def testDeleteUnknownNameChangesNothing(tmp_path):
    path = tmp_path / "layouts.json"
    store = LayoutStore(path)
    store.save("A", sampleLayout)
    before = path.read_text(encoding="utf-8")
    assert store.delete("Unknown") is False
    assert store.delete("") is False
    assert store.getNames() == ["A"]
    assert path.read_text(encoding="utf-8") == before


## delete in a store without a file returns False and does not create the file.
#  @param  tmp_path   temporary folder for the layouts file
#  @return nothing
#
def testDeleteWithoutFileCreatesNothing(tmp_path):
    path = tmp_path / "layouts.json"
    assert LayoutStore(path).delete("A") is False
    assert not path.exists()


## delete matches the name exactly (no trimming, case-sensitive).
#  @param  tmp_path   temporary folder for the layouts file
#  @return nothing
#
def testDeleteMatchesNameExactly(tmp_path):
    store = LayoutStore(tmp_path / "layouts.json")
    store.save("Work", sampleLayout)
    assert store.delete("work") is False
    assert store.delete(" Work ") is False
    assert store.getNames() == ["Work"]


## A deleted name becomes free again for getNextName.
#  @param  tmp_path   temporary folder for the layouts file
#  @return nothing
#
def testDeletedNameIsFreeForNextName(tmp_path):
    store = LayoutStore(tmp_path / "layouts.json")
    store.save("Layout 1", sampleLayout)
    store.save("Layout 2", sampleLayout)
    store.delete("Layout 1")
    assert store.getNextName() == "Layout 1"
