## Tests for alfred/model/buddyRule.py: reading and checking rule files like
#  Buddy, and the short texts for lists.
#

import pytest

from alfred.model.buddyRule import (Rule, checkAction, describeTrigger, formatLimit,
                                    getActionText, getStatus, getTriggerText, maxRules,
                                    parseRule, statusDisabled, statusEnabled, statusError)

header = "Filetype: Buddy Rule\nVersion: 1\n"


## Builds the text of a rule file.
#  @param  trigger   the lines from "Trigger:" on (without the action)
#  @param  extra     lines after the action (e.g. "Times: 3")
#  @param  name      the value of "Name"
#  @param  action    the value of "Action"; None = no action line
#  @return str       the file content
#
def ruleText(trigger="Trigger: manual\n", extra="", name="Test", action="Buzz"):
    text = f"{header}Name: {name}\nEnabled: true\n#\n{trigger}#\n"
    if action is not None:
        text += f"Action: {action}\n"
    return text + extra


## Reads a rule from text with the file name "test.rule".
#  @param  text   the file content
#  @return Rule   the rule
#
def parse(text):
    return parseRule(text, "test.rule")


# ---------------------------------------------------------------- basics


## A simple valid rule: all fields are read.
#  @return nothing
#
def testValidRule():
    rule = parse(ruleText(name="Radio on", action="Radio on"))
    assert rule.isValid
    assert rule.error == ""
    assert rule.fileName == "test.rule"
    assert rule.name == "Radio on"
    assert rule.enabled is True
    assert rule.triggerKind == "manual"
    assert rule.actionName == "Radio on"
    assert rule.limit == 0 and rule.left == 0
    assert not rule.actionProblem


## Without "Enabled" a rule is enabled; "Enabled: false" disables it.
#  @return nothing
#
def testEnabledDefaultAndFalse():
    withoutLine = parse(ruleText().replace("Enabled: true\n", ""))
    assert withoutLine.enabled is True
    assert parse(ruleText().replace("Enabled: true", "Enabled: false")).enabled is False


## A file that cannot be read gives "Cannot open"; the name is the file name.
#  @return nothing
#
def testCannotOpen():
    rule = parseRule(None, "broken.rule")
    assert rule.error == "Cannot open"
    assert rule.name == "broken.rule"
    assert not rule.isValid


## A file name longer than Buddy can handle gives "Cannot open".
#  @return nothing
#
def testFileNameTooLong():
    longName = "a" * 43 + ".rule"
    assert parseRule(ruleText(), longName).error == "Cannot open"
    okName = "a" * 42 + ".rule"
    assert parseRule(ruleText(), okName).isValid


## A wrong file type, a wrong version or a missing header gives "Bad header".
#  @return nothing
#
@pytest.mark.parametrize("text", [
    ruleText().replace("Buddy Rule", "Buddy Action"),
    ruleText().replace("Version: 1", "Version: 2"),
    ruleText().replace(header, ""),
    "",
])
def testBadHeader(text):
    rule = parse(text)
    assert rule.error == "Bad header"
    assert rule.name == "test.rule"


## A rule without "Name" gives "Name missing"; the name is the file name.
#  @return nothing
#
def testNameMissing():
    rule = parse(ruleText().replace("Name: Test\n", ""))
    assert rule.error == "Name missing"
    assert rule.name == "test.rule"


## A name longer than 31 characters is cut off, without an error.
#  @return nothing
#
def testLongNameIsCut():
    rule = parse(ruleText(name="N" * 40))
    assert rule.isValid
    assert rule.name == "N" * 31


## A rule without "Trigger" gives "Trigger missing".
#  @return nothing
#
def testTriggerMissing():
    assert parse(ruleText(trigger="")).error == "Trigger missing"


## An unknown trigger kind gives "Bad trigger <kind>".
#  @return nothing
#
def testUnknownTrigger():
    rule = parse(ruleText(trigger="Trigger: laser\n"))
    assert rule.error == "Bad trigger laser"
    assert not rule.actionProblem


