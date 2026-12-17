## Tests for alfred.view.cli.main, derived from its interface promises.
#

import argparse
import json
import subprocess
import sys

import pytest

from alfred import appVersion
from alfred.view.cli.main import CliContext, createParser, main, runCommand
from alfred.view.cli.output import CliError


## Creates a parser with one test command "demo" that runs the given handler.
#  @param  handler          function(args, context) that returns the result or raises CliError
#  @param  formatText       function that turns the result into text, or None
#  @return ArgumentParser   the parser
#
def makeDemoParser(handler, formatText=None):
    parser = argparse.ArgumentParser(prog="alfred")
    parser.add_argument("--json", action="store_true")
    subparsers = parser.add_subparsers(dest="command")
    demo = subparsers.add_parser("demo")
    demo.set_defaults(handler=handler, formatText=formatText)
    return parser


## createParser accepts --version and prints the program name and version.
#  @param  capsys    pytest helper that captures the output
#  @return nothing
#
def testVersion(capsys):
    assert main(["--version"]) == 0
    assert capsys.readouterr().out.strip() == f"alfred {appVersion}"


## --help prints the usage and returns 0.
#  @param  capsys    pytest helper that captures the output
#  @return nothing
#
def testHelp(capsys):
    assert main(["--help"]) == 0
    assert "usage: alfred" in capsys.readouterr().out


## An unknown command is wrong usage: exit code 2.
#  @param  capsys    pytest helper that captures the output
#  @return nothing
#
def testUnknownCommandIsWrongUsage(capsys):
    assert main(["no-such-command"]) == 2
    assert "invalid choice" in capsys.readouterr().err


## Without a terminal, "alfred" without a command and "alfred shell" print the help.
#  @param  capsys    pytest helper that captures the output (stdin is not a terminal here)
#  @param  words     the command line words
#  @return nothing
#
@pytest.mark.parametrize("words", [[], ["shell"]])
def testWithoutTerminalShellPrintsHelp(capsys, words):
    assert main(words) == 0
    assert "usage: alfred" in capsys.readouterr().out


## runCommand runs the handler, prints its result as text and returns 0.
#  @param  capsys    pytest helper that captures the output
#  @return nothing
#
def testRunCommandPrintsTextResult(capsys):
    parser = makeDemoParser(lambda args, context: ["a", "b"], lambda r: ",".join(r))
    assert runCommand(parser, CliContext(), ["demo"]) == 0
    assert capsys.readouterr().out == "a,b\n"


## runCommand prints the result as JSON with --json.
#  @param  capsys    pytest helper that captures the output
#  @return nothing
#
def testRunCommandPrintsJsonResult(capsys):
    parser = makeDemoParser(lambda args, context: {"ok": True}, lambda r: "text")
    assert runCommand(parser, CliContext(), ["--json", "demo"]) == 0
    assert json.loads(capsys.readouterr().out) == {"ok": True}


## runCommand passes the context it was given to the handler.
#  @param  capsys    pytest helper that captures the output
#  @return nothing
#
def testRunCommandPassesContext(capsys):
    context = CliContext()
    seen = []
    parser = makeDemoParser(lambda args, ctx: seen.append(ctx))
    runCommand(parser, context, ["demo"])
    assert seen == [context]


## A CliError from the handler gives exit code 1 and an error message on stderr.
#  @param  capsys    pytest helper that captures the output
#  @return nothing
#
def testRunCommandReportsCliError(capsys):
    ## Handler that always fails with a user error.
    #  @param  args      parsed arguments (unused)
    #  @param  context   CLI context (unused)
    #  @return nothing
    #
    def failingHandler(args, context):
        raise CliError("no such set")

    parser = makeDemoParser(failingHandler)
    assert runCommand(parser, CliContext(), ["demo"]) == 1
    captured = capsys.readouterr()
    assert captured.err == "error: no such set\n"
    assert captured.out == ""


## With --json, a CliError is printed as {"error": message} and still gives exit code 1.
#  @param  capsys    pytest helper that captures the output
#  @return nothing
#
def testRunCommandReportsCliErrorAsJson(capsys):
    ## Handler that always fails with a user error.
    #  @param  args      parsed arguments (unused)
    #  @param  context   CLI context (unused)
    #  @return nothing
    #
    def failingHandler(args, context):
        raise CliError("no such set")

    parser = makeDemoParser(failingHandler)
    assert runCommand(parser, CliContext(), ["--json", "demo"]) == 1
    assert json.loads(capsys.readouterr().out) == {"error": "no such set"}


## Wrong usage inside runCommand returns 2 instead of ending the program (needed by the shell).
#  @param  capsys    pytest helper that captures the output
#  @return nothing
#
def testRunCommandDoesNotExitOnWrongUsage(capsys):
    assert runCommand(createParser(), CliContext(), ["no-such-command"]) == 2


## createParser accepts --json before the command.
#  @return nothing
#
def testParserAcceptsJsonBeforeCommand():
    args = createParser().parse_args(["--json", "shell"])
    assert args.json is True


## Importing the CLI does not load BUI (the CLI must run without it).
#  @return nothing
#
def testCliDoesNotImportBui():
    code = ("import sys, alfred.view.cli.main; "
            "print([m for m in sys.modules if m.split('.')[0] in ('bui', 'blenderui', 'buipy')])")
    out = subprocess.run([sys.executable, "-c", code], capture_output=True, text=True,
                         check=True).stdout
    assert out.strip() == "[]"
