## Tests for the set commands of the CLI (alfred.view.cli.setCommands), derived
#  from their interface promises. Commands run through main or runCommand.
#

import json

import pytest

from alfred.storage.appConfig import AppConfig
from alfred.view.cli.main import CliContext, askYesNo, createParser, main, runCommand


## Runs a command with a fresh context and returns exit code and output.
#  @param  capsys    pytest helper that captures the output
#  @param  words     the command line words
#  @param  context   the CLI context; None = CliContext()
#  @return tuple     (exit code, stdout text, stderr text)
#
def run(capsys, words, context=None):
    code = runCommand(createParser(), context or CliContext(), words)
    out = capsys.readouterr()
    return code, out.out, out.err


## Runs a command with --json and returns exit code and parsed output.
#  @param  capsys    pytest helper that captures the output
#  @param  words     the command line words (without --json)
#  @param  context   the CLI context; None = CliContext()
#  @return tuple     (exit code, parsed JSON)
#
def runJson(capsys, words, context=None):
    code, out, _ = run(capsys, ["--json", *words], context)
    return code, json.loads(out)


## Stores a copy of the test sets as sets folder in the default alfred.conf.
#  @param  testSets      copy of the test sets
#  @return Path          the sets folder
#
@pytest.fixture
def setsFolder(testSets):
    AppConfig().setSetsFolder(testSets)
    return testSets


## A CLI context with a test trash that is available.
#  @param  makeTrash    factory for test trashes
#  @return CliContext   the context
#
@pytest.fixture
def trashContext(makeTrash):
    return CliContext(trash=makeTrash())


# ---------------------------------------------------------------- folder


## "folder" without a stored folder says so; JSON gives null.
#  @param  capsys   pytest helper that captures the output
#  @return nothing
#
def testFolderNotChosen(capsys):
    code, out, _ = run(capsys, ["folder"])
    assert code == 0
    assert "No sets folder" in out
    assert runJson(capsys, ["folder"]) == (0, {"folder": None})


## "folder PATH" stores the folder in alfred.conf.
#  @param  capsys     pytest helper that captures the output
#  @param  tmp_path   pytest's temporary folder
#  @return nothing
#
def testFolderChoose(capsys, tmp_path):
    target = tmp_path / "My Sets"
    code, out, _ = run(capsys, ["folder", str(target)])
    assert code == 0
    assert str(target) in out
    assert AppConfig().getSetsFolder() == str(target)
    assert runJson(capsys, ["folder"]) == (0, {"folder": str(target)})


## "folder" with a file is an error (exit code 1, message on stderr).
#  @param  capsys     pytest helper that captures the output
#  @param  tmp_path   pytest's temporary folder
#  @return nothing
#
def testFolderError(capsys, tmp_path):
    (tmp_path / "file").write_text("")
    code, _, err = run(capsys, ["folder", str(tmp_path / "file")])
    assert code == 1
    assert err.startswith("error:")
    code, data = runJson(capsys, ["folder", str(tmp_path / "file")])
    assert code == 1 and "error" in data


# ---------------------------------------------------------------- list


## "set list" shows a table with names and counts; the active set has "*".
#  @param  capsys       pytest helper that captures the output
#  @param  setsFolder   the test sets as sets folder
#  @return nothing
#
def testSetListText(capsys, setsFolder):
    AppConfig().setActiveSet("Office")
    code, out, _ = run(capsys, ["set", "list"])
    assert code == 0
    lines = out.splitlines()
    assert "NAME" in lines[0] and "RULES" in lines[0] and "ACTIONS" in lines[0]
    office = [line for line in lines if "Office" in line][0]
    assert office.startswith("*")
    assert "7" in office and "5" in office
    assert not [line for line in lines if "Test" in line][0].startswith("*")


## "sets" is short for "set list"; JSON lists dicts with "active".
#  @param  capsys       pytest helper that captures the output
#  @param  setsFolder   the test sets as sets folder
#  @return nothing
#
def testSetsJson(capsys, setsFolder):
    AppConfig().setActiveSet("Office")
    code, data = runJson(capsys, ["sets"])
    assert code == 0
    assert [entry["name"] for entry in data] == ["Empty", "LivingRoom", "Office", "Test"]
    office = data[2]
    assert office == {"name": "Office", "rules": 7, "actions": 5, "complete": True,
                      "missing": [], "active": True}
    assert data[0]["active"] is False


## An incomplete set is marked in the text list.
#  @param  capsys       pytest helper that captures the output
#  @param  setsFolder   the test sets as sets folder
#  @return nothing
#
def testSetListMarksIncomplete(capsys, setsFolder):
    (setsFolder / "Bare").mkdir()
    _, out, _ = run(capsys, ["sets"])
    bare = [line for line in out.splitlines() if "Bare" in line][0]
    assert "missing" in bare and "rules" in bare


