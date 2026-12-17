## CLI commands for the rules of a set: rules, rule list.
#

import argparse

from alfred.controller.ruleController import NoActiveSetError
from alfred.model.buddyRule import maxRules
from alfred.view.cli.output import CliError, formatTable
from alfred.view.cli.setCommands import cliErrors

# Status column of the rule table.
statusSymbols = {"enabled": "on", "disabled": "off", "error": "!"}


## Registers the commands "rules" and "rule list".
#  @param  subparsers   the subparsers of the main parser
#  @param  common       parent parser with the options every command accepts
#  @return nothing
#
def addRuleCommands(subparsers, common):
    setOption = argparse.ArgumentParser(add_help=False)
    setOption.add_argument("--set", metavar="NAME", dest="setName",
                           help="the set (default: the active set)")

    rules = subparsers.add_parser("rules", parents=[common, setOption],
                                  help="list the rules of a set (= rule list)")
    rules.set_defaults(handler=runRuleList, formatText=formatRuleList)

    ruleParser = subparsers.add_parser("rule", parents=[common], help="show the rules")
    actions = ruleParser.add_subparsers(dest="ruleCommand", metavar="action", required=True)
    listParser = actions.add_parser("list", parents=[common, setOption],
                                    help="list the rules of a set")
    listParser.set_defaults(handler=runRuleList, formatText=formatRuleList)


## Lists the rules of a set (the active set without --set).
#  @param  args      the parsed arguments (set)
#  @param  context   the CliContext
#  @return dict      RuleList.toDict()
#
def runRuleList(args, context):
    with cliErrors():
        try:
            return context.getRuleController().listRules(args.setName).toDict()
        except NoActiveSetError as error:
            raise CliError("No active set. Choose one with: alfred set use NAME, "
                           "or name the set with --set NAME") from error


## Formats the rule list as a table with a summary line.
#  @param  result   the result of runRuleList
#  @return str      the text
#
def formatRuleList(result):
    if not result["rules"]:
        return f'Set "{result["set"]}" has no rules.'
    rows = []
    for rule in result["rules"]:
        error = rule["error"]
        trigger = error if error and not rule["actionProblem"] else rule["triggerText"]
        action = error if rule["actionProblem"] else rule["action"]
        limit = f'{rule["left"]}/{rule["limit"]}' if rule["limit"] else ""
        rows.append([statusSymbols[rule["status"]], rule["name"], trigger, action, limit,
                     rule["fileName"]])
    lines = [formatTable(["ST", "NAME", "TRIGGER", "ACTION", "LIMIT", "FILE"], rows), ""]
    count = result["count"]
    errors = result["errors"]
    errorText = "no errors" if errors == 0 else f"{errors} error" + ("s" if errors > 1 else "")
    ruleText = f"{count} rule" + ("s" if count != 1 else "")
    if result["tooMany"]:
        lines.append(f"Buddy loads at most {maxRules} rules; the others are ignored.")
    lines.append(f'Set "{result["set"]}": {ruleText}, {errorText}.')
    return "\n".join(lines)
