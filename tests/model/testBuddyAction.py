## Tests for alfred/model/buddyAction.py: reading the name of an action file
#  like Buddy.
#

from alfred.model.buddyAction import readActionName


## The name is the value of "Name".
#  @return nothing
#
def testReadActionName():
    text = "Filetype: Buddy Action\nVersion: 1\nName: Open gate\nStep: vibration\n"
    assert readActionName(text, "gate.action") == "Open gate"


## Without a valid header, without "Name" or without a readable file, the name
#  is the file name.
#  @return nothing
#
def testReadActionNameFallsBackToFileName():
    assert readActionName("Filetype: Buddy Rule\nVersion: 1\nName: X\n", "a.action") == "a.action"
    assert readActionName("Filetype: Buddy Action\nVersion: 2\nName: X\n", "a.action") == "a.action"
    assert readActionName("Filetype: Buddy Action\nVersion: 1\n", "a.action") == "a.action"
    assert readActionName(None, "a.action") == "a.action"


## Names (and file names used as names) are cut off at 31 characters.
#  @return nothing
#
def testReadActionNameIsCut():
    text = "Filetype: Buddy Action\nVersion: 1\nName: " + "N" * 40 + "\n"
    assert readActionName(text, "a.action") == "N" * 31
    assert readActionName(None, "f" * 40 + ".action") == ("f" * 40 + ".action")[:31]
