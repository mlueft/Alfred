## Tests for alfred.view.gui.confirmButton, derived from its interface promises.
#

import pytest

pytest.importorskip("blenderui")

from alfred.view.gui.confirmButton import ConfirmButton, confirmTimeoutMs  # noqa: E402


## Records the functions given to a schedule function, without running them.
#  The test runs a recorded function itself to simulate the end of a timeout.
#
class FakeScheduler:

    ## Starts with no recorded timers.
    #  @return nothing
    #
    def __init__(self):
        self.timers = []

    ## Records a timer.
    #  @param  ms   delay in milliseconds
    #  @param  fn   function to run later
    #  @return nothing
    #
    def __call__(self, ms, fn):
        self.timers.append((ms, fn))


## Builds a ConfirmButton with recording callbacks.
#  @param  question   what getQuestion returns
#  @param  schedule   the schedule function, or None
#  @return tuple      (ConfirmButton, list of confirm calls)
#
def makeButton(question="Sure?", schedule=None):
    confirmed = []
    button = ConfirmButton("X", lambda: question, lambda: confirmed.append(1), schedule)
    return button, confirmed


## The timeout is three seconds.
#  @return nothing
#
def testTimeoutIsThreeSeconds():
    assert confirmTimeoutMs == 3000


## At the start, the button shows its icon without text and nothing is pending.
#  @return nothing
#
def testStartsWithoutQuestion():
    button, _ = makeButton()
    assert button.button.text == ""
    assert not button.isPending()


## The first click shows the question; the second runs onConfirm and resets.
#  @return nothing
#
def testTwoClicksConfirm():
    button, confirmed = makeButton()
    button.click()
    assert button.button.text == "Sure?"
    assert button.isPending()
    assert confirmed == []
    button.click()
    assert confirmed == [1]
    assert button.button.text == ""
    assert not button.isPending()


## A click on the BUI button works like click().
#  @return nothing
#
def testBuiButtonClick():
    button, confirmed = makeButton()
    button.button.click()
    button.button.click()
    assert confirmed == [1]


## Without a question (nothing to confirm), a click does nothing.
#  @return nothing
#
def testNoQuestionDoesNothing():
    button, confirmed = makeButton(question=None)
    button.click()
    button.click()
    assert confirmed == []
    assert not button.isPending()


## cancel removes the question; the next click asks again.
#  @return nothing
#
def testCancel():
    button, confirmed = makeButton()
    button.click()
    button.cancel()
    assert button.button.text == ""
    assert not button.isPending()
    button.click()
    assert confirmed == []
    assert button.isPending()


## The first click starts a timeout; when it ends, the question is cancelled.
#  @return nothing
#
def testTimeoutCancels():
    scheduler = FakeScheduler()
    button, confirmed = makeButton(schedule=scheduler)
    button.click()
    assert [ms for ms, _ in scheduler.timers] == [confirmTimeoutMs]
    scheduler.timers[0][1]()
    assert not button.isPending()
    assert button.button.text == ""
    assert confirmed == []


## An old timeout does not cancel a newer question.
#  @return nothing
#
def testOldTimeoutKeepsNewerQuestion():
    scheduler = FakeScheduler()
    button, _ = makeButton(schedule=scheduler)
    button.click()
    button.cancel()
    button.click()
    scheduler.timers[0][1]()
    assert button.isPending()
    scheduler.timers[1][1]()
    assert not button.isPending()


## expire with an unknown id changes nothing.
#  @return nothing
#
def testExpireUnknownId():
    button, _ = makeButton(schedule=FakeScheduler())
    button.click()
    button.expire(-1)
    assert button.isPending()


## The question is asked anew on every first click (it may change).
#  @return nothing
#
def testQuestionIsAskedEachTime():
    questions = iter(["One?", "Two?"])
    button = ConfirmButton("X", lambda: next(questions), lambda: None)
    button.click()
    assert button.button.text == "One?"
    button.cancel()
    button.click()
    assert button.button.text == "Two?"


## While the question is shown, the icon is hidden so the text gets the whole
#  width; afterwards (confirm, cancel or timeout) the icon is back.
#  @return nothing
#
def testIconHiddenDuringQuestion():
    calls = []
    button, _ = makeButton(schedule=lambda ms, fn: calls.append(fn))
    assert button.getIcon() == "X"
    for finish in (button.click, button.cancel, lambda: calls[-1]()):
        button.click()
        assert button.getIcon() is None
        assert button.button.text == "Sure?"
        finish()
        assert button.getIcon() == "X"
        assert button.button.text == ""
