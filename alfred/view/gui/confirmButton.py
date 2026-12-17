## A button that needs two clicks: the first shows a question, the second runs
#  the action. The question is cancelled by cancel() (e.g. Escape) or after a
#  timeout; then the button shows its icon again without text. While the
#  question is shown, the icon is hidden so the text gets the whole width.
#

from blenderui.components import Button

confirmTimeoutMs = 3000


## Button with a confirmation question.
#  @param  icon          Blender icon of the button
#  @param  getQuestion   function without parameters that returns the question for
#                        the first click, or None if there is nothing to confirm
#  @param  onConfirm     function without parameters that runs on the second click
#  @param  schedule      function(ms, fn) that runs fn once after ms milliseconds;
#                        None = no timeout
#
class ConfirmButton:

    ## Creates the BUI button.
    #  @param  icon          Blender icon of the button
    #  @param  getQuestion   function without parameters that returns the question for
    #                        the first click, or None if there is nothing to confirm
    #  @param  onConfirm     function without parameters that runs on the second click
    #  @param  schedule      function(ms, fn) that runs fn once after ms milliseconds;
    #                        None = no timeout
    #  @return nothing
    #
    def __init__(self, icon, getQuestion, onConfirm, schedule=None):
        self.getQuestion = getQuestion
        self.onConfirm = onConfirm
        self.schedule = schedule
        self.icon = icon
        self.currentIcon = icon
        self.pending = False
        self.requestId = 0
        self.button = Button("", self.click, icon=icon)

    ## Handles a click: asks on the first click, runs onConfirm on the second.
    #  @return nothing
    #
    def click(self):
        if self.pending:
            self.cancel()
            self.onConfirm()
            return
        question = self.getQuestion()
        if question is None:
            return
        self.pending = True
        self.requestId += 1
        self.button.text = question
        self.setIcon(None)
        if self.schedule is not None:
            requestId = self.requestId
            self.schedule(confirmTimeoutMs, lambda: self.expire(requestId))

    ## Tells whether the question is shown.
    #  @return True   if the next click runs onConfirm
    #
    def isPending(self):
        return self.pending

    ## Cancels the question; the button shows only its icon again.
    #  @return nothing
    #
    def cancel(self):
        self.pending = False
        self.requestId += 1  # a running timeout no longer applies
        self.button.text = ""
        self.setIcon(self.icon)

    ## Cancels the question when its timeout ends, but only if it is still the
    #  question with this id (a newer question keeps its own timeout).
    #  @param  requestId   id of the question the timer was started for
    #  @return nothing
    #
    def expire(self, requestId):
        if self.pending and requestId == self.requestId:
            self.cancel()

    ## Returns the icon the button shows now (BUI cannot read it back).
    #  @return str   the Blender icon; None while the question is shown
    #
    def getIcon(self):
        return self.currentIcon

    ## Shows an icon on the button or removes it.
    #  @param  icon   Blender icon; None = no icon
    #  @return nothing
    #
    def setIcon(self, icon):
        self.currentIcon = icon
        self.button.set("icon", icon or "")
