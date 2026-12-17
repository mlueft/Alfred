## Workspace of the main window: areas the user splits, joins and resizes as in Blender.
#

from blenderui.components import AreaSplit, Editor, Label, Screen

# Editor names and their Blender icons, in the order of the editor-type menu.
setsEditor = "Sets"
rulesEditor = "Rules"
actionsEditor = "Actions"
settingsEditor = "Settings"
infoEditor = "Info"

editorIcons = {
    setsEditor: "FILEBROWSER",
    rulesEditor: "OUTLINER",
    actionsEditor: "SEQUENCE",
    settingsEditor: "PREFERENCES",
    infoEditor: "INFO",
}


## Creates the content of an editor that is not implemented yet.
#  @param  name       editor name shown in the placeholder text
#  @return function   factory that BUI calls with the area; it returns the Editor
#
def createPlaceholderFactory(name):

    ## Builds the placeholder editor for one area.
    #  @param  area     the BUI area that will show the editor
    #  @return Editor   the editor with a placeholder label
    #
    def createEditor(area):
        return Editor(Label(f"{name} – not implemented yet", align="center"))

    return createEditor


## Creates the starting layout: sets on the left, rules above actions in the
#  middle, settings on the right and a small info area at the bottom.
#  @return AreaSplit   the layout tree for the screen
#
def createDefaultLayout():
    middle = AreaSplit("h", 0.5, rulesEditor, actionsEditor)
    centerAndRight = AreaSplit("v", 0.7, middle, settingsEditor)
    content = AreaSplit("v", 0.2, setsEditor, centerAndRight)
    return AreaSplit("h", 0.85, content, infoEditor)


## Creates the workspace with all Alfred editors and the default layout.
#  @param  setsFactory    factory for the Sets editor (e.g. a SetsEditorFactory);
#                         None = placeholder
#  @param  rulesFactory   factory for the Rules editor (e.g. a RulesEditorFactory);
#                         None = placeholder
#  @return Screen         the workspace with all Alfred editors
#
def createWorkspace(setsFactory=None, rulesFactory=None):
    editors = {
        name: (icon, createPlaceholderFactory(name))
        for name, icon in editorIcons.items()
    }
    if setsFactory is not None:
        editors[setsEditor] = (editorIcons[setsEditor], setsFactory)
    if rulesFactory is not None:
        editors[rulesEditor] = (editorIcons[rulesEditor], rulesFactory)
    return Screen(editors, createDefaultLayout())
