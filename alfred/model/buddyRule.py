## Buddy's rule files (apps_data/buddy/rules/*.rule): reading and checking them
#  the way Buddy does (core/rule.c), and short texts for showing them.
#  Buddy's source code is authoritative for the format.
#

import re
from dataclasses import dataclass, field, replace

from alfred.model.flipperFormat import FlipperReader

ruleFileType = "Buddy Rule"
ruleFileVersion = 1
ruleFileExt = ".rule"
maxRules = 32           # Buddy loads at most this many rule files
maxFileNameLength = 47  # longer file names cannot be opened by Buddy
nameLength = 31         # longer rule and action names are cut off
errorLength = 31        # longer error texts are cut off
limitMax = 1000

# Trigger kinds as written in the file, and Buddy's display labels.
triggerLabels = {
    "manual": "Manual", "ir": "IR", "subghz": "RF", "gpio": "GPIO", "battery": "BAT",
    "usb": "USB", "time": "TIME", "countdown": "Countdown", "startup": "Startup",
    "shutdown": "Shutdown", "idle": "Idle", "button": "Key", "calendar": "Calendar",
    "charging": "Charging", "temperature": "Temp", "interval": "Interval",
    "sequence": "Sequence", "irraw": "IR RAW",
}

# IR protocols the Flipper knows (infrared_get_protocol_by_name).
# TODO: taken from the standard firmware; check Momentum (see TODO.md).
irProtocols = ("NEC", "NECext", "NEC42", "NEC42ext", "Samsung32", "RC6", "RC5", "RC5X",
               "SIRC", "SIRC15", "SIRC20", "Kaseikyo", "RCA", "Pioneer")

kindLength = 15        # Buddy keeps at most this many characters of the kind
protocolLength = 15    # IR protocol
textLength = 23        # Sub-GHz protocol, USB command

# Value names in the file, in Buddy's order.
buttonKeys = ("up", "down", "right", "left", "ok", "back")
buttonKeyLabels = {"up": "Up", "down": "Down", "right": "Right", "left": "Left", "ok": "OK",
                   "back": "Back", "any": "Any"}
pressNames = ("short", "long", "any")
sequenceSymbols = {"up": "^", "down": "v", "right": ">", "left": "<", "ok": "o", "back": "b"}
weekdays = ("mon", "tue", "wed", "thu", "fri", "sat", "sun")
weekdayLabels = ("Mon", "Tue", "Wed", "Thu", "Fri", "Sat", "Sun")
weekdayShort = ("Mo", "Tu", "We", "Th", "Fr", "Sa", "Su")
chargingEvents = ("connected", "disconnected", "full")
gpioPins = ("PA7", "PA6", "PA4", "PB3", "PB2", "PC3", "PC1", "PC0")
gpioEdges = ("rising", "falling", "change")
directions = ("below", "above")

# Value ranges (core/rule.h).
irRawMin = 6
irRawMaxCount = 1024
idleMaxMinutes = 1440
intervalMaxHours = 99
temperatureMin = -20
temperatureMax = 80
sequenceMin = 2
sequenceMax = 8
sequenceGapMin = 250
sequenceGapMax = 5000

statusEnabled = "enabled"
statusDisabled = "disabled"
statusError = "error"


