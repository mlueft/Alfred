## A configuration set for Buddy as seen from the sets folder.
#

from dataclasses import dataclass


## Overview of one set: its name, how many rules and actions it holds and
#  which parts of the Buddy folder structure are missing.
#  @param  name          name of the set (= name of its folder)
#  @param  ruleCount     number of .rule files in rules/
#  @param  actionCount   number of .action files in actions/
#  @param  missing       names of the missing parts ("rules", "actions",
#                        "settings.conf"), in this order; empty if complete
#
@dataclass(frozen=True)
class SetSummary:
    name: str
    ruleCount: int = 0
    actionCount: int = 0
    missing: tuple = ()

    ## Tells whether the set has all parts of the Buddy folder structure.
    #  @return True   if nothing is missing
    #
    @property
    def isComplete(self):
        return not self.missing

    ## Returns the summary as plain data (e.g. for JSON output).
    #  @return dict   keys name, rules, actions, complete, missing (list)
    #
    def toDict(self):
        return {
            "name": self.name,
            "rules": self.ruleCount,
            "actions": self.actionCount,
            "complete": self.isComplete,
            "missing": list(self.missing),
        }
