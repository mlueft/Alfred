## Entry point of the CLI (command alfred): single commands or an interactive shell.
#

import argparse
import sys

from alfred import appVersion
from alfred.controller.ruleController import RuleController
from alfred.controller.setController import SetController
from alfred.storage.appConfig import AppConfig
from alfred.view.cli.output import CliError, printError, printResult
from alfred.view.cli.ruleCommands import addRuleCommands
from alfred.view.cli.setCommands import addSetCommands
from alfred.view.cli.shell import runShell


## Gives the commands access to the controllers; creates each one on first use.
#  Keeps the controllers alive for all commands of one shell session.
#  @param  config    the AppConfig; None = alfred.conf in the config folder
#  @param  trash     the Trash for deleting sets; None = the system trash
#  @param  confirm   function(question) -> bool that asks the user a yes/no
#                    question; None = cannot ask (not an interactive terminal)
#
class CliContext:

    ## Remembers the parts; the controllers are created on first use.
    #  @param  config    the AppConfig; None = alfred.conf in the config folder
    #  @param  trash     the Trash for deleting sets; None = the system trash
    #  @param  confirm   function(question) -> bool that asks the user a yes/no
    #                    question; None = cannot ask (not an interactive terminal)
    #  @return nothing
    #
    def __init__(self, config=None, trash=None, confirm=None):
        self.config = config
        self.trash = trash
        self.confirm = confirm
        self.setController = None
        self.ruleController = None

    ## Returns the set controller (created on first use).
    #  @return SetController   the controller
    #
    def getSetController(self):
        if self.setController is None:
            self.setController = SetController(self.config or AppConfig(), self.trash)
        return self.setController

    ## Returns the RuleController for the SetController (created on first use).
    #  @return RuleController   the controller for the rules of the sets
    #
    def getRuleController(self):
        if self.ruleController is None:
            self.ruleController = RuleController(self.getSetController())
        return self.ruleController


## Asks a yes/no question in the terminal; only "y" and "yes" count as yes.
#  @param  question   the question, without the "[y/N]" hint
#  @return True       if the user answered yes (False also on end of input)
#
def askYesNo(question):
    try:
        answer = input(f"{question} [y/N] ")
    except EOFError:
        return False
    return answer.strip().lower() in ("y", "yes")


## Creates the argument parser with all commands.
#  @return ArgumentParser   the parser
#
def createParser():
    # --json is accepted before and after the command: "alfred --json rules list"
    # and "alfred rules list --json". SUPPRESS keeps the subcommand from resetting it.
    # Command modules get "common" as parent parser for their commands.
    common = argparse.ArgumentParser(add_help=False)
    common.add_argument("--json", action="store_true", default=argparse.SUPPRESS,
                        help="print the result as JSON")

    parser = argparse.ArgumentParser(
        prog="alfred",
        description="Manage configuration sets of the Buddy app for the Flipper Zero. "
                    "Without a command, an interactive shell starts.")
    parser.add_argument("--json", action="store_true", help="print the result as JSON")
    parser.add_argument("--version", action="version", version=f"alfred {appVersion}")
    subparsers = parser.add_subparsers(dest="command", metavar="command")
    shellParser = subparsers.add_parser("shell", help="start the interactive shell")
    shellParser.set_defaults(handler=None)
    addSetCommands(subparsers, common)
    addRuleCommands(subparsers, common)
    return parser


## Runs one command given as a list of words (without the program name).
#  @param  parser    the argument parser from createParser
#  @param  context   the CLI context with the controllers
#  @param  words     the command line words, e.g. ["rules", "list", "--json"]
#  @return int       exit code: 0 = success, 1 = error, 2 = wrong usage
#
def runCommand(parser, context, words):
    try:
        args = parser.parse_args(words)
    except SystemExit as exit:  # argparse exits on --help, --version and usage errors
        return exit.code if isinstance(exit.code, int) else 0
    asJson = getattr(args, "json", False)
    handler = getattr(args, "handler", None)
    if handler is None:
        parser.print_help()
        return 0
    try:
        result = handler(args, context)
    except CliError as error:
        printError(str(error), asJson)
        return 1
    printResult(result, asJson, getattr(args, "formatText", None))
    return 0


## Starts the CLI: runs the command from the command line or the interactive shell.
#  @param  argv   command line words without the program name; None = sys.argv[1:]
#  @return int    exit code (also passed to sys.exit when run as a program)
#
def main(argv=None):
    words = sys.argv[1:] if argv is None else list(argv)
    parser = createParser()
    context = CliContext(confirm=askYesNo if sys.stdin.isatty() else None)
    if not words or words == ["shell"]:
        if not sys.stdin.isatty():
            parser.print_help()
            return 0
        runShell(lambda line: runCommand(parser, context, line))
        return 0
    return runCommand(parser, context, words)


if __name__ == "__main__":
    sys.exit(main())
