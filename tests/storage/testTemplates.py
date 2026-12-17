## Tests for alfred.storage.templates and the template set shipped with Alfred.
#

from alfred.storage.setStore import SetStore
from alfred.storage.templates import getTemplateSetFolder, templatesDir


## The template set is alfred/templates/sets/Default.
#  @return nothing
#
def testTemplateSetFolder():
    folder = getTemplateSetFolder()
    assert folder == templatesDir / "sets" / "Default"
    assert folder.is_dir()
    assert templatesDir.parent.name == "alfred"


## The template set has the full Buddy folder structure.
#  @return nothing
#
def testTemplateSetIsComplete():
    folder = getTemplateSetFolder()
    summary = SetStore(folder.parent).summarize(folder.name)
    assert summary.isComplete


## The template holds the actions Buddy creates on its first start (Buzz and
#  Demo) and no rules; Buddy's global settings (settings.conf) are not part of it.
#  @return nothing
#
def testTemplateContent():
    folder = getTemplateSetFolder()
    assert sorted(p.name for p in (folder / "actions").iterdir()) == ["buzz.action", "demo.action"]
    assert [p for p in (folder / "rules").iterdir() if not p.name.startswith(".")] == []
    assert "Name: Buzz\n" in (folder / "actions" / "buzz.action").read_text()
    assert "Name: Demo\n" in (folder / "actions" / "demo.action").read_text()
    assert sorted(p.name for p in folder.iterdir()) == ["actions", "rules"]
