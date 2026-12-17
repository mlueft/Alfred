## Tests for alfred.model.buddySettings, derived from its interface promises.
#

from alfred.model.buddySettings import formatSettings, settingsDefaults


## Splits a settings text into its header lines and a dict of the key lines.
#  @param  text    the file text
#  @return tuple   (list of the first two lines, dict key -> value text)
#
def parse(text):
    lines = text.splitlines()
    values = dict(line.split(": ", 1) for line in lines[2:])
    return lines[:2], values


## Buddy's 22 settings keys with their defaults from core/settings.c.
#  @return nothing
#
def testDefaultsMatchBuddy():
    assert len(settingsDefaults) == 22
    assert settingsDefaults["ShowSeconds"] is False
    assert settingsDefaults["ModuleSubGhz"] is False
    assert settingsDefaults["KeysEverywhere"] is False
    assert settingsDefaults["CockpitAtStart"] is False
    assert sum(settingsDefaults.values()) == 18


## Without values, the text has the header and all keys with default values.
#  @return nothing
#
def testFormatDefaults():
    text = formatSettings()
    header, values = parse(text)
    assert header == ["Filetype: Buddy Settings", "Version: 1"]
    assert list(values) == list(settingsDefaults)
    assert values["ShowClock"] == "true"
    assert values["ShowSeconds"] == "false"
    assert text.endswith("\n")


## Given values replace the defaults; missing keys keep their default.
#  @return nothing
#
def testFormatGivenValues():
    _, values = parse(formatSettings({"ShowSeconds": True, "ModuleIr": False}))
    assert values["ShowSeconds"] == "true"
    assert values["ModuleIr"] == "false"
    assert values["ShowClock"] == "true"


## Unknown keys are ignored.
#  @return nothing
#
def testFormatIgnoresUnknownKeys():
    _, values = parse(formatSettings({"NoSuchKey": True}))
    assert "NoSuchKey" not in values
    assert len(values) == 22


## The text equals the settings.conf of the example set "Empty" (all defaults).
#  @param  exampleSets   copy of the example sets
#  @return nothing
#
def testFormatMatchesExampleFile(exampleSets):
    assert formatSettings() == (exampleSets / "Empty" / "settings.conf").read_text()
