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
BUNDLED_FAMILY = ""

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


def _font_folder() -> Path:
    package = Path(__file__).resolve().parent
    for folder in (package.parent / "font", package.parent.parent / "font", package / "font"):
        if folder.is_dir():
            return folder
    return package.parent / "font"


def _font_files() -> list[Path]:
    folder = _font_folder()
    if not folder.is_dir():
        return []
    suffixes = {".ttf", ".otf", ".ttc", ".otc"}
    files = [path for path in folder.iterdir() if path.is_file() and path.suffix.lower() in suffixes]

    def rank(path: Path) -> tuple[int, str]:
        low = path.name.casefold()
        return (0 if "simhei" in low or "hei" in low else 1, low)

    return sorted(files, key=rank)


def _sfnt_family(data: bytes) -> str:
    import struct

    if len(data) < 12:
        return ""
    count = struct.unpack(">H", data[4:6])[0]
    name_off = name_len = None
    for index in range(count):
        rec = 12 + index * 16
        if rec + 16 > len(data) or data[rec : rec + 4] != b"name":
            continue
        name_off, name_len = struct.unpack(">II", data[rec + 8 : rec + 16])
        break
    if name_off is None or name_off + 6 > len(data):
        return ""
    table = data[name_off : name_off + name_len]
    records, string_offset = struct.unpack(">HH", table[2:6])
    chosen = ""
    best = -1
    for index in range(records):
        rec = 6 + index * 12
        if rec + 12 > len(table):
            break
        platform, encoding, _language, name_id, length, offset = struct.unpack(">HHHHHH", table[rec : rec + 12])
        if name_id not in (1, 16):
            continue
        start = string_offset + offset
        raw = table[start : start + length]
        if platform in (0, 3):
            try:
                text = raw.decode("utf-16-be")
            except UnicodeDecodeError:
                continue
        elif platform == 1 and encoding == 0:
            text = raw.decode("latin-1", errors="ignore")
        else:
            continue
        text = text.replace("\x00", "").strip()
        if not text:
            continue
        rank = (2 if name_id == 16 else 1) + (1 if platform == 3 else 0)
        if rank > best:
            best = rank
            chosen = text
    return chosen


def _font_family_name(path: Path) -> str:
    import struct

    data = path.read_bytes()
    if data[:4] == b"ttcf" and len(data) >= 16:
        offset = struct.unpack(">I", data[12:16])[0]
        data = data[offset:]
    return _sfnt_family(data) or path.stem.strip()


def _register_windows_fonts(files: list[Path]) -> None:
    import ctypes

    gdi = ctypes.windll.gdi32
    for path in files:
        gdi.AddFontResourceExW(str(path), 0x10, 0)


def register_project_fonts() -> None:
    """只使用项目 font 目录里的字体。必须在 import tkinter 之前调用。"""
    global BUNDLED_FAMILY
    files = _font_files()
    BUNDLED_FAMILY = _font_family_name(files[0]) if files else ""
    if sys.platform == "win32" or not files:
        return
    folder = files[0].parent.resolve()
    cache = folder / ".cache"
    cache.mkdir(exist_ok=True)
    conf = folder / "fonts.conf"
    directory = str(folder).replace("&", "&")
    cachedir = str(cache.resolve()).replace("&", "&")
    conf.write_text(
        "<?xml version=\"1.0\"?>\n"
        "<fontconfig>\n"
        f"  <dir>{directory}</dir>\n"
        f"  <cachedir>{cachedir}</cachedir>\n"
        "  <include ignore_missing=\"yes\">/etc/fonts/fonts.conf</include>\n"
        "</fontconfig>\n",
        encoding="utf-8",
    )
    os.environ["FONTCONFIG_FILE"] = str(conf)
    os.environ.pop("FONTCONFIG_PATH", None)


def launch_gui() -> None:
    global tk, ttk, tkfont, filedialog, messagebox
    register_project_fonts()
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
    if sys.platform == "win32":
        _register_windows_fonts(_font_files())
    FileOrganizerUI().run()

