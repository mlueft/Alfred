## Use cases for saved panel layouts (used by the GUI only).
#

import json

defaultLayoutName = "Default"


## Lists, describes and saves panel layouts; knows the naming rules.
#  "Default" is reserved for the starting layout of the GUI and is never stored.
#  @param  store     the LayoutStore that keeps the saved layouts
#
class LayoutController:

    ## Creates the controller for a layout store.
    #  @param  store     the LayoutStore that keeps the saved layouts
    #  @return nothing
    #
    def __init__(self, store):
        self.store = store

    ## Returns the names of all saved layouts in the order they were saved.
    #  @return list   the names (without "Default")
    #
    def getNames(self):
        return self.store.getNames()

    ## Returns the layout text of a saved layout.
    #  @param  name   name of the layout
    #  @return str    the layout text, or None if there is no layout with this name
    #
    def getLayout(self, name):
        return self.store.getLayout(name)

    ## Describes all saved layouts: name, number of areas and the editors they show.
    #  @return list   dicts with the keys name, areas and editors
    #
    def describeLayouts(self):
        descriptions = []
        for name in self.store.getNames():
            areas = json.loads(self.store.getLayout(name)).get("areas", [])
            descriptions.append({
                "name": name,
                "areas": len(areas),
                "editors": [area.get("editor", "") for area in areas],
            })
        return descriptions

    ## Returns the name a layout is saved under, following the naming rules.
    #  An empty name or the reserved name "Default" gives a new automatic name.
    #  @param  name   the name the user entered (may be None or empty)
    #  @return str    the name to use
    #
    def resolveSaveName(self, name):
        name = (name or "").strip()
        if not name or name == defaultLayoutName:
            name = self.store.getNextName()
        return name

    ## Tells whether a layout can be deleted: only saved layouts, never "Default".
    #  @param  name   the name the user entered (may be None; surrounding spaces are ignored)
    #  @return True   if deleteLayout would delete a layout with this name
    #
    def canDelete(self, name):
        name = (name or "").strip()
        return name != defaultLayoutName and self.store.getLayout(name) is not None

    ## Deletes a saved layout. "Default", empty names and unknown names delete nothing.
    #  @param  name   the name the user entered (may be None; surrounding spaces are ignored)
    #  @return True   if a layout was deleted, False otherwise
    #
    def deleteLayout(self, name):
        if not self.canDelete(name):
            return False
        return self.store.delete(name.strip())

    ## Saves a layout; an existing layout with the same name is overwritten.
    #  @param  name     the name the user entered (see resolveSaveName)
    #  @param  layout   layout text from BUI (Screen.layout)
    #  @return str      the name the layout was saved under
    #
    def saveLayout(self, name, layout):
        name = self.resolveSaveName(name)
        self.store.save(name, layout)
        return name
