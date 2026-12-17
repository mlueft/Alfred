## Layout selection in the top bar: list of saved layouts, name field, plus and delete button.
#

from blenderui.components import Button, Dropdown, Row, TextField

from alfred.controller.layoutController import defaultLayoutName

layoutIcon = "WORKSPACE"
deleteIcon = "X"
confirmDeleteText = "Delete?"
deleteTimeoutMs = 3000
cancelKey = "escape"


## View for saving the current panel layout under a name and switching between layouts.
#  The entry "Default" always restores the starting layout of this window.
#  @param  screen       the BUI screen whose layout is saved and restored
#  @param  controller   the LayoutController that keeps the saved layouts
#  @param  schedule     function(ms, fn) that runs fn once after ms milliseconds;
#                       None = a pending delete never times out
#
class LayoutSelector:

    ## Creates the joined row: browse list, name field, plus button and delete button.
    #  @param  screen       the BUI screen whose layout is saved and restored
    #  @param  controller   the LayoutController that keeps the saved layouts
    #  @param  schedule     function(ms, fn) that runs fn once after ms milliseconds;
    #                       None = a pending delete never times out
    #  @return nothing
    #
    def __init__(self, screen, controller, schedule=None):
        self.screen = screen
        self.controller = controller
        self.schedule = schedule
        self.deleteRequestId = 0
        self.defaultLayout = screen.layout
        items = self.getItems()
        self.browse = Dropdown(items=items, value=defaultLayoutName,
                               icons=[layoutIcon] * len(items), icon_only=True,
                               on_change=self.restore, weight=0,
                               description="Restore a saved layout")
        self.nameField = TextField(value=defaultLayoutName, placeholder="Layout name",
                                   on_change=self.onNameEdited, weight=0,
                                   description="Name for the new layout")
        self.addButton = Button(icon="ADD", on_click=self.saveCurrent, weight=0,
                                description="Save the current layout under this name")
        self.deleteButton = Button(icon=deleteIcon, on_click=self.requestDelete, weight=0,
                                   description="Delete this layout (click twice)")
        self.deletePending = False
        self.row = Row(self.browse, self.nameField, self.addButton, self.deleteButton,
                       align=True, weight=0)
        self.updateDeleteButton()

    ## Returns the entries of the browse list: "Default" first, then the saved layouts.
    #  @return list   the names
    #
    def getItems(self):
        return [defaultLayoutName] + self.controller.getNames()

    ## Returns the components for the top bar, in display order.
    #  @return list   the BUI components
    #
    def getComponents(self):
        return [self.row]

    ## Restores the layout that was picked in the browse list and shows its name.
    #  @param  name      name of the picked layout
    #  @return nothing
    #
    def restore(self, name):
        if name == defaultLayoutName:
            layout = self.defaultLayout
        else:
            layout = self.controller.getLayout(name)
        if layout:
            self.screen.layout = layout
            self.nameField.set_value(name, notify=False)
        self.cancelDelete()
        self.updateDeleteButton()

    ## Reacts to an edited name field: cancels a pending delete and updates the button.
    #  @param  value     the new text of the name field
    #  @return nothing
    #
    def onNameEdited(self, value):
        self.cancelDelete()
        self.updateDeleteButton()

    ## Refreshes the browse list after a change and selects a layout in list and field.
    #  @param  name      the name to select
    #  @return nothing
    #
    def showSelected(self, name):
        items = self.getItems()
        self.browse.items = items
        self.browse.set("icons", [layoutIcon] * len(items))
        self.browse.set_value(name, notify=False)
        self.nameField.set_value(name, notify=False)
        self.updateDeleteButton()

    ## Handles a click on the delete button, which needs two clicks:
    #  the first click asks for confirmation (button text "Delete?"), the second
    #  deletes the layout named in the name field, then selects "Default" and
    #  restores the starting layout. Does nothing if that layout cannot be deleted.
    #  The question times out after deleteTimeoutMs (see expireDelete).
    #  @return nothing
    #
    def requestDelete(self):
        name = self.nameField.value
        if not self.controller.canDelete(name):
            self.cancelDelete()
            return
        if not self.deletePending:
            self.deletePending = True
            self.deleteButton.text = confirmDeleteText
            self.deleteRequestId += 1
            if self.schedule is not None:
                requestId = self.deleteRequestId
                self.schedule(deleteTimeoutMs, lambda: self.expireDelete(requestId))
            return
        self.controller.deleteLayout(name)
        self.cancelDelete()
        self.screen.layout = self.defaultLayout
        self.showSelected(defaultLayoutName)

    ## Tells whether the delete button waits for the confirming second click.
    #  @return True   if the next requestDelete deletes the layout
    #
    def isDeletePending(self):
        return self.deletePending

    ## Cancels a pending delete: the button shows only its icon again.
    #  Picking a layout, saving or editing the name also cancels it.
    #  @return nothing
    #
    def cancelDelete(self):
        self.deletePending = False
        self.deleteButton.text = ""

    ## Cancels the pending delete when its time is up, unless a newer question was asked.
    #  The first click of requestDelete schedules this with its own request id.
    #  @param  requestId   id of the question that timed out
    #  @return nothing
    #
    def expireDelete(self, requestId):
        if self.deletePending and requestId == self.deleteRequestId:
            self.cancelDelete()

    ## Lets the window's Escape key cancel a pending delete.
    #  @param  app   the BUI app (main window) that contains this selector
    #  @return nothing
    #
    def bindKeys(self, app):
        app.bind(cancelKey, self.cancelDelete)

    ## Enables the delete button only if the name field names a deletable layout.
    #  @return nothing
    #
    def updateDeleteButton(self):
        self.deleteButton.enabled = self.controller.canDelete(self.nameField.value)

    ## Saves the current layout under the name from the name field.
    #  A layout that already has this name is overwritten.
    #  @return nothing
    #
    def saveCurrent(self):
        self.cancelDelete()
        name = self.controller.saveLayout(self.nameField.value, self.screen.layout)
        self.showSelected(name)
