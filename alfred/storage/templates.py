## Templates shipped with Alfred (folder alfred/templates/).
#  templates/sets/ holds the set that every new set is copied from.
#

from pathlib import Path

templatesDir = Path(__file__).resolve().parent.parent / "templates"
defaultTemplateName = "Default"


## Returns the folder of the template set for new sets.
#  @return Path   alfred/templates/sets/Default
#
def getTemplateSetFolder():
    return templatesDir / "sets" / defaultTemplateName
