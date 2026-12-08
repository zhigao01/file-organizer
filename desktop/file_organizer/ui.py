from __future__ import annotations

"""Tk 界面。逻辑放在 engine，确认和落盘放在这里。"""

import os
import queue
import shutil
import sys
import threading
from pathlib import Path

from . import DISPLAY_LIMIT, VERSION
from .catalog import BUILTIN_TYPES, normalize_category, normalize_ext
from .compat import _lazy_pinyin, _send2trash, _xxhash
from .engine import FileOrganizer
from .files import (
    FileRecord,
    Group,
    format_mtime,
    format_size,
    fs_path,
    name_sort_key,
    open_with_system,
    record_from_path,
    reveal_in_folder,
    sanitize_folder_name,
    unique_path,
)
from .rename import planned_name, rename_pattern_error, reserve_filename, safe_filename
from .rules import load_settings, save_settings

# 启动时才填上，这样导入本模块不要求安装 Tk。
tk = None
ttk = None
tkfont = None
filedialog = None
messagebox = None

def enable_windows_dpi() -> None:
    if sys.platform != "win32":
        return
    try:
        import ctypes
        try:
            ctypes.windll.shcore.SetProcessDpiAwareness(1)
        except Exception:
            ctypes.windll.user32.SetProcessDPIAware()
    except Exception:
        pass

class FileOrganizerUI:
    """Tk 界面。方法在同目录的 ui_methods_*.py，导入时装到这个类上。"""


def _install_methods() -> None:
    folder = Path(__file__).resolve().parent
    for path in sorted(folder.glob("ui_methods_*.py")):
        namespace: dict[str, object] = {}
        exec(compile(path.read_text(encoding="utf-8"), str(path), "exec"), globals(), namespace)
        for name, value in namespace.items():
            if callable(value):
                setattr(FileOrganizerUI, name, value)


_install_methods()


def _show_errors(title: str, errors: list[str]) -> None:
    if not errors or messagebox is None:
        return
    preview = "\n".join(errors[:12])
    if len(errors) > 12:
        preview += f"\n…另有 {len(errors) - 12} 条"
    messagebox.showwarning(title, preview)


def _use_system_fontconfig() -> None:
    """Anaconda 自带的 Tk 不读 /etc/fonts，已安装的 Noto CJK 也会变成空按钮。"""
    if sys.platform == "win32":
        return
    conf = "/etc/fonts/fonts.conf"
    if os.path.isfile(conf):
        os.environ["FONTCONFIG_FILE"] = conf
    if os.path.isdir("/etc/fonts"):
        os.environ["FONTCONFIG_PATH"] = "/etc/fonts"


def launch_gui() -> None:
    global tk, ttk, tkfont, filedialog, messagebox
    _use_system_fontconfig()
    enable_windows_dpi()
    try:
        import tkinter as _tk
        from tkinter import filedialog as _filedialog
        from tkinter import messagebox as _messagebox
        from tkinter import ttk as _ttk
        import tkinter.font as _tkfont
    except ImportError:
        print("无法加载 Tk 界面。", file=sys.stderr)
        print("Fedora: sudo dnf install python3-tkinter", file=sys.stderr)
        print("Debian/Ubuntu: sudo apt install python3-tk", file=sys.stderr)
        print("Windows: 安装 python.org 的 Python 时请勾选 tcl/tk。", file=sys.stderr)
        raise SystemExit(1)
    tk = _tk
    ttk = _ttk
    tkfont = _tkfont
    filedialog = _filedialog
    messagebox = _messagebox
    FileOrganizerUI().run()

