## Output of the CLI: results as readable text or as JSON (--json).
#

import json
import sys


## Error of a CLI command that is reported to the user (not a program error).
#  The CLI prints it and exits with code 1.
#  @param  message   text that describes what went wrong
#
class CliError(Exception):
    pass


## Prints the result of a command.
#  @param  result       the data returned by the command (dict, list, str or None)
#  @param  asJson       True = print JSON, False = print text
#  @param  formatText   function that turns the result into text; None = print str(result)
#  @return nothing
#
def printResult(result, asJson, formatText=None):
    if asJson:
        print(json.dumps(result, ensure_ascii=False, indent=2))
    elif result is not None:
        text = formatText(result) if formatText else str(result)
        if text:
            print(text)


## Prints an error message to stderr (as JSON with --json).
#  @param  message   the error message
#  @param  asJson    True = print {"error": message} to stdout instead
#  @return nothing
#
def printError(message, asJson):
    if asJson:
        print(json.dumps({"error": message}, ensure_ascii=False, indent=2))
    else:
        print(f"error: {message}", file=sys.stderr)


## Formats rows as a table with left-aligned columns.
#  @param  headers   list of column titles
#  @param  rows      list of rows, each a list of values (converted with str)
#  @return str       the table as text, or "(none)" if there are no rows
#
def formatTable(headers, rows):
    if not rows:
        return "(none)"
    cells = [[str(value) for value in row] for row in rows]
    widths = [max(len(headers[i]), *(len(row[i]) for row in cells)) for i in range(len(headers))]
    lines = ["  ".join(headers[i].ljust(widths[i]) for i in range(len(headers))).rstrip()]
    for row in cells:
        lines.append("  ".join(row[i].ljust(widths[i]) for i in range(len(row))).rstrip())
    return "\n".join(lines)
