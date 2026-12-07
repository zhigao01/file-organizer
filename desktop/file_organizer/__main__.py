"""python -m file_organizer"""

import sys

from .selftest import run_self_test
from .ui import launch_gui


def main() -> None:
    if "--self-test" in sys.argv:
        raise SystemExit(run_self_test())
    launch_gui()


if __name__ == "__main__":
    main()
