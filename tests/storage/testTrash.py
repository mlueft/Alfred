## Tests for alfred.storage.trash, derived from its interface promises.
#  The real gio is never run: a small script plays the program, so the user's
#  trash is not touched.
#

import sys

from alfred.storage.trash import Trash


## Writes a script that records its arguments and exits with a given code.
#  @param  folder     folder for the script and its log
#  @param  exitCode   exit code of the script
#  @return tuple      (path of the script, path of the log file)
#
def makeFakeGio(folder, exitCode=0):
    log = folder / "args.log"
    script = folder / "fakegio"
    script.write_text(
        f"#!{sys.executable}\n"
        "import sys\n"
        f"open({str(log)!r}, 'w').write('\\n'.join(sys.argv[1:]))\n"
        f"sys.exit({exitCode})\n")
    script.chmod(0o755)
    return script, log


## A program that does not exist makes the trash unavailable.
#  @param  tmp_path   pytest's temporary folder
#  @return nothing
#
def testUnavailableWithoutProgram(tmp_path):
    trash = Trash(str(tmp_path / "no-such-program"))
    assert not trash.isAvailable()


## Without the program, moveToTrash returns False and leaves the file.
#  @param  tmp_path   pytest's temporary folder
#  @return nothing
#
def testMoveWithoutProgramFails(tmp_path):
    victim = tmp_path / "victim"
    victim.mkdir()
    assert Trash(str(tmp_path / "no-such-program")).moveToTrash(victim) is False
    assert victim.exists()


## An existing program makes the trash available.
#  @param  tmp_path   pytest's temporary folder
#  @return nothing
#
def testAvailableWithProgram(tmp_path):
    script, _ = makeFakeGio(tmp_path)
    assert Trash(str(script)).isAvailable()


## moveToTrash calls "<program> trash -- <path>" and returns True on success.
#  @param  tmp_path   pytest's temporary folder
#  @return nothing
#
def testMoveCallsGioTrash(tmp_path):
    script, log = makeFakeGio(tmp_path)
    victim = tmp_path / "-strange name"
    assert Trash(str(script)).moveToTrash(victim) is True
    assert log.read_text().split("\n") == ["trash", "--", str(victim)]


## An error of the program makes moveToTrash return False.
#  @param  tmp_path   pytest's temporary folder
#  @return nothing
#
def testMoveReportsProgramError(tmp_path):
    script, _ = makeFakeGio(tmp_path, exitCode=1)
    assert Trash(str(script)).moveToTrash(tmp_path / "x") is False