## Trigger kinds are case-sensitive, as in Buddy.
#  @return nothing
#
def testTriggerKindIsCaseSensitive():
    assert parse(ruleText(trigger="Trigger: Manual\n")).error == "Bad trigger Manual"


## Error texts are cut off at 31 characters, the kind at 15.
#  @return nothing
#
def testErrorIsCut():
    rule = parse(ruleText(trigger="Trigger: " + "x" * 40 + "\n"))
    assert rule.error == ("Bad trigger " + "x" * 15)[:31]
    assert len(rule.error) <= 31


## A rule without "Action" gives "Action missing" and marks the action as the
#  problem.
#  @return nothing
#
def testActionMissing():
    rule = parse(ruleText(action=None))
    assert rule.error == "Action missing"
    assert rule.actionProblem


## Unknown lines are skipped without an error.
#  @return nothing
#
def testUnknownLinesAreSkipped():
    rule = parse(ruleText(extra="Comment: written by hand\n"))
    assert rule.isValid


## The values of a trigger must follow "Trigger:": a value before it is not found.
#  @return nothing
#
def testTriggerValuesMustFollow():
    text = ruleText(trigger="Trigger: time\n").replace("Name: Test\n", "Name: Test\nTime: 07:30\n")
    assert parse(text).error == "Bad time trigger"


# ---------------------------------------------------------------- limit


## "Times" sets the limit; "Left" the runs left.
#  @return nothing
#
def testLimit():
    rule = parse(ruleText(extra="Times: 3\nLeft: 1\n"))
    assert (rule.limit, rule.left) == (3, 1)


## Without "Left" all runs are left; "Left: 0" counts as missing; "Left" is at
#  most the limit.
#  @return nothing
#
def testLimitLeftDefaults():
    assert parse(ruleText(extra="Times: 3\n")).left == 3
    assert parse(ruleText(extra="Times: 3\nLeft: 0\n")).left == 3
    assert parse(ruleText(extra="Times: 3\nLeft: 9\n")).left == 3


## "Left" without "Times" is ignored; "Times" is at most 1000.
#  @return nothing
#
def testLimitBounds():
    assert (parse(ruleText(extra="Left: 2\n")).limit, parse(ruleText(extra="Left: 2\n")).left) == (0, 0)
    assert parse(ruleText(extra="Times: 5000\n")).limit == 1000


## The former "Repeat: false" of a time trigger means the limit 1, unless
#  "Times" is given.
#  @return nothing
#
def testTimeRepeatFalseMeansOnce():
    once = parse(ruleText(trigger="Trigger: time\nTime: 07:30\nRepeat: false\n"))
    assert (once.limit, once.left) == (1, 1)
    withTimes = parse(ruleText(trigger="Trigger: time\nTime: 07:30\nRepeat: false\n",
                               extra="Times: 4\n"))
    assert withTimes.limit == 4


# ---------------------------------------------------------------- triggers

