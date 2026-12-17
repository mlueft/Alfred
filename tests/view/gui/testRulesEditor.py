## Tests for alfred/view/gui/rulesEditor.py: the table of the rules of the
#  active set (headless).
#

import pytest

pytest.importorskip("blenderui")

from blenderui.components import App, TreeView  # noqa: E402

from alfred.controller.ruleController import RuleController, RuleList  # noqa: E402
from alfred.controller.setController import SetController  # noqa: E402
from alfred.model.buddyRule import Rule, maxRules  # noqa: E402
from alfred.storage.appConfig import AppConfig  # noqa: E402
from alfred.view.gui import workspace  # noqa: E402
from alfred.view.gui.mainWindow import createMainWindow  # noqa: E402
from alfred.view.gui.rulesEditor import (RulesEditor, RulesEditorFactory,  # noqa: E402
                                         describeRuleList, noActiveSetHint, noRulesHint,
                                         ruleColumns,
                                         statusIcons, tooManyHint)

windowSize = (1280, 800)


## A headless window with the default workspace whose Rules areas come from a
#  RulesEditorFactory.
#  @param  controller   the RuleController
#
class RulesWindow:

    ## Builds and renders the window once.
    #  @param  controller   the RuleController
    #  @return nothing
    #
    def __init__(self, controller):
        self.factory = RulesEditorFactory(controller)
        self.screen = workspace.createWorkspace(rulesFactory=self.factory)
        self.app = App("test", windowSize, self.screen, padding=0, spacing=0)
        self.render()

    ## Renders the window (BUI lays out and creates the editors).
    #  @param  height   window height in pixels
    #  @return nothing
    #
    def render(self, height=windowSize[1]):
        self.app.render_raster(windowSize[0], height, full=True)

    ## Returns the first Rules editor of the window.
    #  @return RulesEditor   the editor
    #
    def editor(self):
        return self.factory.getEditors()[0]


## A SetController for the test sets with "Test" active.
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


## A window whose Rules editor shows the test sets.
#  @param  setController   SetController with "Test" active
#  @return RulesWindow     the rendered window
#
@pytest.fixture
def window(setController):
    return RulesWindow(RuleController(setController))


## The default workspace gets a Rules editor from the factory.
#  @param  window   window for the test sets
#  @return nothing
#
def testWorkspaceUsesFactory(window):
    assert len(window.factory.getEditors()) == 1
    assert isinstance(window.editor().table, TreeView)


## The table shows one row per rule with icon, name, trigger, action and limit.
#  @param  window   window for the test sets
#  @return nothing
#
def testTableRows(window):
    rows = window.editor().getRows()
    assert len(rows) == 8
    byName = {row[1]: row for row in rows}
    assert byName["Christmas"] == (statusIcons["enabled"], "Christmas",
                                   "Calendar 18:00 Every day 24.12", "Buzz", "")
    assert byName["def2"] == (statusIcons["error"], "def2", "Manual", "No action Teleport", "")
    assert byName["IR RAW 01"][0] == statusIcons["disabled"]
    assert byName["Too warm"][4] == "1/3"
    assert len(window.editor().table.roots) == 8


## The rows keep Buddy's order (by file name).
#  @param  window   window for the test sets
#  @return nothing
#
def testRowOrder(window):
    names = [row[1] for row in window.editor().getRows()]
    assert names[0] == "Uses planned step"   # bad_action.rule
    assert names[-1] == "Once at 07:30"      # time_once.rule


## The table has the column headers Name, Trigger, Action and Limit.
#  @return nothing
#
def testColumns():
    assert ruleColumns == ("Name", "Trigger", "Action", "Limit")


## The header shows the number of rules and errors.
#  @param  window   window for the test sets
#  @return nothing
#
def testHeader(window):
    assert window.editor().headerLabel.text == "8 rules, 1 error"


## describeRuleList counts rules and errors in words.
#  @return nothing
#
def testDescribeRuleList():
    one = Rule("a.rule", "a", enabled=True, triggerKind="manual", actionName="x")
    broken = Rule("b.rule", "b", error="Bad header")
    assert describeRuleList(None) == ""
    assert describeRuleList(RuleList("A", ())) == "0 rules"
    assert describeRuleList(RuleList("A", (one,))) == "1 rule"
    assert describeRuleList(RuleList("A", (one, broken, broken))) == "3 rules, 2 errors"


