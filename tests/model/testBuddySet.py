## Tests for alfred.model.buddySet, derived from its interface promises.
#

from alfred.model.buddySet import SetSummary


## A summary without missing parts is complete.
#  @return nothing
#
def testCompleteWithoutMissingParts():
    assert SetSummary("Office", 7, 5).isComplete


## A summary with a missing part is not complete.
#  @return nothing
#
def testIncompleteWithMissingParts():
    assert not SetSummary("Broken", 0, 0, ("rules",)).isComplete


## toDict returns plain data for JSON.
#  @return nothing
#
def testToDict():
    summary = SetSummary("Broken", 2, 0, ("actions", "settings.conf"))
    assert summary.toDict() == {
        "name": "Broken",
        "rules": 2,
        "actions": 0,
        "complete": False,
        "missing": ["actions", "settings.conf"],
    }
