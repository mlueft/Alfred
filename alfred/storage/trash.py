## Moves files and folders to the system trash with the program gio (GLib).
#  Where gio is missing (e.g. outside Linux desktops), the trash is unavailable.
#

import shutil
import subprocess

defaultTrashProgram = "gio"


## The system trash.
#  @param  program   name or path of the gio program
#
class Trash:

    ## Remembers which program to use.
    #  @param  program   name or path of the gio program
    #  @return nothing
    #
    def __init__(self, program=defaultTrashProgram):
        self.program = program

    ## Tells whether the trash can be used (the program is found).
    #  @return True   if the program is found
    #
    def isAvailable(self):
        return shutil.which(self.program) is not None

    ## Moves a file or folder to the trash ("gio trash -- path").
    #  @param  path   the file or folder (str or Path)
    #  @return True   if it was moved, False if the trash is unavailable or the
    #                 program reported an error
    #
    def moveToTrash(self, path):
        program = shutil.which(self.program)
        if program is None:
            return False
        result = subprocess.run([program, "trash", "--", str(path)],
                                stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        return result.returncode == 0
