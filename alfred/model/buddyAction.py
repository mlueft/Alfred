## Buddy's action files (apps_data/buddy/actions/*.action). For now only the
#  name of an action is read, so that rules can be checked for missing actions.
#

from alfred.model.flipperFormat import FlipperReader

actionFileType = "Buddy Action"
actionFileVersion = 1
actionFileExt = ".action"
maxActions = 32  # Buddy loads at most this many action files
nameLength = 31  # longer action names are cut off


## Reads the name of an action like Buddy: the value of "Name" if the header is
#  right, otherwise the file name.
#  @param  text       the file content; None = the file cannot be read
#  @param  fileName   the file name in the actions folder
#  @return str        the action name (at most 31 characters, like in Buddy)
#
def readActionName(text, fileName):
    if text is None:
        return fileName[:nameLength]
    reader = FlipperReader(text)
    if reader.readHeader() != (actionFileType, actionFileVersion):
        return fileName[:nameLength]
    reader.rewind()
    name = reader.readString("Name")
    return (fileName if name is None else name)[:nameLength]