validTriggers = [
    ("Trigger: manual\n", "Manual"),
    ("Trigger: startup\n", "Startup"),
    ("Trigger: shutdown\n", "Shutdown"),
    ("Trigger: ir\nProtocol: NECext\nAddress: 00 EF 00 00\nCommand: 03 FC 00 00\n",
     "IR NECext A:EF00 C:FC03"),
    ("Trigger: irraw\nCount: 12\nTimings: 9000 4500 560 560 560 1690 560 560 560 1690 560 40000\n",
     "IR RAW 12 timings"),
    ("Trigger: subghz\nFrequency: 433920000\nProtocol: Princeton\nKey: 00 00 00 00 00 12 34 56\n",
     "RF 433.92 MHz Princeton 123456"),
    ("Trigger: gpio\nPin: PA7\nEvent: rising\n", "GPIO PA7 rising"),
    ("Trigger: battery\nLevel: 20\nDirection: below\n", "BAT below 20 %"),
    ("Trigger: usb\nCommand: lock\n", "USB lock"),
    ("Trigger: time\nTime: 7:5\n", "TIME 07:05"),
    ("Trigger: countdown\nDuration: 00:25\n", "Countdown 00:25"),
    ("Trigger: countdown\nDuration: 01:30\nRepeat: true\n", "Countdown 01:30 repeat"),
    ("Trigger: idle\nMinutes: 5\n", "Idle 5 min"),
    ("Trigger: button\nKey: up\nPress: short\n", "Key Up short"),
    ("Trigger: button\nKey: any\n", "Key Any long"),
    ("Trigger: calendar\nTime: 12:00\nDays: mon,tue,wed,thu,fri\nDate: *.*\n",
     "Calendar 12:00 Mon-Fri"),
    ("Trigger: calendar\nTime: 18:00\nDays: all\nDate: 24.12\n", "Calendar 18:00 Every day 24.12"),
    ("Trigger: calendar\nTime: 09:00\nDays: sat,sun\nDate: *.12\n", "Calendar 09:00 Sat-Sun *.12"),
    ("Trigger: calendar\nTime: 09:00\nDays: mon,wed,fri\nDate: *.*\n", "Calendar 09:00 MoWeFr"),
    ("Trigger: calendar\nTime: 09:00\nDays: tue\nDate: *.*\n", "Calendar 09:00 Tue"),
    ("Trigger: charging\nEvent: full\n", "Charging full"),
    ("Trigger: temperature\nLevel: -5\nDirection: above\n", "Temp above -5 °C"),
    ("Trigger: interval\nEvery: 01:00:00\n", "Interval 01:00:00"),
    ("Trigger: sequence\nKeys: up,up,down,down,ok:long\nGap: 1500\n", "Sequence ^^vvo* 1.5 s"),
    ("Trigger: sequence\nKeys: left,right,back:long\nGap: 250\n", "Sequence <>b* 0.25 s"),
    ("Trigger: sequence\nKeys: up,down,\nGap: 500\n", "Sequence ^v 0.5 s"),
    ("Trigger: calendar\nTime: 09:00\nDays: thu,\nDate: *.*\n", "Calendar 09:00 Thu"),
]


## Every trigger kind is read and described in a short text.
#  @param  trigger       the trigger lines
#  @param  description   the expected description
#  @return nothing
#
@pytest.mark.parametrize("trigger, description", validTriggers)
def testValidTriggers(trigger, description):
    rule = parse(ruleText(trigger=trigger))
    assert rule.error == ""
    assert describeTrigger(rule) == description