## One rule file as Buddy sees it.
#  @param  fileName        file name in the rules folder, e.g. "gate.rule"
#  @param  name            display name (the file name if "Name" could not be read)
#  @param  enabled         whether the rule is active
#  @param  triggerKind     the trigger kind as written in the file ("" if not read)
#  @param  trigger         the trigger values (keys depend on the kind)
#  @param  actionName      name of the action the rule runs ("" if not read)
#  @param  limit           automatic runs until the rule disables itself (0 = none)
#  @param  left            runs left until the limit is reached
#  @param  error           Buddy's error text; "" if the rule is valid
#  @param  actionProblem   True if only the action is missing or faulty
#
@dataclass(frozen=True)
class Rule:
    fileName: str
    name: str
    enabled: bool = False
    triggerKind: str = ""
    trigger: dict = field(default_factory=dict)
    actionName: str = ""
    limit: int = 0
    left: int = 0
    error: str = ""
    actionProblem: bool = False

    ## Tells whether Buddy would load the rule without an error.
    #  @return bool   True if there is no error
    #
    @property
    def isValid(self):
        return not self.error

    ## Returns the rule as plain data (e.g. for JSON).
    #  @return dict   fileName, name, status, enabled, trigger (kind), triggerText,
    #                 action, limit, left, error and actionProblem
    #
    def toDict(self):
        return {"fileName": self.fileName, "name": self.name, "status": getStatus(self),
                "enabled": self.enabled, "trigger": self.triggerKind,
                "triggerText": describeTrigger(self), "action": self.actionName,
                "limit": self.limit, "left": self.left, "error": self.error,
                "actionProblem": self.actionProblem}


## Reads and checks a rule file like Buddy: header, name, enabled, limit,
#  trigger with its values (in the order Buddy reads them) and action.
#  The first problem found ends the check, as in Buddy. Unlike Buddy, the
#  action name is also read after a faulty trigger, so that lists can show it.
#  @param  text       the file content; None = the file cannot be read
#  @param  fileName   the file name in the rules folder
#  @return Rule       the rule; its error is "" if Buddy would accept it
#
def parseRule(text, fileName):
    rule = Rule(fileName, fileName[:nameLength])
    if text is None or len(fileName) > maxFileNameLength:
        return replace(rule, error="Cannot open")
    reader = FlipperReader(text)
    if reader.readHeader() != (ruleFileType, ruleFileVersion):
        return replace(rule, error="Bad header")
    reader.rewind()
    name = reader.readString("Name")
    if name is None:
        return replace(rule, error="Name missing")
    reader.rewind()
    enabled = reader.readBool("Enabled")
    rule = replace(rule, name=name[:nameLength], enabled=enabled is not False)
    reader.rewind()
    times = reader.readUint32("Times")
    limit = min(times[0], limitMax) if times else 0
    left = limit
    reader.rewind()
    leftValue = reader.readUint32("Left") if limit else None
    if leftValue and leftValue[0] > 0:
        left = min(leftValue[0], limit)
    rule = replace(rule, limit=limit, left=left)
    reader.rewind()
    action = reader.readString("Action")
    rule = replace(rule, actionName=(action or "")[:nameLength])
    reader.rewind()
    kind = reader.readString("Trigger")
    if kind is None:
        return replace(rule, error="Trigger missing")
    kind = kind[:kindLength]
    if kind not in triggerLabels:
        return replace(rule, error=cutError(f"Bad trigger {kind}"))
    values = readTriggerValues(reader, kind)
    if values is None:
        return replace(rule, error=cutError(f"Bad {kind} trigger"))
    if values.pop("once", False) and rule.limit == 0:
        rule = replace(rule, limit=1, left=1)
    rule = replace(rule, triggerKind=kind, trigger=values)
    if action is None:
        return replace(rule, error="Action missing", actionProblem=True)
    return rule


## Marks a valid rule whose action does not exist ("No action <name>").
#  @param  rule          the rule
#  @param  actionNames   names of the actions in the set
#  @return Rule          the same rule if it is invalid already or its action
#                        exists, otherwise a copy with the error
#
def checkAction(rule, actionNames):
    if not rule.isValid or rule.actionName in actionNames:
        return rule
    return replace(rule, error=cutError(f"No action {rule.actionName}"), actionProblem=True)


## Returns the status of a rule for lists.
#  @param  rule   the rule
#  @return str    statusError, statusEnabled or statusDisabled
#
def getStatus(rule):
    if not rule.isValid:
        return statusError
    return statusEnabled if rule.enabled else statusDisabled


