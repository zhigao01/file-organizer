#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""启动桌面版。在本目录执行：python file-organizer.py"""

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from file_organizer.__main__ import main

if __name__ == "__main__":
    main()
