## Tests for alfred/view/cli/ruleCommands.py: the commands "rules" and
#  "rule list".
#

import json

import pytest

from alfred.storage.appConfig import AppConfig
from alfred.view.cli.main import CliContext, createParser, runCommand


## Runs a CLI command and returns exit code and output.
#  @param  capsys    pytest's capsys fixture
#  @param  words     the command line words
#  @return tuple     (exit code, stdout, stderr)
#
def run(capsys, words):
    code = runCommand(createParser(), CliContext(), words)
    out = capsys.readouterr()
    return code, out.out, out.err


## Runs a CLI command with --json and returns exit code and parsed output.
#  @param  capsys    pytest's capsys fixture
#  @param  words     the command line words
#  @return tuple     (exit code, parsed JSON)
#
def runJson(capsys, words):
    code, out, _ = run(capsys, ["--json", *words])
    return code, json.loads(out)


## The test sets as sets folder, with "Test" as the active set.
#  @param  testSets   copy of the test sets
#  @return Path       the sets folder
#
@pytest.fixture
def setsFolder(testSets):
    config = AppConfig()
    config.setSetsFolder(testSets)
    config.setActiveSet("Test")
    return testSets


## "rules" lists the rules of the active set as a table with a summary.
#  @param  capsys       pytest's capsys fixture
#  @param  setsFolder   the test sets with "Test" active
#  @return nothing
#
def testRulesText(capsys, setsFolder):
    code, out, _ = run(capsys, ["rules"])
    assert code == 0
    lines = out.splitlines()
    assert lines[0].split() == ["ST", "NAME", "TRIGGER", "ACTION", "LIMIT", "FILE"]
    christmas = next(line for line in lines if "christmas.rule" in line)
    assert christmas.split()[0] == "on"
    assert "Calendar 18:00 Every day 24.12" in christmas
    broken = next(line for line in lines if "missing_action.rule" in line)
    assert broken.split()[0] == "!"
    assert "No action Teleport" in broken
    assert "off" == next(line for line in lines if "ir_raw.rule" in line).split()[0]
    assert "1/3" in next(line for line in lines if "temperature.rule" in line)
    assert lines[-1] == 'Set "Test": 8 rules, 1 error.'


## "rule list" is the same as "rules"; --set chooses another set.
#  @param  capsys       pytest's capsys fixture
#  @param  setsFolder   the test sets with "Test" active
#  @return nothing
#
def testRuleListWithSet(capsys, setsFolder):
    assert run(capsys, ["rule", "list"])[1] == run(capsys, ["rules"])[1]
    code, out, _ = run(capsys, ["rules", "--set", "office"])
    assert code == 0
    assert out.splitlines()[-1] == 'Set "Office": 7 rules, no errors.'


## --json gives the RuleList as data; --json may also follow the command.
#  @param  capsys       pytest's capsys fixture
#  @param  setsFolder   the test sets with "Test" active
#  @return nothing
#
def testRulesJson(capsys, setsFolder):
    code, data = runJson(capsys, ["rules"])
    assert code == 0
    assert data["set"] == "Test"
    assert data["count"] == 8 and data["errors"] == 1 and data["tooMany"] is False
    assert [rule["fileName"] for rule in data["rules"]][0] == "bad_action.rule"
    code, out, _ = run(capsys, ["rule", "list", "--set", "Office", "--json"])
    assert json.loads(out)["set"] == "Office"


## A set without rules says so.
#  @param  capsys       pytest's capsys fixture
#  @param  setsFolder   the test sets with "Test" active
#  @return nothing
#
def testRulesEmptySet(capsys, setsFolder):
    code, out, _ = run(capsys, ["rules", "--set", "Empty"])
    assert code == 0
    assert out.strip() == 'Set "Empty" has no rules.'


## Errors: without an active set, for an unknown set and without a sets folder
#  the exit code is 1 and JSON mode gives {"error": ...}.
#  @param  capsys       pytest's capsys fixture
#  @param  setsFolder   the test sets with "Test" active
#  @return nothing
#
def testRulesErrors(capsys, setsFolder):
    code, _, err = run(capsys, ["rules", "--set", "Nope"])
    assert code == 1 and "Nope" in err
    AppConfig().setActiveSet(None)
    code, data = runJson(capsys, ["rules"])
    assert code == 1 and "error" in data
    assert "alfred set use" in data["error"] and "--set" in data["error"]


## Without a sets folder, "rules" fails with exit code 1.
#  @param  capsys   pytest's capsys fixture
#  @return nothing
#
def testRulesWithoutFolder(capsys):
    code, _, err = run(capsys, ["rules"])
    assert code == 1
    assert err.startswith("error:")


## More rules than Buddy loads are reported.
#  @param  capsys       pytest's capsys fixture
#  @param  setsFolder   the test sets with "Test" active
#  @return nothing
#
def testRulesTooMany(capsys, setsFolder):
    rules = setsFolder / "Empty" / "rules"
    for index in range(33):
        (rules / f"r{index:02}.rule").write_text(
            f"Filetype: Buddy Rule\nVersion: 1\nName: R{index}\nTrigger: manual\nAction: Buzz\n",
            encoding="utf-8")
    code, out, _ = run(capsys, ["rules", "--set", "Empty"])
    assert "Buddy loads at most 32 rules" in out


## "rule" without an action is a usage error (exit code 2).
#  @param  capsys   pytest's capsys fixture
#  @return nothing
#
def testRuleWithoutAction(capsys):
    assert run(capsys, ["rule"])[0] == 2