## Describes the trigger in a short text, e.g. "TIME 07:30" or
#  "Calendar 12:00 Mon-Fri".
#  @param  rule   the rule
#  @return str    the description; "" if the trigger could not be read
#
def describeTrigger(rule):
    if rule.triggerKind not in triggerLabels:
        return ""
    details = describeTriggerValues(rule.triggerKind, rule.trigger)
    label = triggerLabels[rule.triggerKind]
    return f"{label} {details}" if details else label


## Returns the text for the trigger column: the error of a rule whose trigger
#  (or anything before the action) is faulty, otherwise the trigger description.
#  @param  rule   the rule
#  @return str    the text for the trigger column
#
def getTriggerText(rule):
    if rule.error and not rule.actionProblem:
        return rule.error
    return describeTrigger(rule)


## Returns the text for the action column: the error if the action is the
#  problem, otherwise the action name.
#  @param  rule   the rule
#  @return str    the text for the action column
#
def getActionText(rule):
    return rule.error if rule.actionProblem else rule.actionName


## Returns the limit as "left/limit", e.g. "1/3".
#  @param  rule   the rule
#  @return str    the limit text; "" without a limit
#
def formatLimit(rule):
    return f"{rule.left}/{rule.limit}" if rule.limit else ""


## Cuts an error text to the length Buddy keeps.
#  @param  text   the error text
#  @return str    at most errorLength characters of it
#
def cutError(text):
    return text[:errorLength]


## Reads numbers separated by colons at the start of a text, like sscanf
#  ("%u:%u" or "%u:%u:%u") does in Buddy.
#  @param  text    the text, e.g. "07:30"
#  @param  count   how many numbers are needed
#  @return list    the numbers (int); None if there are fewer
#
def scanNumbers(text, count):
    pattern = r"\s*\+?(\d+)" + r":\s*\+?(\d+)" * (count - 1)
    match = re.match(pattern, text or "")
    return [int(group) for group in match.groups()] if match else None


## Reads an optional boolean that must follow directly (like Buddy's
#  fileReadOptionalBool).
#  @param  reader    the FlipperReader, positioned behind the previous value
#  @param  key       the key, e.g. "Repeat"
#  @param  default   the value if the key does not follow
#  @return bool      the value; None if the key follows with a wrong value
#
def readOptionalBool(reader, key, default):
    if not reader.nextKeyIs(key):
        return default
    return reader.readBool(key)


## Reads the weekdays of a calendar trigger: "all" or a list like "mon,tue,fri".
#  @param  text   the value from the file
#  @return list   the weekday names in week order; None if a name is unknown, an
#                 entry is empty or no day is given
#
def readCalendarDays(text):
    if text == "all":
        return list(weekdays)
    names = text.split(",") if text else []
    if text.endswith(","):
        names.pop()  # Buddy skips one comma at the end
    if not names or any(name not in weekdays for name in names):
        return None
    return [day for day in weekdays if day in names]


## Reads the date of a calendar trigger: "DD.MM", "*" for any day or month.
#  @param  text    the value from the file, e.g. "24.12" or "*.*"
#  @return tuple   (day, month) with 0 for any; None if the date is invalid
#
def readCalendarDate(text):
    if "." not in text:
        return None
    dayText, monthText = text.split(".", 1)
    if dayText == "*":
        day = 0
    else:
        numbers = scanNumbers(dayText, 1)
        if not numbers or not 1 <= numbers[0] <= 31:
            return None
        day = numbers[0]
    if monthText == "*":
        return day, 0
    numbers = scanNumbers(monthText, 1)
    if not numbers or not 1 <= numbers[0] <= 12:
        return None
    return day, numbers[0]


