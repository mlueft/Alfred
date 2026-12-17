## Tests for alfred/model/flipperFormat.py: reading Flipper format text like
#  the Flipper's FlipperFormat library.
#

from alfred.model.flipperFormat import FlipperReader

sample = """Filetype: Buddy Rule
Version: 1
# a comment
Name: Radio on
Enabled: true

Trigger: ir
Protocol: NECext
Address: 00 EF 00 00
Command: 03 fc 00 00
Timings: 9000 4500 560
Level: -12
"""


## readString finds a key and returns its value.
#  @return nothing
#
def testReadString():
    reader = FlipperReader(sample)
    assert reader.readString("Name") == "Radio on"


## A missing key gives None.
#  @return nothing
#
def testReadStringMissing():
    assert FlipperReader(sample).readString("Action") is None


## Reads search forward only: a key before the read position is not found until
#  rewind().
#  @return nothing
#
def testReadsForwardAndRewind():
    reader = FlipperReader(sample)
    assert reader.readString("Trigger") == "ir"
    assert reader.readString("Name") is None
    reader.rewind()
    assert reader.readString("Name") == "Radio on"


## Comment lines are skipped, also a comment that looks like a key.
#  @return nothing
#
def testCommentsAreSkipped():
    reader = FlipperReader("# Name: hidden\nName: shown\n")
    assert reader.readString("Name") == "shown"


## Keys are compared exactly (case and full key, not a prefix).
#  @return nothing
#
def testKeyMatchesExactly():
    reader = FlipperReader("Names: x\nname: y\nName: z\n")
    assert reader.readString("Name") == "z"


## An empty value is an empty string; spaces at the end of a line are removed.
#  @return nothing
#
def testEmptyValueAndTrailingSpaces():
    reader = FlipperReader("Name:\nAction: Buzz   \r\n")
    assert reader.readString("Name") == ""
    assert reader.readString("Action") == "Buzz"


## readHeader reads Filetype and Version.
#  @return nothing
#
def testReadHeader():
    assert FlipperReader(sample).readHeader() == ("Buddy Rule", 1)


## A header without a number as version is no header.
#  @return nothing
#
def testReadHeaderBadVersion():
    assert FlipperReader("Filetype: Buddy Rule\nVersion: one\n").readHeader() is None
    assert FlipperReader("Filetype: Buddy Rule\n").readHeader() is None
    assert FlipperReader("").readHeader() is None


## readUint32 reads one or several unsigned numbers.
#  @return nothing
#
def testReadUint32():
    reader = FlipperReader(sample)
    assert reader.readUint32("Version") == [1]
    assert reader.readUint32("Timings", 3) == [9000, 4500, 560]


## readUint32 refuses negative numbers, text, too few values and numbers that do
#  not fit into 32 bits.
#  @return nothing
#
def testReadUint32Invalid():
    assert FlipperReader("Level: -12\n").readUint32("Level") is None
    assert FlipperReader("Level: abc\n").readUint32("Level") is None
    assert FlipperReader("Level: 1 2\n").readUint32("Level", 3) is None
    assert FlipperReader("Level: 4294967296\n").readUint32("Level") is None
    assert FlipperReader("Level: 4294967295\n").readUint32("Level") == [4294967295]
    assert FlipperReader("Level:\n").readUint32("Level") is None


## readInt32 reads negative and positive numbers.
#  @return nothing
#
def testReadInt32():
    assert FlipperReader(sample).readInt32("Level") == -12
    assert FlipperReader("Level: 40\n").readInt32("Level") == 40
    assert FlipperReader("Level: 4.5\n").readInt32("Level") is None


## readBool reads only "true" and "false".
#  @return nothing
#
def testReadBool():
    assert FlipperReader("Enabled: true\n").readBool("Enabled") is True
    assert FlipperReader("Enabled: false\n").readBool("Enabled") is False
    assert FlipperReader("Enabled: yes\n").readBool("Enabled") is None
    assert FlipperReader("").readBool("Enabled") is None


## readHex reads exactly the given number of hex bytes (any case).
#  @return nothing
#
def testReadHex():
    reader = FlipperReader(sample)
    assert reader.readHex("Address", 4) == [0x00, 0xEF, 0x00, 0x00]
    assert reader.readHex("Command", 4) == [0x03, 0xFC, 0x00, 0x00]


## readHex refuses too few bytes, too many bytes and bad digits.
#  @return nothing
#
def testReadHexInvalid():
    assert FlipperReader("Key: 00 01 02\n").readHex("Key", 4) is None
    assert FlipperReader("Key: 00 01 02 03 04\n").readHex("Key", 4) is None
    assert FlipperReader("Key: 00 01 02 0G\n").readHex("Key", 4) is None
    assert FlipperReader("Key: 000 01 02\n").readHex("Key", 3) is None


## getValueCount counts the values without moving the read position.
#  @return nothing
#
def testGetValueCount():
    reader = FlipperReader(sample)
    assert reader.getValueCount("Timings") == 3
    assert reader.readString("Name") == "Radio on"
    assert reader.getValueCount("Missing") is None


## nextKeyIs looks only at the next line that is no comment or empty line.
#  @return nothing
#
def testNextKeyIs():
    reader = FlipperReader("Key: up\n\n# comment\nPress: long\nGap: 5\n")
    assert reader.readString("Key") == "up"
    assert reader.nextKeyIs("Press")
    assert not reader.nextKeyIs("Gap")
    assert reader.readString("Press") == "long"
    assert reader.nextKeyIs("Gap")
    assert not FlipperReader("Pressure: 1\n").nextKeyIs("Press")
    assert not FlipperReader("").nextKeyIs("Press")
