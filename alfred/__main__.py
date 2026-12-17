## Runs the CLI with `python -m alfred` (same as the command alfred).
#

import sys

from alfred.view.cli.main import main

if __name__ == "__main__":
    sys.exit(main())