## Reads the keys of a sequence trigger, e.g. "up,up,down,ok:long".
#  @param  text   the value from the file
#  @return list   (key, isLong) pairs; None for an unknown key, a short OK or
#                 Back, or fewer than sequenceMin or more than sequenceMax keys
#
def readSequenceKeys(text):
    keys = []
    tokens = text.split(",") if text else []
    if len(tokens) > 1 and tokens[-1] == "":
        tokens.pop()  # Buddy skips one comma at the end
    for token in tokens:
        if not token or len(token) >= 16 or len(keys) >= sequenceMax:
            return None
        name, colon, press = token.partition(":")
        if colon and press != "long":
            return None
        isLong = bool(colon)
        if name not in buttonKeys or (not isLong and name in ("ok", "back")):
            return None
        keys.append((name, isLong))
    return keys if len(keys) >= sequenceMin else None


## Reads the values of a trigger in the order Buddy reads them.
#  @param  reader   the FlipperReader, positioned behind "Trigger:"
#  @param  kind     the trigger kind (a key of triggerLabels)
#  @return dict     the values; key "once" = True for the former "Repeat: false"
#                   of a time trigger; None if a value is missing or invalid
#
def readTriggerValues(reader, kind):
    if kind in ("manual", "startup", "shutdown"):
        return {}
    if kind == "ir":
        protocol = reader.readString("Protocol")
        if protocol is None or protocol[:protocolLength] not in irProtocols:
            return None
        address = reader.readHex("Address", 4)
        command = reader.readHex("Command", 4) if address else None
        if command is None:
            return None
        return {"protocol": protocol[:protocolLength],
                "address": int.from_bytes(bytes(address), "little"),
                "command": int.from_bytes(bytes(command), "little")}
    if kind == "subghz":
        frequency = reader.readUint32("Frequency")
        protocol = reader.readString("Protocol") if frequency else None
        key = reader.readHex("Key", 8) if protocol is not None else None
        if key is None:
            return None
        return {"frequency": frequency[0], "protocol": protocol[:textLength],
                "key": int.from_bytes(bytes(key), "big")}
    if kind == "gpio":
        pin = reader.readString("Pin")
        edge = reader.readString("Event") if pin in gpioPins else None
        return {"pin": pin, "edge": edge} if edge in gpioEdges else None
    if kind in ("battery", "temperature"):
        if kind == "battery":
            number = reader.readUint32("Level")
            level = number[0] if number and number[0] <= 100 else None
        else:
            level = reader.readInt32("Level")
            if level is not None and not temperatureMin <= level <= temperatureMax:
                level = None
        direction = reader.readString("Direction") if level is not None else None
        return {"level": level, "direction": direction} if direction in directions else None
    if kind == "usb":
        command = reader.readString("Command")
        return None if command is None else {"command": command[:textLength]}
    if kind in ("time", "calendar"):
        numbers = scanNumbers(reader.readString("Time"), 2)
        if not numbers or numbers[0] >= 24 or numbers[1] >= 60:
            return None
        values = {"hour": numbers[0], "minute": numbers[1]}
        if kind == "time":
            repeat = readOptionalBool(reader, "Repeat", True)
            return None if repeat is None else dict(values, once=not repeat)
        daysText = reader.readString("Days")
        days = readCalendarDays(daysText) if daysText is not None else None
        dateText = reader.readString("Date") if days else None
        date = readCalendarDate(dateText) if dateText is not None else None
        if date is None:
            return None
        return dict(values, days=days, day=date[0], month=date[1])
    if kind == "countdown":
        numbers = scanNumbers(reader.readString("Duration"), 2)
        if not numbers or numbers[0] >= 100 or numbers[1] >= 60:
            return None
        repeat = readOptionalBool(reader, "Repeat", False)
        if repeat is None:
            return None
        return {"hours": numbers[0], "minutes": numbers[1], "repeat": repeat}
    if kind == "interval":
        numbers = scanNumbers(reader.readString("Every"), 3)
        if (not numbers or numbers[0] > intervalMaxHours or numbers[1] >= 60
                or numbers[2] >= 60 or sum(numbers) == 0):
            return None
        return {"hours": numbers[0], "minutes": numbers[1], "seconds": numbers[2]}
    if kind == "irraw":
        count = reader.readUint32("Count")
        if not count or not irRawMin <= count[0] <= 0xFFFF:
            return None
        timingCount = reader.getValueCount("Timings")
        if timingCount is None or not irRawMin <= timingCount <= irRawMaxCount:
            return None
        timings = reader.readUint32("Timings", timingCount)
        return None if timings is None else {"count": count[0], "timings": timings}
    if kind == "sequence":
        keysText = reader.readString("Keys")
        keys = readSequenceKeys(keysText) if keysText is not None else None
        gap = reader.readUint32("Gap") if keys else None
        if not gap or not sequenceGapMin <= gap[0] <= sequenceGapMax:
            return None
        return {"keys": keys, "gap": gap[0]}
    if kind == "charging":
        event = reader.readString("Event")
        return {"event": event} if event in chargingEvents else None
    if kind == "button":
        key = reader.readString("Key")
        if key not in buttonKeyLabels:
            return None
        press = "long"
        if reader.nextKeyIs("Press"):
            press = reader.readString("Press")
            if press not in pressNames:
                return None
        return {"key": key, "press": press}
    if kind == "idle":
        minutes = reader.readUint32("Minutes")
        if not minutes or not 1 <= minutes[0] <= idleMaxMinutes:
            return None
        return {"minutes": minutes[0]}
    return None


