## Tests for alfred.storage.appConfig, derived from its interface promises.
#

from alfred.storage.appConfig import AppConfig


## Without a path, the file is alfred.conf in ~/.config/alfred.
#  @param  isolatedHome   the temporary home folder
#  @return nothing
#
def testDefaultPath(isolatedHome):
    assert AppConfig().getPath() == isolatedHome / ".config" / "alfred" / "alfred.conf"


## XDG_CONFIG_HOME moves the default path.
#  @param  tmp_path      pytest's temporary folder
#  @param  monkeypatch   pytest helper to set environment variables
#  @return nothing
#
def testDefaultPathFollowsXdg(tmp_path, monkeypatch):
    monkeypatch.setenv("XDG_CONFIG_HOME", str(tmp_path / "xdg"))
    assert AppConfig().getPath() == tmp_path / "xdg" / "alfred" / "alfred.conf"


## A missing file means no values; reading does not create the file.
#  @param  tmp_path   pytest's temporary folder
#  @return nothing
#
def testMissingFileIsEmpty(tmp_path):
    path = tmp_path / "alfred.conf"
    config = AppConfig(path)
    assert config.getSetsFolder() is None
    assert config.getActiveSet() is None
    assert not path.exists()


## Stored values are written and read back by a new object.
#  @param  tmp_path   pytest's temporary folder
#  @return nothing
#
def testValuesAreWrittenAndReadBack(tmp_path):
    path = tmp_path / "sub" / "alfred.conf"
    config = AppConfig(path)
    config.setSetsFolder(tmp_path / "My Sets")
    config.setActiveSet("Office")
    assert path.exists()
    again = AppConfig(path)
    assert again.getSetsFolder() == str(tmp_path / "My Sets")
    assert again.getActiveSet() == "Office"


## setActiveSet(None) removes the active set; the folder stays.
#  @param  tmp_path   pytest's temporary folder
#  @return nothing
#
def testRemoveActiveSet(tmp_path):
    path = tmp_path / "alfred.conf"
    config = AppConfig(path)
    config.setSetsFolder("/x")
    config.setActiveSet("Office")
    config.setActiveSet(None)
    again = AppConfig(path)
    assert again.getActiveSet() is None
    assert again.getSetsFolder() == "/x"


## Upper and lower case of names and paths are kept.
#  @param  tmp_path   pytest's temporary folder
#  @return nothing
#
def testCaseIsKept(tmp_path):
    path = tmp_path / "alfred.conf"
    AppConfig(path).setActiveSet("LivingRoom")
    assert AppConfig(path).getActiveSet() == "LivingRoom"


## An unreadable file counts as empty.
#  @param  tmp_path   pytest's temporary folder
#  @return nothing
#
def testBrokenFileIsEmpty(tmp_path):
    path = tmp_path / "alfred.conf"
    path.write_text("this is no ini file\n[[[")
    config = AppConfig(path)
    assert config.getSetsFolder() is None
    assert config.getActiveSet() is None
