## Tests for alfred.controller.layoutController, derived from its interface promises.
#

import json

import pytest

from alfred.controller.layoutController import LayoutController, defaultLayoutName
from alfred.storage.layoutStore import LayoutStore


## Builds a layout text as BUI produces it, with the given editors as areas.
#  @param  editors   editor names, one area each
#  @return str       the layout text (JSON)
#
def makeLayout(*editors):
    return json.dumps({"bui_screen": 1, "areas": [{"editor": e} for e in editors]})


## Creates a controller with an empty store in a temporary folder.
#  @param  tmp_path           pytest's temporary folder for the current test
#  @return LayoutController   the controller
#
@pytest.fixture
def controller(tmp_path):
    return LayoutController(LayoutStore(tmp_path / "layouts.json"))


## The reserved name of the starting layout is "Default".
#  @return nothing
#
def testDefaultLayoutNameIsDefault():
    assert defaultLayoutName == "Default"


## getNames is empty for an empty store and never contains "Default".
#  @param  controller   controller with an empty store
#  @return nothing
#
def testGetNamesOfEmptyStoreIsEmpty(controller):
    assert controller.getNames() == []


## getNames lists saved layouts in save order.
#  @param  controller   controller with an empty store
#  @return nothing
#
def testGetNamesInSaveOrder(controller):
    controller.saveLayout("B", makeLayout("Rules"))
    controller.saveLayout("A", makeLayout("Rules"))
    assert controller.getNames() == ["B", "A"]


## getLayout returns the saved text, and None for unknown names.
#  @param  controller   controller with an empty store
#  @return nothing
#
def testGetLayout(controller):
    layout = makeLayout("Sets", "Rules")
    controller.saveLayout("Mine", layout)
    assert controller.getLayout("Mine") == layout
    assert controller.getLayout("Other") is None
    assert controller.getLayout(defaultLayoutName) is None


## describeLayouts is empty for an empty store.
#  @param  controller   controller with an empty store
#  @return nothing
#
def testDescribeLayoutsOfEmptyStore(controller):
    assert controller.describeLayouts() == []


## describeLayouts gives name, number of areas and the editors of each layout, in save order.
#  @param  controller   controller with an empty store
#  @return nothing
#
def testDescribeLayouts(controller):
    controller.saveLayout("Two", makeLayout("Rules", "Rules"))
    controller.saveLayout("One", makeLayout("Info"))
    assert controller.describeLayouts() == [
        {"name": "Two", "areas": 2, "editors": ["Rules", "Rules"]},
        {"name": "One", "areas": 1, "editors": ["Info"]},
    ]


## resolveSaveName keeps a normal name and removes surrounding spaces.
#  @param  controller   controller with an empty store
#  @param  entered      the name the user entered
#  @param  expected     the name that must be used
#  @return nothing
#
@pytest.mark.parametrize("entered, expected", [
    ("Work", "Work"),
    ("  Work  ", "Work"),
    ("Two words", "Two words"),
    ("Übersicht", "Übersicht"),
])
def testResolveSaveNameKeepsNormalNames(controller, entered, expected):
    assert controller.resolveSaveName(entered) == expected


## resolveSaveName gives an automatic name for empty input and for the reserved name.
#  @param  controller   controller with an empty store
#  @param  entered      the name the user entered
#  @return nothing
#
@pytest.mark.parametrize("entered", [None, "", "   ", "Default", "  Default  "])
def testResolveSaveNameGivesAutomaticName(controller, entered):
    assert controller.resolveSaveName(entered) == "Layout 1"


## resolveSaveName keeps the name of an existing layout (that layout is then overwritten).
#  @param  controller   controller with an empty store
#  @return nothing
#
def testResolveSaveNameKeepsExistingName(controller):
    controller.saveLayout("Work", makeLayout("Rules"))
    assert controller.resolveSaveName("Work") == "Work"


## saveLayout returns the name it saved under, following the naming rules.
#  @param  controller   controller with an empty store
#  @return nothing
#
def testSaveLayoutReturnsUsedName(controller):
    assert controller.saveLayout(" Work ", makeLayout("Rules")) == "Work"
    assert controller.saveLayout("", makeLayout("Rules")) == "Layout 1"
    assert controller.saveLayout("Default", makeLayout("Rules")) == "Layout 2"
    assert controller.getNames() == ["Work", "Layout 1", "Layout 2"]


## saveLayout never stores a layout under the reserved name "Default".
#  @param  controller   controller with an empty store
#  @return nothing
#
def testSaveLayoutNeverStoresDefault(controller):
    controller.saveLayout("Default", makeLayout("Rules"))
    assert defaultLayoutName not in controller.getNames()


## saveLayout overwrites a layout with the same name instead of adding a second one.
#  @param  controller   controller with an empty store
#  @return nothing
#
def testSaveLayoutOverwritesSameName(controller):
    controller.saveLayout("Work", makeLayout("Rules"))
    controller.saveLayout("Work", makeLayout("Sets", "Info"))
    assert controller.getNames() == ["Work"]
    assert controller.describeLayouts()[0]["editors"] == ["Sets", "Info"]


## canDelete is True for saved layouts, also with surrounding spaces.
#  @param  controller   controller with an empty store
#  @return nothing
#
def testCanDeleteSavedLayout(controller):
    controller.saveLayout("Work", makeLayout("Rules"))
    assert controller.canDelete("Work") is True
    assert controller.canDelete("  Work  ") is True


## canDelete is False for "Default", empty input and unknown names.
#  @param  controller   controller with an empty store
#  @param  entered      the name the user entered
#  @return nothing
#
@pytest.mark.parametrize("entered", [None, "", "   ", "Default", " Default ", "Unknown", "work"])
def testCanDeleteRefusesOtherNames(controller, entered):
    controller.saveLayout("Work", makeLayout("Rules"))
    assert controller.canDelete(entered) is False


## deleteLayout deletes a saved layout (surrounding spaces ignored) and returns True.
#  @param  controller   controller with an empty store
#  @return nothing
#
def testDeleteLayoutDeletesSavedLayout(controller):
    controller.saveLayout("Work", makeLayout("Rules"))
    controller.saveLayout("Home", makeLayout("Info"))
    assert controller.deleteLayout(" Work ") is True
    assert controller.getNames() == ["Home"]
    assert controller.getLayout("Work") is None
    assert controller.canDelete("Work") is False


## deleteLayout deletes nothing for "Default", empty input and unknown names.
#  @param  controller   controller with an empty store
#  @param  entered      the name the user entered
#  @return nothing
#
@pytest.mark.parametrize("entered", [None, "", "   ", "Default", "Unknown"])
def testDeleteLayoutRefusesOtherNames(controller, entered):
    controller.saveLayout("Work", makeLayout("Rules"))
    assert controller.deleteLayout(entered) is False
    assert controller.getNames() == ["Work"]


## A layout with the user-chosen name "Layout 1" can be deleted like any other.
#  @param  controller   controller with an empty store
#  @return nothing
#
def testDeleteLayoutWithAutomaticName(controller):
    controller.saveLayout("", makeLayout("Rules"))
    assert controller.deleteLayout("Layout 1") is True
    assert controller.getNames() == []