## Without a sets folder, "set list" is an error.
#  @param  capsys   pytest helper that captures the output
#  @return nothing
#
def testSetListWithoutFolder(capsys):
    code, _, err = run(capsys, ["set", "list"])
    assert code == 1
    assert "folder" in err


## An empty sets folder gives a hint in text and [] in JSON.
#  @param  capsys     pytest helper that captures the output
#  @param  tmp_path   pytest's temporary folder
#  @return nothing
#
def testSetListEmpty(capsys, tmp_path):
    AppConfig().setSetsFolder(tmp_path / "none")
    code, out, _ = run(capsys, ["sets"])
    assert code == 0 and "No sets" in out
    assert runJson(capsys, ["sets"]) == (0, [])


# ---------------------------------------------------------------- new, copy, rename, use


## "set new NAME" creates the set and makes it active.
#  @param  capsys       pytest helper that captures the output
#  @param  setsFolder   the test sets as sets folder
#  @return nothing
#
def testSetNew(capsys, setsFolder):
    assert runJson(capsys, ["set", "new", "Kitchen"]) == (0, {"created": "Kitchen"})
    assert (setsFolder / "Kitchen" / "actions" / "buzz.action").exists()
    assert AppConfig().getActiveSet() == "Kitchen"
    code, out, _ = run(capsys, ["set", "new"])
    assert code == 0 and "New Set" in out


## "set new" with an invalid or used name is an error.
#  @param  capsys       pytest helper that captures the output
#  @param  setsFolder   the test sets as sets folder
#  @return nothing
#
def testSetNewErrors(capsys, setsFolder):
    assert run(capsys, ["set", "new", "office"])[0] == 1
    assert run(capsys, ["set", "new", "a/b"])[0] == 1


## "set copy" copies with an automatic or a given name.
#  @param  capsys       pytest helper that captures the output
#  @param  setsFolder   the test sets as sets folder
#  @return nothing
#
def testSetCopy(capsys, setsFolder):
    assert runJson(capsys, ["set", "copy", "office"]) == (
        0, {"created": "Office copy", "source": "Office"})
    assert runJson(capsys, ["set", "copy", "Office", "Work"]) == (
        0, {"created": "Work", "source": "Office"})
    assert run(capsys, ["set", "copy", "Kitchen"])[0] == 1


## "set rename" renames a set.
#  @param  capsys       pytest helper that captures the output
#  @param  setsFolder   the test sets as sets folder
#  @return nothing
#
def testSetRename(capsys, setsFolder):
    assert runJson(capsys, ["set", "rename", "office", "Work"]) == (
        0, {"renamed": "Office", "to": "Work"})
    assert (setsFolder / "Work").is_dir()
    assert run(capsys, ["set", "rename", "Work", "Test"])[0] == 1


## "set rename" without the new name is wrong usage (exit code 2).
#  @param  capsys       pytest helper that captures the output
#  @param  setsFolder   the test sets as sets folder
#  @return nothing
#
def testSetRenameUsage(capsys, setsFolder):
    assert run(capsys, ["set", "rename", "Office"])[0] == 2


## "set use" makes a set active.
#  @param  capsys       pytest helper that captures the output
#  @param  setsFolder   the test sets as sets folder
#  @return nothing
#
def testSetUse(capsys, setsFolder):
    assert runJson(capsys, ["set", "use", "office"]) == (0, {"active": "Office"})
    assert AppConfig().getActiveSet() == "Office"
    assert run(capsys, ["set", "use", "Kitchen"])[0] == 1


## Names with spaces work as one quoted word (main and shell pass words).
#  @param  capsys       pytest helper that captures the output
#  @param  setsFolder   the test sets as sets folder
#  @return nothing
#
def testNamesWithSpaces(capsys, setsFolder):
    assert main(["set", "new", "Living Room 2"]) == 0
    assert (setsFolder / "Living Room 2").is_dir()


# ---------------------------------------------------------------- delete


## "set delete" moves the set to the trash.
#  @param  capsys         pytest helper that captures the output
#  @param  setsFolder     the test sets as sets folder
#  @param  trashContext   context with an available test trash
#  @return nothing
#
def testSetDeleteToTrash(capsys, setsFolder, trashContext):
    assert runJson(capsys, ["set", "delete", "office"], trashContext) == (
        0, {"deleted": "Office", "method": "trash"})
    assert not (setsFolder / "Office").exists()


## "set delete --permanent" deletes for good.
#  @param  capsys         pytest helper that captures the output
#  @param  setsFolder     the test sets as sets folder
#  @param  trashContext   context with an available test trash
#  @return nothing
#
def testSetDeletePermanent(capsys, setsFolder, trashContext):
    code, data = runJson(capsys, ["set", "delete", "Office", "--permanent"], trashContext)
    assert (code, data) == (0, {"deleted": "Office", "method": "permanent"})
    assert trashContext.trash.moved == []