## Another active set shows its rules at once.
#  @param  window          window for the test sets
#  @param  setController   the SetController
#  @return nothing
#
def testFollowsActiveSet(window, setController):
    setController.setActiveSet("Office")
    window.render()
    editor = window.editor()
    assert len(editor.getRows()) == 7
    assert editor.headerLabel.text == "7 rules"


## A set without rules shows a hint instead of the table.
#  @param  window          window for the test sets
#  @param  setController   the SetController
#  @return nothing
#
def testEmptySetShowsHint(window, setController):
    setController.setActiveSet("Empty")
    editor = window.editor()
    assert editor.getRows() == []
    assert not editor.table.visible
    assert editor.hintLabel.visible
    assert editor.hintLabel.text == noRulesHint


## Without an active set or without a sets folder, the hint explains why.
#  @param  window          window for the test sets
#  @param  setController   the SetController
#  @param  tmp_path        pytest's temporary folder
#  @param  makeTrash       factory for test trashes
#  @return nothing
#
def testNoActiveSetShowsHint(window, setController, tmp_path, makeTrash):
    setController.setActiveSet(None)
    editor = window.editor()
    assert not editor.table.visible
    assert editor.hintLabel.visible
    assert editor.hintLabel.text == noActiveSetHint
    assert "alfred" not in noActiveSetHint
    assert editor.headerLabel.text == ""
    empty = RulesWindow(RuleController(SetController(AppConfig(tmp_path / "x.conf"),
                                                     makeTrash()))).editor()
    assert not empty.table.visible and empty.hintLabel.text != ""


## With rules, the hint is hidden.
#  @param  window   window for the test sets
#  @return nothing
#
def testRulesHideHint(window):
    editor = window.editor()
    assert editor.table.visible
    assert not editor.hintLabel.visible


## More rules than Buddy loads show a warning above the table.
#  @param  window          window for the test sets
#  @param  setController   the SetController
#  @param  testSets        copy of the test sets
#  @return nothing
#
def testTooManyRules(window, setController, testSets):
    rules = testSets / "Empty" / "rules"
    for index in range(maxRules + 1):
        (rules / f"r{index:02}.rule").write_text(
            f"Filetype: Buddy Rule\nVersion: 1\nName: R{index}\nTrigger: manual\nAction: Buzz\n",
            encoding="utf-8")
    setController.setActiveSet("Empty")
    editor = window.editor()
    assert editor.hintLabel.visible
    assert editor.hintLabel.text == tooManyHint
    assert editor.table.visible


## The table takes the remaining height of the area and grows with the window.
#  @param  window   window for the test sets
#  @return nothing
#
def testTableFillsHeight(window):
    editor = window.editor()
    window.render()
    small = editor.table.h
    assert abs((editor.table.y + editor.table.h) - (editor.body.y + editor.body.h)) <= 16
    window.render(windowSize[1] + 300)
    assert editor.table.h >= small + 100


## Editors that are gone (area closed) are no longer listed or refreshed.
#  @param  setController   SetController with "Test" active
#  @return nothing
#
def testFactoryForgetsEditors(setController):
    factory = RulesEditorFactory(RuleController(setController))
    factory(None)
    import gc
    gc.collect()
    assert factory.getEditors() == []
    setController.setActiveSet("Office")  # must not fail with a dead editor


## The main window shows the Rules editor for its SetController.
#  @param  setController   SetController with "Test" active
#  @return nothing
#
def testMainWindowHasRulesEditor(setController):
    app = createMainWindow(setController=setController)
    app.render_raster(*windowSize, full=True)
    editors = app.rulesFactory.getEditors()
    assert len(editors) == 1
    assert len(editors[0].getRows()) == 8


## A RulesEditor can be built without a window and reads at once.
#  @param  setController   SetController with "Test" active
#  @return nothing
#
def testEditorWithoutWindow(setController):
    editor = RulesEditor(RuleController(setController))
    assert len(editor.getRows()) == 8


## Renaming in the table (double-click or F2) changes nothing: the editor only
#  shows the rules, so the name is put back.
#  @param  window   window for the test sets
#  @return nothing
#
def testRenameIsUndone(window):
    editor = window.editor()
    item = editor.table.roots[1]
    original = item.label
    assert editor.table.on_rename is not None
    editor.table.on_rename(item, "Changed")
    assert editor.table.roots[1].label == original
    assert editor.getRows()[1][1] == original
