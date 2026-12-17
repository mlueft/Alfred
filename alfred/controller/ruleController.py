## Rules of a set for GUI and CLI: reads the rule files of a set and checks them
#  like Buddy (including whether their actions exist).
#

from dataclasses import dataclass
from pathlib import Path

from alfred.controller.setController import SetError
from alfred.model.buddyAction import actionFileExt, readActionName
from alfred.model.buddyRule import checkAction, maxRules, parseRule, ruleFileExt
from alfred.storage.setStore import actionsDirName, rulesDirName


## There is no active set (and no set was named).
#
class NoActiveSetError(SetError):
    pass


## Overview of the rules of a set.
#  @param  setName   the name of the set
#  @param  rules     the rules (Rule), sorted by file name as in Buddy
#
@dataclass(frozen=True)
class RuleList:
    setName: str
    rules: tuple = ()

    ## Counts the rules with an error.
    #  @return int   the number of faulty rules
    #
    def countErrors(self):
        return sum(1 for rule in self.rules if not rule.isValid)

    ## Tells whether the set has more rules than Buddy loads (maxRules).
    #  @return bool   True if Buddy would ignore some of the rules
    #
    def isTooMany(self):
        return len(self.rules) > maxRules

    ## Returns the overview as plain data (e.g. for JSON).
    #  @return dict   set, count, errors, tooMany and rules (each Rule.toDict())
    #
    def toDict(self):
        return {"set": self.setName, "count": len(self.rules), "errors": self.countErrors(),
                "tooMany": self.isTooMany(), "rules": [rule.toDict() for rule in self.rules]}


## Reads the rules of the sets managed by a SetController.
#  @param  setController   the SetController (sets folder and active set)
#
class RuleController:

    ## Remembers the SetController.
    #  @param  setController   the SetController (sets folder and active set)
    #  @return nothing
    #
    def __init__(self, setController):
        self.setController = setController

    ## Registers a function that is called after every change of the sets (e.g.
    #  another active set); the rules shown must then be read again.
    #  @param  listener   function without parameters
    #  @return nothing
    #
    def addListener(self, listener):
        self.setController.addListener(listener)

    ## Returns the set whose rules are shown: the given one or the active set.
    #  @param  setName   name of a set (any case); None = the active set
    #  @return str       the exact set name (raises SetError without a sets folder
    #                    or for an unknown set, NoActiveSetError without an
    #                    active set)
    #
    def resolveSet(self, setName=None):
        folder = self.setController.getSetsFolder()
        if not folder:
            raise SetError("No sets folder chosen.")
        if not Path(folder).is_dir():
            raise SetError(f"The sets folder was not found: {folder}")
        if setName is not None:
            return self.setController.resolveName(setName)
        active = self.setController.getActiveSet()
        if active is None:
            raise NoActiveSetError("No active set.")
        return active

    ## Reads and checks all rules of a set.
    #  @param  setName    name of a set (any case); None = the active set
    #  @return RuleList   the rules of the set (raises SetError like resolveSet)
    #
    def listRules(self, setName=None):
        name = self.resolveSet(setName)
        store = self.setController.getStore()
        actionNames = {readActionName(text, fileName)
                       for fileName, text in store.readFiles(name, actionsDirName, actionFileExt)}
        rules = (checkAction(parseRule(text, fileName), actionNames)
                 for fileName, text in store.readFiles(name, rulesDirName, ruleFileExt))
        return RuleList(name, tuple(rules))
