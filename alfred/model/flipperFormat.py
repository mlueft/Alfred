## Reads Flipper format text ("Key: value" lines, "#" comments) the way the
#  Flipper's FlipperFormat library does: every read searches forward from the
#  current position for its key; rewind() goes back to the start.
#

import re

hexBytePattern = re.compile(r"[0-9A-Fa-f]{2}")
digitsPattern = re.compile(r"[0-9]+")


## Reader for one Flipper format text with a read position (a line index).
#  @param  text   the whole file content
#
class FlipperReader:

    ## Splits the text into lines; the read position is the first line.
    #  @param  text   the whole file content
    #  @return nothing
    #
    def __init__(self, text):
        self.lines = []
        for line in text.splitlines():
            line = line.strip()
            if not line or line.startswith("#") or ":" not in line:
                continue
            key, value = line.split(":", 1)
            self.lines.append((key.strip(), value.strip()))
        self.position = 0

    ## Moves the read position back to the first line.
    #  @return nothing
    #
    def rewind(self):
        self.position = 0

    ## Searches forward for a key and reads its value as text; the read position
    #  moves behind the line found (or to the end if the key is missing).
    #  @param  key   the key, e.g. "Name"
    #  @return str   the value without the leading space; None if the key does
    #                not follow
    #
    def readString(self, key):
        while self.position < len(self.lines):
            lineKey, value = self.lines[self.position]
            self.position += 1
            if lineKey == key:
                return value
        return None

    ## Reads the header: "Filetype" and then "Version".
    #  @return tuple   (filetype, version) with version as int; None if one of them
    #                  is missing or the version is not a number
    #
    def readHeader(self):
        fileType = self.readString("Filetype")
        version = self.readUint32("Version") if fileType is not None else None
        if version is None:
            return None
        return fileType, version[0]

    ## Reads a value as unsigned 32-bit numbers (decimal, separated by spaces).
    #  @param  key     the key
    #  @param  count   the number of values to read
    #  @return list    the numbers (int); None if the key is missing, there are
    #                  fewer values, or one is no unsigned 32-bit number
    #
    def readUint32(self, key, count=1):
        value = self.readString(key)
        if value is None:
            return None
        parts = value.split()
        if len(parts) < count or not all(digitsPattern.fullmatch(part) for part in parts[:count]):
            return None
        numbers = [int(part) for part in parts[:count]]
        return numbers if all(number <= 0xFFFFFFFF for number in numbers) else None

    ## Reads a value as a signed 32-bit number.
    #  @param  key   the key
    #  @return int   the number; None if the key is missing or the value is no
    #                signed 32-bit number
    #
    def readInt32(self, key):
        value = self.readString(key)
        if value is None or not re.fullmatch(r"-?[0-9]+", value):
            return None
        number = int(value)
        return number if -0x80000000 <= number <= 0x7FFFFFFF else None

    ## Reads a value as a boolean ("true" or "false").
    #  @param  key    the key
    #  @return bool   the value; None if the key is missing or the value is neither
    #
    def readBool(self, key):
        return {"true": True, "false": False}.get(self.readString(key))

    ## Reads a value as hex bytes ("00 EF 00 00").
    #  @param  key     the key
    #  @param  count   the number of bytes
    #  @return list    the bytes (int, in file order); None if the key is missing or
    #                  the value is not exactly count hex bytes
    #
    def readHex(self, key, count):
        value = self.readString(key)
        if value is None:
            return None
        parts = value.split()
        if len(parts) != count or not all(hexBytePattern.fullmatch(part) for part in parts):
            return None
        return [int(part, 16) for part in parts]

    ## Counts the values of a key (separated by spaces) without moving the read
    #  position.
    #  @param  key   the key
    #  @return int   the number of values; None if the key does not follow
    #
    def getValueCount(self, key):
        position = self.position
        value = self.readString(key)
        self.position = position
        return None if value is None else len(value.split())

    ## Tells whether the next line that is neither empty nor a comment starts with
    #  the key and a colon; the read position does not move.
    #  @param  key    the key
    #  @return bool   True if this key comes next
    #
    def nextKeyIs(self, key):
        return self.position < len(self.lines) and self.lines[self.position][0] == key
