## Entry point of the GUI (command alfred-gui).
#

from alfred.view.gui.mainWindow import createMainWindow


## Starts the GUI and runs the event loop until the window is closed.
#  @return nothing
#
def main():
    mainWindow = createMainWindow()
    mainWindow.run()


if __name__ == "__main__":
    main()
