"""Allow running cs2cam via `python -m cs2cam`."""
import sys

from .cli import main

if __name__ == "__main__":
    sys.exit(main())
