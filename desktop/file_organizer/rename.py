from __future__ import annotations

"""批量改名。规则与网页版 src/lib/rules.ts 的 renamePlan 对齐。"""

import re
from datetime import datetime
from pathlib import Path

from .files import safe_filename
from .rules import clean_stem

_NAME_TOKEN = re.compile(r"\{(stem|ext|date|year|month|day|n)\}")


def fill_name_template(template: str, stem: str, ext: str, index: int, mtime: float) -> str:
    try:
        when = datetime.fromtimestamp(mtime or 0)
    except (OverflowError, OSError, ValueError):
        when = datetime(1970, 1, 1)
    values = {
        "stem": stem,
        "ext": ext,
        "date": when.strftime("%Y-%m-%d"),
        "year": when.strftime("%Y"),
        "month": when.strftime("%m"),
        "day": when.strftime("%d"),
        "n": f"{index:03d}",
    }
    return _NAME_TOKEN.sub(lambda match: values.get(match.group(1), match.group(0)), template)


def rename_pattern_error(mode: str, find: str) -> str:
    if mode != "regex" or not find:
        return ""
    if len(find) > 200:
        return "正则最长 200 个字符。"
    try:
        re.compile(find)
    except re.error as exc:
        return f"这不是一条有效的正则：{exc}"
    return ""


def expand_replacement(template: str, groups: tuple, stem: str, ext: str, index: int, mtime: float) -> str:
    text = fill_name_template(template, stem, ext, index, mtime)

    def repl(match: re.Match) -> str:
        number = int(match.group(1) or match.group(2)) - 1
        if 0 <= number < len(groups) and groups[number] is not None:
            return str(groups[number])
        return ""

    return re.sub(r"\\(\d+)|\$(\d+)", repl, text)


def planned_name(name: str, ext: str, mode: str, find: str, repl: str, text: str, index: int, strip_tags: bool, mtime: float = 0) -> str:
    stem = Path(name).stem
    original = stem
    if mode == "replace":
        if not find:
            return name
        stem = stem.replace(find, fill_name_template(repl, original, ext, index, mtime))
    elif mode == "prefix":
        stem = f"{fill_name_template(text, original, ext, index, mtime)}{stem}"
    elif mode == "suffix":
        stem = f"{stem}{fill_name_template(text, original, ext, index, mtime)}"
    elif mode == "clean":
        stem = clean_stem(stem, True, strip_tags)
    elif mode == "number":
        number = f"{index:03d}"
        head = fill_name_template(text, original, ext, index, mtime)
        stem = f"{(head or stem).strip()} {number}".strip()
    elif mode == "regex":
        if not find or rename_pattern_error(mode, find):
            return name
        pattern = re.compile(find)

        def replacer(match: re.Match) -> str:
            return expand_replacement(repl, match.groups(), original, ext, index, mtime)

        stem = pattern.sub(replacer, stem)
    elif mode == "date":
        stem = fill_name_template(text.strip() or "{date} {stem}", original, ext, index, mtime)
    stem = stem.strip() or original
    filename = safe_filename(f"{stem}.{ext}" if ext else stem)
    return filename or name


def reserve_filename(folder: str, filename: str, used: set[str]) -> str:
    stem = Path(filename).stem
    suffix = Path(filename).suffix
    candidate = filename
    number = 1
    while f"{folder}\n{candidate.casefold()}" in used:
        candidate = f"{stem} ({number}){suffix}"
        number += 1
    used.add(f"{folder}\n{candidate.casefold()}")
    return candidate