## Writes the weekdays of a calendar trigger like Buddy: "Every day", "Mon-Fri",
#  "Sat-Sun", a single day ("Mon") or the abbreviations ("MoWeFr").
#  @param  days   the weekday names
#  @return str    the label
#
def describeDays(days):
    if list(days) == list(weekdays):
        return "Every day"
    if list(days) == list(weekdays[:5]):
        return "Mon-Fri"
    if list(days) == list(weekdays[5:]):
        return "Sat-Sun"
    indexes = [weekdays.index(day) for day in days]
    if len(indexes) == 1:
        return weekdayLabels[indexes[0]]
    return "".join(weekdayShort[index] for index in indexes) or "-"


## Describes the values of a trigger, e.g. "07:30" for a time trigger.
#  @param  kind     the trigger kind
#  @param  values   the values from readTriggerValues
#  @return str      the description without the kind label; "" if there are none
#
def describeTriggerValues(kind, values):
    if kind == "ir":
        return f"{values['protocol']} A:{values['address']:X} C:{values['command']:X}"
    if kind == "irraw":
        return f"{values['count']} timings"
    if kind == "subghz":
        return (f"{values['frequency'] / 1e6:.2f} MHz {values['protocol']} "
                f"{values['key']:X}")
    if kind == "gpio":
        return f"{values['pin']} {values['edge']}"
    if kind == "battery":
        return f"{values['direction']} {values['level']} %"
    if kind == "temperature":
        return f"{values['direction']} {values['level']} °C"
    if kind == "usb":
        return values["command"]
    if kind == "time":
        return f"{values['hour']:02}:{values['minute']:02}"
    if kind == "calendar":
        text = f"{values['hour']:02}:{values['minute']:02} {describeDays(values['days'])}"
        if values["day"] or values["month"]:
            text += f" {values['day'] or '*'}.{values['month'] or '*'}"
        return text
    if kind == "countdown":
        text = f"{values['hours']:02}:{values['minutes']:02}"
        return text + " repeat" if values["repeat"] else text
    if kind == "interval":
        return f"{values['hours']:02}:{values['minutes']:02}:{values['seconds']:02}"
    if kind == "idle":
        return f"{values['minutes']} min"
    if kind == "button":
        return f"{buttonKeyLabels[values['key']]} {values['press']}"
    if kind == "sequence":
        keys = "".join(sequenceSymbols[key] + ("*" if isLong else "")
                       for key, isLong in values["keys"])
        return f"{keys} {values['gap'] / 1000:g} s"
    if kind == "charging":
        return values["event"]
    return ""
