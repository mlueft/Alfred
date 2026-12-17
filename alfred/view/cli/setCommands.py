## CLI commands for the sets folder and the sets:
#  alfred folder [PATH]
#  alfred set list | new [NAME] | copy SOURCE [TARGET] | rename OLD NEW
#             | delete NAME [--permanent] | use NAME
#  alfred sets   (short for "alfred set list")
#

from contextlib import contextmanager

from alfred.controller.setController import SetError, TrashUnavailableError, deletedToTrash
from alfred.view.cli.output import CliError, formatTable


## Turns a SetError raised inside the with block into a CliError.
#  @return nothing (used as "with cliErrors():")
#
@contextmanager
def cliErrors():
    try:
        yield
    except SetError as error:
        raise CliError(str(error)) from error


## Registers the commands "folder", "set" and "sets".
#  @param  subparsers   the subparsers object of the main parser
#  @param  common       parent parser with the common options (--json)
#  @return nothing
#
def addSetCommands(subparsers, common):
    folder = subparsers.add_parser(
        "folder", parents=[common], help="show or choose the sets folder")
    folder.add_argument("path", nargs="?", help="new sets folder (created if missing)")
    folder.set_defaults(handler=runFolder, formatText=formatFolder)

    sets = subparsers.add_parser("sets", parents=[common], help="list the sets (= set list)")
    sets.set_defaults(handler=runSetList, formatText=formatSetList)

    setParser = subparsers.add_parser("set", parents=[common], help="manage the sets")
    actions = setParser.add_subparsers(dest="setCommand", metavar="action", required=True)

    listParser = actions.add_parser("list", parents=[common], help="list the sets")
    listParser.set_defaults(handler=runSetList, formatText=formatSetList)

    new = actions.add_parser("new", parents=[common], help="create an empty set")
    new.add_argument("name", nargs="?", help='name of the set (default: "New Set")')
    new.set_defaults(handler=runSetNew, formatText=formatSetChange)

    copy = actions.add_parser("copy", parents=[common], help="duplicate a set")
    copy.add_argument("source", help="set to copy")
    copy.add_argument("target", nargs="?", help='name of the copy (default: "<source> copy")')
    copy.set_defaults(handler=runSetCopy, formatText=formatSetChange)

    rename = actions.add_parser("rename", parents=[common], help="rename a set")
    rename.add_argument("old", help="current name")
    rename.add_argument("new", help="new name")
    rename.set_defaults(handler=runSetRename, formatText=formatSetChange)

    delete = actions.add_parser("delete", parents=[common],
                                help="move a set to the trash (or delete it for good)")
    delete.add_argument("name", help="set to delete")
    delete.add_argument("--permanent", action="store_true",
                        help="delete for good instead of moving to the trash")
    delete.set_defaults(handler=runSetDelete, formatText=formatSetChange)

    use = actions.add_parser("use", parents=[common], help="make a set the active set")
    use.add_argument("name", help="set to activate")
    use.set_defaults(handler=runSetUse, formatText=formatSetChange)


## Shows the sets folder, or chooses it if a path is given.
#  @param  args      parsed arguments (path: str or None)
#  @param  context   the CLI context
#  @return dict      {"folder": path or None}
#
def runFolder(args, context):
    controller = context.getSetController()
    if args.path is not None:
        with cliErrors():
            return {"folder": controller.setSetsFolder(args.path)}
    return {"folder": controller.getSetsFolder()}


## Lists all sets with their number of rules and actions.
#  @param  args      parsed arguments
#  @param  context   the CLI context
#  @return list      one dict per set (SetSummary.toDict plus "active": bool)
#
def runSetList(args, context):
    controller = context.getSetController()
    with cliErrors():
        summaries = controller.listSets()
        active = controller.getActiveSet()
    return [dict(summary.toDict(), active=summary.name == active) for summary in summaries]


## Creates a new, empty set.
#  @param  args      parsed arguments (name: str or None)
#  @param  context   the CLI context
#  @return dict      {"created": name}
#
def runSetNew(args, context):
    with cliErrors():
        return {"created": context.getSetController().createSet(args.name)}


## Copies a set.
#  @param  args      parsed arguments (source: str, target: str or None)
#  @param  context   the CLI context
#  @return dict      {"created": name of the copy, "source": name of the source}
#
def runSetCopy(args, context):
    controller = context.getSetController()
    with cliErrors():
        source = controller.resolveName(args.source)
        return {"created": controller.duplicateSet(source, args.target), "source": source}


## Renames a set.
#  @param  args      parsed arguments (old: str, new: str)
#  @param  context   the CLI context
#  @return dict      {"renamed": old name, "to": new name}
#
def runSetRename(args, context):
    controller = context.getSetController()
    with cliErrors():
        old = controller.resolveName(args.old)
        return {"renamed": old, "to": controller.renameSet(old, args.new)}


## Deletes a set: to the trash, or for good with --permanent. Without a trash
#  the user is asked (only in an interactive terminal and not with --json).
#  @param  args      parsed arguments (name: str, permanent: bool, json)
#  @param  context   the CLI context
#  @return dict      {"deleted": name, "method": "trash" or "permanent"}
#
def runSetDelete(args, context):
    controller = context.getSetController()
    with cliErrors():
        name = controller.resolveName(args.name)
        try:
            method = controller.deleteSet(name, permanent=args.permanent)
        except TrashUnavailableError:
            canAsk = context.confirm is not None and not getattr(args, "json", False)
            if not canAsk:
                raise CliError(f'The trash is not available. Run again with --permanent '
                               f'to delete "{name}" for good.')
            if not context.confirm(f'The trash is not available. Delete "{name}" for good?'):
                raise CliError(f'"{name}" was not deleted.')
            method = controller.deleteSet(name, permanent=True)
    return {"deleted": name, "method": method}


## Makes a set the active set.
#  @param  args      parsed arguments (name: str)
#  @param  context   the CLI context
#  @return dict      {"active": name}
#
def runSetUse(args, context):
    with cliErrors():
        return {"active": context.getSetController().setActiveSet(args.name)}


## Formats the result of "folder" as text.
#  @param  result   the dict returned by runFolder
#  @return str      the text
#
def formatFolder(result):
    if result["folder"] is None:
        return "No sets folder chosen. Choose one with: alfred folder PATH"
    return f"Sets folder: {result['folder']}"


## Formats the set list as a table; the active set is marked with "*".
#  @param  result   the list returned by runSetList
#  @return str      the table, or a hint if there are no sets
#
def formatSetList(result):
    if not result:
        return "No sets yet. Create one with: alfred set new NAME"
    rows = []
    for entry in result:
        status = "" if entry["complete"] else "missing: " + ", ".join(entry["missing"])
        rows.append(["*" if entry["active"] else "", entry["name"], entry["rules"],
                     entry["actions"], status])
    return formatTable(["", "NAME", "RULES", "ACTIONS", "STATUS"], rows)


## Formats the result of new, copy, rename, delete and use as one line of text.
#  @param  result   the dict returned by the command
#  @return str      the text
#
def formatSetChange(result):
    if "renamed" in result:
        return f'Renamed "{result["renamed"]}" to "{result["to"]}".'
    if "source" in result:
        return f'Copied "{result["source"]}" to "{result["created"]}" (now active).'
    if "created" in result:
        return f'Created "{result["created"]}" (now active).'
    if "deleted" in result:
        where = "to the trash" if result["method"] == deletedToTrash else "for good"
        return f'Deleted "{result["deleted"]}" {where}.'
    return f'Active set: "{result["active"]}".'
