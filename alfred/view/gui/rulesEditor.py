## Rules editor: a table (BUI TreeView with columns) of the rules of the active
#  set. It only shows the rules; editing comes later.
#

import weakref

from blenderui.components import Column, Editor, Label, TreeItem, TreeView

from alfred.controller.ruleController import NoActiveSetError
from alfred.controller.setController import SetError
from alfred.model.buddyRule import (formatLimit, getActionText, getStatus, getTriggerText,
                                    maxRules, statusDisabled, statusEnabled, statusError)
from alfred.view.gui.setsEditor import addWeakListener

ruleColumns = ("Name", "Trigger", "Action", "Limit")
statusIcons = {statusEnabled: "CHECKBOX_HLT", statusDisabled: "CHECKBOX_DEHLT",
               statusError: "ERROR"}
noRulesHint = "This set has no rules yet."
noActiveSetHint = "Select a set in the Sets editor to see its rules."
tooManyHint = f"Buddy loads at most {maxRules} rules; the others are ignored."
tableRows = 3  # minimum height of the table in rows; it fills the rest


## Wraps a method so that the wrapper does not keep its object alive (BUI keeps
#  callbacks; a strong reference would keep a closed editor in memory).
#  @param  method     a bound method
#  @return function   function(*args) that calls the method if its object still
#                     exists
#
def makeWeakCallback(method):
    reference = weakref.WeakMethod(method)

    ## Calls the method with the arguments if its object still exists.
    #  @param  args   the arguments for the method
    #  @return nothing
    #
    def call(*args):
        target = reference()
        if target is not None:
            target(*args)

    return call


## Builds the header text of the editor, e.g. "8 rules, 1 error".
#  @param  ruleList   the RuleList; None = nothing to show
#  @return str        the text; "" without a rule list
#
def describeRuleList(ruleList):
    if ruleList is None:
        return ""
    count = len(ruleList.rules)
    text = f"{count} rule" + ("" if count == 1 else "s")
    errors = ruleList.countErrors()
    if errors:
        text += f", {errors} error" + ("" if errors == 1 else "s")
    return text


## The Rules editor of one area: a hint or the table of the rules.
#  It reads the rules again after every change of the sets.
#  @param  controller   the RuleController
#
class RulesEditor:

    ## Builds the table and shows the rules of the active set.
    #  @param  controller   the RuleController
    #  @return nothing
    #
    def __init__(self, controller):
        self.controller = controller
        self.rows = []
        self.headerLabel = Label("")
        self.hintLabel = Label("")
        self.table = TreeView([], rows=tableRows, fill=True,
                              on_rename=makeWeakCallback(self.undoRename))
        self.table.set("headers", list(ruleColumns))
        self.body = Column(self.hintLabel, self.table, padding=8)
        # The editor lives as long as its area shows the body. (A reference from
        # the TreeView would never be freed.)
        self.body.editor = self
        addWeakListener(controller, self.refresh)
        self.refresh()

    ## Returns the BUI editor for an area.
    #  @return Editor   the editor with the table
    #
    def createEditor(self):
        return Editor(self.body, header=[self.headerLabel])

    ## Reads the rules of the active set again and shows them; without a sets
    #  folder, an active set or rules, a hint is shown instead of the table.
    #  @return nothing
    #
    def refresh(self):
        try:
            ruleList = self.controller.listRules()
            hint = noRulesHint if not ruleList.rules else ""
        except NoActiveSetError:
            ruleList = None
            hint = noActiveSetHint
        except SetError as error:
            ruleList = None
            hint = str(error)
        if ruleList is not None and ruleList.isTooMany():
            hint = tooManyHint
        rules = ruleList.rules if ruleList is not None else ()
        self.rows = [(statusIcons[getStatus(rule)], rule.name, getTriggerText(rule),
                      getActionText(rule), formatLimit(rule)) for rule in rules]
        items = []
        for icon, name, *values in self.rows:
            item = TreeItem(name, icon=icon)
            item.set_values(values)
            items.append(item)
        self.table.roots = items
        self.table.visible = bool(self.rows)
        self.hintLabel.text = hint
        self.hintLabel.visible = bool(hint)
        self.headerLabel.text = describeRuleList(ruleList)

    ## Puts the names back after a rename in the table (double-click or F2):
    #  the editor only shows the rules.
    #  @param  item   the renamed TreeItem
    #  @param  name   the new name
    #  @return nothing
    #
    def undoRename(self, item, name):
        self.refresh()

    ## Returns the rows of the table (BUI cannot read them back).
    #  @return list   one tuple (icon, name, trigger, action, limit) per rule
    #
    def getRows(self):
        return list(self.rows)


## Creates the Rules editors for the areas and keeps track of them.
#  @param  controller   the RuleController
#
class RulesEditorFactory:

    ## Remembers the controller; no editor exists yet.
    #  @param  controller   the RuleController
    #  @return nothing
    #
    def __init__(self, controller):
        self.controller = controller
        self.editors = weakref.WeakSet()

    ## Creates the editor for one area (called by BUI's Screen).
    #  @param  area     the BUI area that will show the editor
    #  @return Editor   the Rules editor
    #
    def __call__(self, area):
        editor = RulesEditor(self.controller)
        self.editors.add(editor)
        return editor.createEditor()

    ## Returns the Rules editors that still exist.
    #  @return list   the RulesEditor objects
    #
    def getEditors(self):
        return list(self.editors)
