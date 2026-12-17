## Interactive shell of the CLI: the same commands as on the command line, one per line.
#

import shlex

try:
    import readline  # noqa: F401 - enables line editing and history for input()
except ImportError:
    pass

prompt = "alfred> "
exitWords = {"exit", "quit"}


## Runs the interactive shell until the user types exit, quit or presses Ctrl+D.
#  @param  runLine   function that runs one command given as a list of words
#                    and returns an exit code
#  @return nothing
#
def runShell(runLine):
    print("Alfred shell. Type 'help' for commands, 'exit' to leave.")
    while True:
        try:
            line = input(prompt)
        except EOFError:
            print()
            return
        except KeyboardInterrupt:
            print()
            continue
        try:
            words = shlex.split(line)
        except ValueError as error:
            print(f"error: {error}")
            continue
        if not words:
            continue
        if words[0] in exitWords:
            return
        if words[0] == "help":
            words = words[1:] + ["--help"]
        if words[0] == "shell":
            print("error: already in the shell")
            continue
        runLine(words)
