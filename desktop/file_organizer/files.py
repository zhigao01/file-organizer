from __future__ import annotations

"""路径、排序、哈希和文件记录。"""

import hashlib
import locale
import os
import re
import sys
import threading
from dataclasses import dataclass, field
from datetime import datetime
from pathlib import Path

from .catalog import _INVALID, _RESERVED
from .compat import _lazy_pinyin, _xxhash

try:
    locale.setlocale(locale.LC_COLLATE, "")
except locale.Error:
    pass

def fs_path(path: Path) -> str:
    text = os.path.abspath(os.fspath(path))
    if os.name != "nt" or text.startswith("\\\\?\\") or len(text) < 248:
        return os.fspath(path)
    if text.startswith("\\\\"):
        return "\\\\?\\UNC\\" + text[2:]
    return "\\\\?\\" + text


def safe_filename(name: str) -> str:
    cleaned = _INVALID.sub(" ", name).strip()
    cleaned = re.sub(r"\s+", " ", cleaned).rstrip(". ")
    return cleaned


def file_sample_hash(path: Path, cancel: threading.Event | None = None) -> str | None:
    hasher = _xxhash.xxh64() if _xxhash is not None else hashlib.blake2b(digest_size=16)
    try:
        size = path.stat().st_size
        with open(fs_path(path), "rb") as handle:
            if cancel is not None and cancel.is_set():
                return None
            head = handle.read(65536)
            hasher.update(head)
            if size > 131072:
                handle.seek(size - 65536)
                hasher.update(handle.read(65536))
    except OSError:
        return None
    return hasher.hexdigest()


def format_size(size: int) -> str:
    if size < 1024:
        return f"{size} B"
    if size < 1024 ** 2:
        return f"{size / 1024:.1f} KB"
    if size < 1024 ** 3:
        return f"{size / 1024 / 1024:.1f} MB"
    return f"{size / 1024 ** 3:.2f} GB"


def format_mtime(timestamp: float) -> str:
    try:
        return datetime.fromtimestamp(timestamp).strftime("%Y-%m-%d %H:%M")
    except (OverflowError, OSError, ValueError):
        return "—"


_NAME_CACHE: dict[str, str] = {}


def name_sort_key(name: str) -> str:
    cached = _NAME_CACHE.get(name)
    if cached is not None:
        return cached
    if _lazy_pinyin is not None:
        key = "".join(_lazy_pinyin(name)).casefold()
    else:
        key = locale.strxfrm(name.casefold())
    if len(_NAME_CACHE) > 20000:
        _NAME_CACHE.clear()
    _NAME_CACHE[name] = key
    return key


def sanitize_folder_name(name: str, limit: int = 80) -> str:
    text = _INVALID.sub(" ", name)
    text = re.sub(r"\s+", " ", text).strip().rstrip(". ")
    if not text:
        text = "未命名"
    head = text.split(".", 1)[0].upper()
    if head in _RESERVED:
        text = f"_{text}"
    if len(text) > limit:
        text = text[:limit].rstrip(". ")
    return text or "未命名"


def unique_path(path: Path, reserved: set[str] | None = None) -> Path:
    reserved = reserved or set()
    candidate = path
    stem, suffix = path.stem, path.suffix
    number = 1
    while candidate.exists() or str(candidate) in reserved:
        candidate = path.with_name(f"{stem} ({number}){suffix}")
        number += 1
    return candidate


def is_hidden(path: Path, name: str) -> bool:
    if name.startswith("."):
        return True
    if os.name != "nt":
        return False
    try:
        import ctypes
        attrs = ctypes.windll.kernel32.GetFileAttributesW(str(path))
        return attrs != -1 and bool(attrs & 2)
    except Exception:
        return False


def file_hash(path: Path, cancel: threading.Event | None = None, chunk: int = 1024 * 1024) -> str | None:
    hasher = _xxhash.xxh64() if _xxhash is not None else hashlib.blake2b(digest_size=16)
    try:
        with open(fs_path(path), "rb") as handle:
            while True:
                if cancel is not None and cancel.is_set():
                    return None
                block = handle.read(chunk)
                if not block:
                    break
                hasher.update(block)
    except OSError:
        return None
    return hasher.hexdigest()


def record_from_stat(path: Path, name: str, stat: os.stat_result) -> FileRecord:
    dot = name.rfind(".")
    ext = name[dot + 1:].lower() if dot > 0 else ""
    return FileRecord(path=path, name=name, ext=ext, size=stat.st_size, mtime=stat.st_mtime)


def record_from_path(path: Path) -> FileRecord:
    return record_from_stat(path, path.name, path.stat())


def open_with_system(path: Path) -> None:
    if sys.platform == "win32":
        os.startfile(fs_path(path))  # type: ignore[attr-defined]
        return
    import subprocess
    command = ["open", str(path)] if sys.platform == "darwin" else ["xdg-open", str(path)]
    subprocess.Popen(command, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)


def reveal_in_folder(path: Path) -> None:
    import subprocess
    if sys.platform == "win32":
        subprocess.Popen(["explorer", "/select,", fs_path(path)])
        return
    target = path.parent if path.exists() else path.parent
    if sys.platform == "darwin":
        subprocess.Popen(["open", "-R", str(path)])
    else:
        subprocess.Popen(["xdg-open", str(target)], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)


@dataclass(frozen=True)
class FileRecord:
    path: Path
    name: str
    ext: str
    size: int
    mtime: float

    @property
    def id(self) -> str:
        return str(self.path)


@dataclass
class Group:
    label: str
    files: list[FileRecord]
    keep_ids: set[str] = field(default_factory=set)


def _sort_name(files: list[FileRecord]) -> list[FileRecord]:
    return sorted(files, key=lambda item: (name_sort_key(item.name), name_sort_key(str(item.path))))

