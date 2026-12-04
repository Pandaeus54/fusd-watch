"""Allow `python -m fusd_watch` to run the CLI."""

import sys

from fusd_watch.cli import main

if __name__ == "__main__":
    sys.exit(main())
