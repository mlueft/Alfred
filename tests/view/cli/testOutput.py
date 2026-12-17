## Tests for alfred.view.cli.output, derived from its interface promises.
#

import json

import pytest

from alfred.view.cli.output import CliError, formatTable, printError, printResult


## CliError is an exception that carries its message.
#  @return nothing
#
def testCliErrorIsExceptionWithMessage():
    with pytest.raises(Exception) as info:
        raise CliError("no such set")
    assert str(info.value) == "no such set"


## printResult with asJson prints valid JSON of the result, including non-ASCII text.
#  @param  capsys    pytest helper that captures stdout and stderr
#  @return nothing
#
def testPrintResultAsJson(capsys):
    result = [{"name": "Übersicht", "areas": 2}]
    printResult(result, True)
    out = capsys.readouterr().out
    assert json.loads(out) == result
    assert "Übersicht" in out


## printResult with asJson prints null for a result of None.
#  @param  capsys    pytest helper that captures stdout and stderr
#  @return nothing
#
def testPrintResultNoneAsJson(capsys):
    printResult(None, True)
    assert json.loads(capsys.readouterr().out) is None


## printResult without asJson uses formatText to turn the result into text.
#  @param  capsys    pytest helper that captures stdout and stderr
#  @return nothing
#
def testPrintResultUsesFormatText(capsys):
    printResult([1, 2], False, lambda values: "sum=" + str(sum(values)))
    assert capsys.readouterr().out == "sum=3\n"


## printResult without formatText prints str(result).
#  @param  capsys    pytest helper that captures stdout and stderr
#  @return nothing
#
def testPrintResultWithoutFormatText(capsys):
    printResult("done", False)
    assert capsys.readouterr().out == "done\n"


## printResult prints nothing as text for None or for an empty formatted text.
#  @param  capsys    pytest helper that captures stdout and stderr
#  @return nothing
#
def testPrintResultPrintsNothingForEmptyResult(capsys):
    printResult(None, False)
    printResult([], False, lambda rows: "")
    assert capsys.readouterr().out == ""


## printError writes "error: <message>" to stderr and nothing to stdout.
#  @param  capsys    pytest helper that captures stdout and stderr
#  @return nothing
#
def testPrintErrorAsText(capsys):
    printError("no such set", False)
    captured = capsys.readouterr()
    assert captured.err == "error: no such set\n"
    assert captured.out == ""


## printError with asJson writes {"error": message} to stdout.
#  @param  capsys    pytest helper that captures stdout and stderr
#  @return nothing
#
def testPrintErrorAsJson(capsys):
    printError("no such set", True)
    captured = capsys.readouterr()
    assert json.loads(captured.out) == {"error": "no such set"}
    assert captured.err == ""


## formatTable gives "(none)" when there are no rows.
#  @return nothing
#
def testFormatTableWithoutRows():
    assert formatTable(["NAME"], []) == "(none)"


## formatTable aligns columns to the widest cell or header, separated by two spaces.
#  @return nothing
#
def testFormatTableAlignsColumns():
    text = formatTable(["NAME", "N"], [["a", 1], ["long name", 22]])
    assert text.splitlines() == [
        "NAME       N",
        "a          1",
        "long name  22",
    ]


## formatTable converts values with str and does not leave trailing spaces.
#  @return nothing
#
def testFormatTableConvertsValuesAndTrimsLines():
    text = formatTable(["A", "B"], [[None, True], [3.5, ""]])
    lines = text.splitlines()
    assert lines[1].split() == ["None", "True"]
    assert lines[2].split() == ["3.5"]
    assert all(line == line.rstrip() for line in lines)
