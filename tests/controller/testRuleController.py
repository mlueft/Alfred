## Tests for alfred/controller/ruleController.py: the rules of a set for GUI and
#  CLI.
#

import shutil

import pytest

from alfred.controller.ruleController import NoActiveSetError, RuleController, RuleList
from alfred.controller.setController import SetController, SetError
from alfred.model.buddyRule import Rule, maxRules, parseRule, statusError
from alfred.storage.appConfig import AppConfig

testRuleFiles = ["bad_action.rule", "christmas.rule", "gate.rule", "ir_raw.rule",
                 "missing_action.rule", "shutdown.rule", "temperature.rule", "time_once.rule"]


## A SetController for the test sets with "Test" as the active set.
#  @param  tmp_path    pytest's temporary folder
#  @param  testSets    copy of the test sets
#  @param  makeTrash   factory for test trashes
#  @return SetController   the controller
#
@pytest.fixture
def setController(tmp_path, testSets, makeTrash):
    config = AppConfig(tmp_path / "alfred.conf")
    config.setSetsFolder(testSets)
    controller = SetController(config, makeTrash())
    controller.setActiveSet("Test")
    return controller


## A RuleController for the test sets.
#  @param  setController   the SetController with "Test" active
#  @return RuleController  the controller
#
@pytest.fixture
def controller(setController):
    return RuleController(setController)


## listRules reads all rules of the active set, sorted by file name.
#  @param  controller   RuleController for the test sets
#  @return nothing
#
def testListRulesOfActiveSet(controller):
    ruleList = controller.listRules()
    assert ruleList.setName == "Test"
    assert [rule.fileName for rule in ruleList.rules] == testRuleFiles


## The rules are checked like Buddy, including missing actions.
#  @param  controller   RuleController for the test sets
#  @return nothing
#
def testListRulesChecksRules(controller):
    rules = {rule.fileName: rule for rule in controller.listRules().rules}
    assert rules["missing_action.rule"].error == "No action Teleport"
    assert rules["christmas.rule"].isValid
    assert rules["time_once.rule"].isValid  # action "Toggle gate rule" exists
    assert rules["ir_raw.rule"].enabled is False
    assert (rules["temperature.rule"].limit, rules["temperature.rule"].left) == (3, 1)
    assert controller.listRules().countErrors() == 1


## A set can be given by name in any case.
#  @param  controller   RuleController for the test sets
#  @return nothing
#
def testListRulesOfNamedSet(controller):
    ruleList = controller.listRules("office")
    assert ruleList.setName == "Office"
    assert len(ruleList.rules) == 7
    assert ruleList.countErrors() == 0


## A set without rules gives an empty list; a set without a rules folder too.
#  @param  controller   RuleController for the test sets
#  @param  testSets     copy of the test sets
#  @return nothing
#
def testListRulesEmpty(controller, testSets):
    assert controller.listRules("Empty").rules == ()
    shutil.rmtree(testSets / "Empty" / "rules")
    assert controller.listRules("Empty").rules == ()


## An action file with a broken header is named by its file name, as in Buddy:
#  a rule using its "Name" then has no action.
#  @param  controller   RuleController for the test sets
#  @param  testSets     copy of the test sets
#  @return nothing
#
def testActionWithBadHeader(controller, testSets):
    buzz = testSets / "Test" / "actions" / "buzz.action"
    buzz.write_text(buzz.read_text(encoding="utf-8").replace("Version: 1", "Version: 9"),
                    encoding="utf-8")
    rules = {rule.fileName: rule for rule in controller.listRules().rules}
    assert rules["christmas.rule"].error == "No action Buzz"


## resolveSet without a name returns the active set.
#  @param  controller   RuleController for the test sets
#  @return nothing
#
def testResolveSet(controller):
    assert controller.resolveSet() == "Test"
    assert controller.resolveSet("OFFICE") == "Office"


## Without a sets folder, without an active set or for an unknown set,
#  resolveSet and listRules raise SetError.
#  @param  setController   SetController with "Test" active
#  @param  tmp_path        pytest's temporary folder
#  @param  makeTrash       factory for test trashes
#  @return nothing
#
def testResolveSetErrors(setController, tmp_path, makeTrash):
    controller = RuleController(setController)
    with pytest.raises(SetError):
        controller.listRules("Nope")
    setController.setActiveSet(None)
    with pytest.raises(NoActiveSetError):
        controller.resolveSet()
    assert issubclass(NoActiveSetError, SetError)
    with pytest.raises(SetError):
        controller.listRules()
    empty = RuleController(SetController(AppConfig(tmp_path / "other.conf"), makeTrash()))
    with pytest.raises(SetError):
        empty.listRules()


## A removed sets folder raises SetError that names the folder.
#  @param  controller   RuleController for the test sets
#  @param  testSets     copy of the test sets
#  @return nothing
#
def testRemovedFolder(controller, testSets):
    shutil.rmtree(testSets)
    with pytest.raises(SetError, match="not found"):
        controller.listRules()


## Listeners are called after changes of the sets (e.g. another active set).
#  @param  controller      RuleController for the test sets
#  @param  setController   the SetController
#  @return nothing
#
def testAddListener(controller, setController):
    calls = []
    controller.addListener(lambda: calls.append(1))
    setController.setActiveSet("Office")
    assert calls == [1]


## isTooMany is True only with more than maxRules rules.
#  @return nothing
#
def testIsTooMany():
    rules = tuple(Rule(f"r{index}.rule", "r") for index in range(maxRules))
    assert not RuleList("A", rules).isTooMany()
    assert RuleList("A", rules + (Rule("x.rule", "x"),)).isTooMany()


## toDict returns plain data with counts and the rules.
#  @return nothing
#
def testRuleListToDict():
    broken = parseRule(None, "b.rule")
    ruleList = RuleList("A", (broken,))
    assert ruleList.toDict() == {"set": "A", "count": 1, "errors": 1, "tooMany": False,
                                 "rules": [broken.toDict()]}
    assert broken.toDict()["status"] == statusError