badTriggers = [
    "Trigger: ir\nProtocol: Unknown\nAddress: 00 00 00 00\nCommand: 00 00 00 00\n",
    "Trigger: ir\nProtocol: NEC\nAddress: 00 00\nCommand: 00 00 00 00\n",
    "Trigger: ir\nProtocol: NEC\nAddress: 00 00 00 00\n",
    "Trigger: irraw\nCount: 5\nTimings: 1 2 3 4 5 6\n",
    "Trigger: irraw\nCount: 12\nTimings: 1 2 3 4 5\n",
    "Trigger: irraw\nCount: 70000\nTimings: 1 2 3 4 5 6\n",
    "Trigger: subghz\nFrequency: 433920000\nProtocol: Princeton\nKey: 12 34\n",
    "Trigger: subghz\nProtocol: Princeton\nKey: 00 00 00 00 00 12 34 56\n",
    "Trigger: gpio\nPin: PA1\nEvent: rising\n",
    "Trigger: gpio\nPin: PA7\nEvent: up\n",
    "Trigger: battery\nLevel: 101\nDirection: below\n",
    "Trigger: battery\nLevel: 20\nDirection: down\n",
    "Trigger: usb\n",
    "Trigger: time\nTime: 24:00\n",
    "Trigger: time\nTime: 07:60\n",
    "Trigger: time\nTime: soon\n",
    "Trigger: time\nTime: 07:30\nRepeat: maybe\n",
    "Trigger: countdown\nDuration: 100:00\n",
    "Trigger: countdown\nDuration: 00:25\nRepeat: yes\n",
    "Trigger: idle\nMinutes: 0\n",
    "Trigger: idle\nMinutes: 1441\n",
    "Trigger: button\nKey: middle\n",
    "Trigger: button\nKey: up\nPress: double\n",
    "Trigger: calendar\nTime: 12:00\nDays: mon,xyz\nDate: *.*\n",
    "Trigger: calendar\nTime: 12:00\nDays: \nDate: *.*\n",
    "Trigger: calendar\nTime: 12:00\nDays: mon,,tue\nDate: *.*\n",
    "Trigger: calendar\nTime: 12:00\nDays: all\nDate: 32.12\n",
    "Trigger: calendar\nTime: 12:00\nDays: all\nDate: 24.13\n",
    "Trigger: calendar\nTime: 12:00\nDays: all\nDate: 2412\n",
    "Trigger: calendar\nTime: 12:00\nDays: all\n",
    "Trigger: charging\nEvent: empty\n",
    "Trigger: temperature\nLevel: -21\nDirection: above\n",
    "Trigger: temperature\nLevel: 81\nDirection: below\n",
    "Trigger: interval\nEvery: 00:00:00\n",
    "Trigger: interval\nEvery: 100:00:00\n",
    "Trigger: interval\nEvery: 00:05\n",
    "Trigger: sequence\nKeys: up\nGap: 1500\n",
    "Trigger: sequence\nKeys: up,ok\nGap: 1500\n",
    "Trigger: sequence\nKeys: up,back\nGap: 1500\n",
    "Trigger: sequence\nKeys: up,any\nGap: 1500\n",
    "Trigger: sequence\nKeys: up,down:short\nGap: 1500\n",
    "Trigger: sequence\nKeys: up,up,up,up,up,up,up,up,up\nGap: 1500\n",
    "Trigger: sequence\nKeys: up,down\nGap: 249\n",
    "Trigger: sequence\nKeys: up,down,,\nGap: 500\n",
    "Trigger: sequence\nKeys: ,up,down\nGap: 500\n",
    "Trigger: sequence\nKeys: up,down\nGap: 5001\n",
]


## Faulty trigger values give "Bad <kind> trigger".
#  @param  trigger   the trigger lines
#  @return nothing
#
@pytest.mark.parametrize("trigger", badTriggers)
def testBadTriggers(trigger):
    kind = trigger.split("\n")[0].split(": ")[1]
    rule = parse(ruleText(trigger=trigger))
    assert rule.error == f"Bad {kind} trigger"
    assert not rule.actionProblem


## Limits of the allowed values are accepted.
#  @param  trigger   the trigger lines
#  @return nothing
#
@pytest.mark.parametrize("trigger", [
    "Trigger: idle\nMinutes: 1440\n",
    "Trigger: battery\nLevel: 0\nDirection: above\n",
    "Trigger: temperature\nLevel: -20\nDirection: below\n",
    "Trigger: temperature\nLevel: 80\nDirection: above\n",
    "Trigger: interval\nEvery: 99:59:59\n",
    "Trigger: interval\nEvery: 00:00:01\n",
    "Trigger: countdown\nDuration: 99:59\n",
    "Trigger: sequence\nKeys: up,up,up,up,up,up,up,up\nGap: 5000\n",
    "Trigger: sequence\nKeys: ok:long,back:long\nGap: 250\n",
    "Trigger: calendar\nTime: 23:59\nDays: sun\nDate: 31.1\n",
    "Trigger: button\nKey: back\nPress: any\n",
])
def testTriggerLimitsAccepted(trigger):
    assert parse(ruleText(trigger=trigger)).isValid


