"""桌面版文件整理器。"""

VERSION = "1.4"
DISPLAY_LIMIT = 2500

from .engine import FileOrganizer

__all__ = ["DISPLAY_LIMIT", "FileOrganizer", "VERSION"]
