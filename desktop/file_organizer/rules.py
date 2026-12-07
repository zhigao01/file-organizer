from __future__ import annotations

"""设置、名称清洗和该留哪一份。"""

import json
import re
from dataclasses import dataclass, field
from pathlib import Path

from .catalog import normalize_category, normalize_ext
from .files import FileRecord, name_sort_key

DEFAULT_KEEP = ["epub", "azw3", "mobi", "azw", "pdf", "docx", "xlsx", "png", "jpg", "mp4", "mp3", "zip", "txt"]
DEFAULT_EXCLUDE = [".git", "node_modules", "__pycache__", ".venv", "venv"]
DEFAULT_IGNORE = ["Thumbs.db", "desktop.ini", ".DS_Store"]
_COPY_RE = re.compile(r"(?:\s*[-_]\s*|\s+)?(?:副本|复制|copy)(?:\s*[（(]\d+[）)])?$", re.IGNORECASE)
_NUMBER_RE = re.compile(r"\s*[（(]\d+[）)]$")
_TAG_RE = re.compile(r"\s*[【\[][^】\]]{1,24}[】\]]$")

def settings_file() -> Path:
    return Path.home() / ".file-organizer" / "settings.json"


@dataclass
class AppSettings:
    include_hidden: bool = False
    types: list[tuple[str, str]] = field(default_factory=list)
    keep_order: list[str] = field(default_factory=lambda: list(DEFAULT_KEEP))
    clean_copies: bool = True
    clean_tags: bool = False
    min_bytes: int = 0
    exclude_dirs: list[str] = field(default_factory=lambda: list(DEFAULT_EXCLUDE))
    reference_paths: list[str] = field(default_factory=list)
    type_with_year: bool = False
    large_bytes: int = 100 * 1024 * 1024
    ignore_names: list[str] = field(default_factory=lambda: list(DEFAULT_IGNORE))
    last_folder: str = ""


def _string_list(value: object) -> list[str]:
    if not isinstance(value, list):
        return []
    return [str(item).strip() for item in value if str(item).strip()]


def load_settings() -> AppSettings:
    settings = AppSettings()
    path = settings_file()
    if not path.is_file():
        return settings
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError, UnicodeError):
        return settings
    if not isinstance(data, dict):
        return settings
    settings.include_hidden = bool(data.get("includeHidden"))
    last_folder = data.get("lastFolder")
    if isinstance(last_folder, str):
        settings.last_folder = last_folder
    by_ext: dict[str, str] = {}
    raw_rules = data.get("types")
    if isinstance(raw_rules, list):
        for item in raw_rules:
            if not isinstance(item, dict):
                continue
            ext = normalize_ext(str(item.get("ext", "")))
            category = normalize_category(str(item.get("category", "")))
            if ext and category:
                by_ext[ext] = category
    settings.types = list(by_ext.items())
    rules = data.get("rules") if isinstance(data.get("rules"), dict) else {}
    order = [normalize_ext(str(item)) for item in rules.get("keepOrder", [])] if isinstance(rules, dict) else []
    order = [item for item in order if item]
    if order:
        settings.keep_order = list(dict.fromkeys(order))
    if isinstance(rules, dict):
        settings.clean_copies = rules.get("cleanCopies") is not False
        settings.clean_tags = rules.get("cleanTags") is True
        settings.type_with_year = rules.get("typeWithYear") is True
        exclude = _string_list(rules.get("excludeDirs"))
        if "excludeDirs" in rules:
            settings.exclude_dirs = exclude
        settings.reference_paths = _string_list(rules.get("referencePaths"))
        if "ignoreNames" in rules:
            settings.ignore_names = _string_list(rules.get("ignoreNames"))
        try:
            settings.min_bytes = max(0, int(rules.get("minBytes") or 0))
        except (TypeError, ValueError):
            settings.min_bytes = 0
        try:
            large = int(rules.get("largeBytes") or settings.large_bytes)
            settings.large_bytes = large if large > 0 else settings.large_bytes
        except (TypeError, ValueError):
            pass
    return settings


def save_settings(settings: AppSettings) -> None:
    path = settings_file()
    path.parent.mkdir(parents=True, exist_ok=True)
    payload = {
        "includeHidden": settings.include_hidden,
        "lastFolder": settings.last_folder,
        "types": [{"ext": ext, "category": category} for ext, category in settings.types],
        "rules": {
            "keepOrder": settings.keep_order,
            "cleanCopies": settings.clean_copies,
            "cleanTags": settings.clean_tags,
            "minBytes": settings.min_bytes,
            "excludeDirs": settings.exclude_dirs,
            "referencePaths": settings.reference_paths,
            "ignoreNames": settings.ignore_names,
            "typeWithYear": settings.type_with_year,
            "largeBytes": settings.large_bytes,
        },
    }
    path.write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")


def clean_stem(stem: str, copies: bool, tags: bool) -> str:
    current = stem.strip()
    if not copies and not tags:
        return current or stem
    previous = None
    while current and current != previous:
        previous = current
        if copies:
            current = _NUMBER_RE.sub("", current)
            current = _COPY_RE.sub("", current).strip()
        if tags:
            current = _TAG_RE.sub("", current).strip()
    return current or stem


def is_reference(path: Path, patterns: list[str]) -> bool:
    parts = [part.lower() for part in path.parts if part not in (path.anchor, "/", "\\")]
    for raw in patterns:
        token = raw.strip().replace("\\", "/").strip("/")
        if not token:
            continue
        want = [part.lower() for part in token.split("/") if part]
        if len(want) == 1 and want[0] in parts:
            return True
        for index in range(0, len(parts) - len(want) + 1):
            if parts[index:index + len(want)] == want:
                return True
    return False


def keep_sort_key(item: FileRecord, settings: AppSettings):
    reference = 0 if is_reference(item.path, settings.reference_paths) else 1
    try:
        rank = settings.keep_order.index(item.ext)
    except ValueError:
        rank = 1000
    return (reference, rank, -item.size, len(item.name), name_sort_key(item.name))