## Without a trash and without a way to ask, delete is an error that names
#  --permanent; the set stays.
#  @param  capsys       pytest helper that captures the output
#  @param  setsFolder   the test sets as sets folder
#  @param  makeTrash    factory for test trashes
#  @return nothing
#
def testSetDeleteWithoutTrashCannotAsk(capsys, setsFolder, makeTrash):
    context = CliContext(trash=makeTrash(available=False))
    code, _, err = run(capsys, ["set", "delete", "Office"], context)
    assert code == 1
    assert "--permanent" in err
    assert (setsFolder / "Office").exists()


## Without a trash, the user is asked; "yes" deletes for good.
#  @param  capsys       pytest helper that captures the output
#  @param  setsFolder   the test sets as sets folder
#  @param  makeTrash    factory for test trashes
#  @return nothing
#
def testSetDeleteWithoutTrashAsksYes(capsys, setsFolder, makeTrash):
    questions = []
    context = CliContext(trash=makeTrash(available=False),
                         confirm=lambda q: questions.append(q) or True)
    code, out, _ = run(capsys, ["set", "delete", "Office"], context)
    assert code == 0
    assert len(questions) == 1 and "Office" in questions[0]
    assert not (setsFolder / "Office").exists()


## Without a trash, "no" keeps the set and is an error.
#  @param  capsys       pytest helper that captures the output
#  @param  setsFolder   the test sets as sets folder
#  @param  makeTrash    factory for test trashes
#  @return nothing
#
def testSetDeleteWithoutTrashAsksNo(capsys, setsFolder, makeTrash):
    context = CliContext(trash=makeTrash(available=False), confirm=lambda q: False)
    code, _, err = run(capsys, ["set", "delete", "Office"], context)
    assert code == 1
    assert (setsFolder / "Office").exists()


## With --json the user is never asked, even if confirm is given.
#  @param  capsys       pytest helper that captures the output
#  @param  setsFolder   the test sets as sets folder
#  @param  makeTrash    factory for test trashes
#  @return nothing
#
def testSetDeleteJsonNeverAsks(capsys, setsFolder, makeTrash):
    questions = []
    context = CliContext(trash=makeTrash(available=False),
                         confirm=lambda q: questions.append(q) or True)
    code, data = runJson(capsys, ["set", "delete", "Office"], context)
    assert code == 1 and "--permanent" in data["error"]
    assert questions == []
    assert (setsFolder / "Office").exists()


## Deleting a missing set is an error.
#  @param  capsys         pytest helper that captures the output
#  @param  setsFolder     the test sets as sets folder
#  @param  trashContext   context with an available test trash
#  @return nothing
#
def testSetDeleteMissing(capsys, setsFolder, trashContext):
    assert run(capsys, ["set", "delete", "Kitchen"], trashContext)[0] == 1


# ---------------------------------------------------------------- context and help


## The context creates one set controller and keeps it.
#  @return nothing
#
def testContextKeepsController():
    context = CliContext()
    assert context.getSetController() is context.getSetController()


## "set" without a subcommand prints its usage and is wrong usage.
#  @param  capsys   pytest helper that captures the output
#  @return nothing
#
def testSetWithoutSubcommand(capsys):
    code, _, err = run(capsys, ["set"])
    assert code == 2


## askYesNo accepts "y" and "yes" (any case) and nothing else.
#  @param  monkeypatch   pytest helper to replace input
#  @param  answer        the typed answer
#  @param  expected      the expected result
#  @return nothing
#
@pytest.mark.parametrize("answer, expected", [("y", True), ("YES", True), (" yes ", True),
                                              ("", False), ("n", False), ("ja", False)])
def testAskYesNo(monkeypatch, answer, expected):
    monkeypatch.setattr("builtins.input", lambda prompt: answer)
    assert askYesNo("Delete?") is expected


## askYesNo shows "[y/N]" and returns False at the end of input.
#  @param  monkeypatch   pytest helper to replace input
#  @return nothing
#
def testAskYesNoPromptAndEof(monkeypatch):
    prompts = []

    ## Records the prompt and ends the input.
    #  @param  prompt    the prompt text
    #  @return nothing   (raises EOFError)
    #
    def fakeInput(prompt):
        prompts.append(prompt)
        raise EOFError

    monkeypatch.setattr("builtins.input", fakeInput)
    assert askYesNo("Delete?") is False
    assert "[y/N]" in prompts[0]


## "set new" creates the set from the template shipped with Alfred.
#  @param  capsys       pytest helper that captures the output
#  @param  setsFolder   the test sets as sets folder
#  @return nothing
#
def testSetNewUsesTemplate(capsys, setsFolder):
    run(capsys, ["set", "new", "Kitchen"])
    code, data = runJson(capsys, ["sets"])
    kitchen = [entry for entry in data if entry["name"] == "Kitchen"][0]
    assert (kitchen["rules"], kitchen["actions"], kitchen["complete"]) == (0, 2, True)