# ---------------------------------------------------------------- actions


## checkAction marks a valid rule whose action does not exist.
#  @return nothing
#
def testCheckActionMissing():
    rule = checkAction(parse(ruleText(action="Teleport")), ["Buzz", "Demo"])
    assert rule.error == "No action Teleport"
    assert rule.actionProblem
    assert not rule.isValid


## Action names are compared exactly (case-sensitive), as in Buddy.
#  @return nothing
#
def testCheckActionIsCaseSensitive():
    assert checkAction(parse(ruleText(action="buzz")), ["Buzz"]).error == "No action buzz"


## A rule whose action exists stays unchanged; an invalid rule keeps its error.
#  @return nothing
#
def testCheckActionKeepsOthers():
    valid = parse(ruleText(action="Buzz"))
    assert checkAction(valid, ["Buzz"]) == valid
    broken = parse(ruleText(trigger="Trigger: laser\n", action="Teleport"))
    assert checkAction(broken, []) == broken


## The error with a long action name is cut off at 31 characters.
#  @return nothing
#
def testCheckActionErrorIsCut():
    rule = checkAction(parse(ruleText(action="A" * 31)), [])
    assert rule.error == ("No action " + "A" * 31)[:31]


# ---------------------------------------------------------------- texts


## getStatus tells enabled, disabled and faulty rules apart.
#  @return nothing
#
def testGetStatus():
    assert getStatus(parse(ruleText())) == statusEnabled
    assert getStatus(parse(ruleText().replace("true", "false"))) == statusDisabled
    assert getStatus(parse(ruleText(trigger=""))) == statusError


## A faulty rule shows its error in the trigger column, unless the action is the
#  problem: then it is shown in the action column.
#  @return nothing
#
def testColumnTexts():
    valid = parse(ruleText(trigger="Trigger: time\nTime: 07:30\n", action="Buzz"))
    assert (getTriggerText(valid), getActionText(valid)) == ("TIME 07:30", "Buzz")
    badTrigger = parse(ruleText(trigger="Trigger: time\nTime: 25:00\n", action="Buzz"))
    assert (getTriggerText(badTrigger), getActionText(badTrigger)) == ("Bad time trigger", "Buzz")
    noAction = checkAction(parse(ruleText(trigger="Trigger: time\nTime: 07:30\n",
                                          action="Teleport")), [])
    assert (getTriggerText(noAction), getActionText(noAction)) == ("TIME 07:30",
                                                                    "No action Teleport")
    missing = parse(ruleText(action=None))
    assert getActionText(missing) == "Action missing"
    assert getTriggerText(parseRule(None, "x.rule")) == "Cannot open"


## describeTrigger is empty if the trigger was not read.
#  @return nothing
#
def testDescribeTriggerUnread():
    assert describeTrigger(parse(ruleText(trigger=""))) == ""
    assert describeTrigger(Rule("x.rule", "x")) == ""


## formatLimit shows "left/limit", or nothing without a limit.
#  @return nothing
#
def testFormatLimit():
    assert formatLimit(parse(ruleText(extra="Times: 3\nLeft: 1\n"))) == "1/3"
    assert formatLimit(parse(ruleText())) == ""


## toDict returns plain data for JSON.
#  @return nothing
#
def testToDict():
    rule = parse(ruleText(trigger="Trigger: time\nTime: 07:30\n", extra="Times: 2\n"))
    assert rule.toDict() == {
        "fileName": "test.rule", "name": "Test", "status": statusEnabled, "enabled": True,
        "trigger": "time", "triggerText": "TIME 07:30", "action": "Buzz", "limit": 2,
        "left": 2, "error": "", "actionProblem": False,
    }
    noAction = checkAction(parse(ruleText(action="Teleport")), [])
    assert noAction.toDict()["actionProblem"] is True


## Buddy loads at most 32 rules.
#  @return nothing
#
def testMaxRules():
    assert maxRules == 32
