## Tests for alfred.view.cli.shell, derived from its interface promises.
#

import builtins

import pytest

from alfred.view.cli import shell
from alfred.view.cli.shell import runShell


## Runs the shell with the given input lines and records the commands it runs.
#  @param  monkeypatch   pytest helper used to replace input()
#  @param  lines         input lines; an exception instance in the list is raised instead
#  @return list          the word lists passed to runLine
#
def runWithInput(monkeypatch, lines):
    remaining = list(lines)
    calls = []

    ## Replacement for input(): returns the next line, raises EOFError when none are left.
    #  @param  prompt   the prompt text (ignored)
    #  @return str      the next input line
    #
    def fakeInput(prompt=""):
        if not remaining:
            raise EOFError
        line = remaining.pop(0)
        if isinstance(line, BaseException):
            raise line
        return line

    monkeypatch.setattr(builtins, "input", fakeInput)
    runShell(lambda words: calls.append(words) or 0)
    return calls


## The shell prompt is "alfred> ".
#  @return nothing
#
def testPromptText():
    assert shell.prompt == "alfred> "


## Each line is split into words like a shell does (quotes group words).
#  @param  monkeypatch   pytest helper used to replace input()
#  @return nothing
#
def testLinesAreSplitIntoWords(monkeypatch):
    calls = runWithInput(monkeypatch, ['rules list --set "Living Room"', "exit"])
    assert calls == [["rules", "list", "--set", "Living Room"]]


## "exit" and "quit" end the shell; later lines are not run.
#  @param  monkeypatch   pytest helper used to replace input()
#  @param  word          the word that ends the shell
#  @return nothing
#
@pytest.mark.parametrize("word", ["exit", "quit"])
def testExitWordsEndShell(monkeypatch, word):
    assert runWithInput(monkeypatch, ["a", word, "b"]) == [["a"]]


## End of input (Ctrl+D) ends the shell.
#  @param  monkeypatch   pytest helper used to replace input()
#  @return nothing
#
def testEndOfInputEndsShell(monkeypatch):
    assert runWithInput(monkeypatch, ["a"]) == [["a"]]


## Empty and blank lines run nothing.
#  @param  monkeypatch   pytest helper used to replace input()
#  @return nothing
#
def testBlankLinesRunNothing(monkeypatch):
    assert runWithInput(monkeypatch, ["", "   ", "\t"]) == []


## "help" alone asks for the general help, "help <command>" for that command's help.
#  @param  monkeypatch   pytest helper used to replace input()
#  @return nothing
#
def testHelpBecomesHelpOption(monkeypatch):
    calls = runWithInput(monkeypatch, ["help", "help rules list"])
    assert calls == [["--help"], ["rules", "list", "--help"]]


## "shell" inside the shell is refused and runs nothing.
#  @param  monkeypatch   pytest helper used to replace input()
#  @param  capsys        pytest helper that captures the output
#  @return nothing
#
def testShellInsideShellIsRefused(monkeypatch, capsys):
    assert runWithInput(monkeypatch, ["shell"]) == []
    assert "error" in capsys.readouterr().out


## A line with an unclosed quote reports an error, and the shell continues.
#  @param  monkeypatch   pytest helper used to replace input()
#  @param  capsys        pytest helper that captures the output
#  @return nothing
#
def testUnclosedQuoteReportsErrorAndContinues(monkeypatch, capsys):
    calls = runWithInput(monkeypatch, ['rules "open', "next"])
    assert calls == [["next"]]
    assert "error" in capsys.readouterr().out


## Ctrl+C at the prompt does not end the shell.
#  @param  monkeypatch   pytest helper used to replace input()
#  @return nothing
#
def testCtrlCDoesNotEndShell(monkeypatch):
    assert runWithInput(monkeypatch, [KeyboardInterrupt(), "next"]) == [["next"]]
