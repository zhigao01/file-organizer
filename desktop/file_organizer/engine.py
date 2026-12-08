from __future__ import annotations

"""扫描和分组。这里不要弹窗，也不要写磁盘，自测会直接调用。"""

import os
import threading
from collections import defaultdict
from datetime import datetime
from pathlib import Path

from .catalog import BUILTIN_TYPES, normalize_category, type_map
from .files import (
    FileRecord,
    Group,
    file_hash,
    file_sample_hash,
    format_size,
    is_hidden,
    name_sort_key,
    record_from_stat,
)
from .rules import AppSettings, clean_stem, is_reference, keep_sort_key

def _sort_name(files: list[FileRecord]) -> list[FileRecord]:
    return sorted(files, key=lambda item: (name_sort_key(item.name), name_sort_key(str(item.path))))

class FileOrganizer:
    """纯逻辑。界面只负责展示和确认。"""

    @staticmethod
    def scan(root: Path, include_hidden: bool, cancel: threading.Event, progress, exclude_dirs: list[str] | None = None, min_bytes: int = 0, ignore_names: list[str] | None = None) -> tuple[list[FileRecord], list[str], bool]:
        records: list[FileRecord] = []
        errors: list[str] = []
        banned = {name.casefold() for name in (exclude_dirs or []) if name.strip()}
        ignored = {name.casefold() for name in (ignore_names or []) if name.strip()}
        stack = [root]
        count = 0
        while stack:
            if cancel.is_set():
                return records, errors, True
            current = stack.pop()
            try:
                iterator = os.scandir(current)
            except OSError as exc:
                errors.append(str(exc))
                continue
            with iterator:
                for entry in iterator:
                    if cancel.is_set():
                        return records, errors, True
                    name = entry.name
                    path = Path(entry.path)
                    if not include_hidden and is_hidden(path, name):
                        continue
                    try:
                        if entry.is_dir(follow_symlinks=False):
                            if name.casefold() not in banned:
                                stack.append(path)
                            continue
                        if not entry.is_file(follow_symlinks=False):
                            continue
                        stat = entry.stat(follow_symlinks=False)
                    except OSError as exc:
                        errors.append(f"{path}: {exc}")
                        continue
                    if name.casefold() in ignored:
                        continue
                    if stat.st_size < min_bytes:
                        continue
                    records.append(record_from_stat(path, name, stat))
                    count += 1
                    if count % 400 == 0:
                        progress(count)
        progress(count)
        return records, errors, False

    @staticmethod
    def group_by_directory(files: list[FileRecord], root: Path | None) -> list[Group]:
        buckets: dict[str, list[FileRecord]] = defaultdict(list)
        for item in files:
            label = "（所选文件夹）"
            if root is not None:
                try:
                    parent = item.path.parent.resolve().relative_to(root.resolve())
                    if str(parent) not in ("", "."):
                        label = str(parent)
                except ValueError:
                    label = str(item.path.parent)
            else:
                label = str(item.path.parent)
            buckets[label].append(item)
        groups = []
        for label in sorted(buckets, key=name_sort_key):
            chosen = _sort_name(buckets[label])
            groups.append(Group(label, chosen, set()))
        return groups

    @staticmethod
    def group_by_extension(files: list[FileRecord]) -> list[Group]:
        buckets: dict[str, list[FileRecord]] = defaultdict(list)
        for item in files:
            buckets[item.ext or "无扩展名"].append(item)
        groups = []
        for key in sorted(buckets, key=name_sort_key):
            label = "扩展名 无扩展名" if key == "无扩展名" else f"扩展名 .{key}"
            groups.append(Group(label, _sort_name(buckets[key]), set()))
        return groups

    @staticmethod
    def group_by_type(files: list[FileRecord], custom: list[tuple[str, str]], with_year: bool = False) -> list[Group]:
        mapping = type_map(custom)
        buckets: dict[str, list[FileRecord]] = defaultdict(list)
        for item in files:
            if not item.ext:
                category = "无扩展名"
            else:
                category = mapping.get(item.ext, "未归类")
            if with_year:
                year = datetime.fromtimestamp(item.mtime).year if item.mtime else 0
                key = f"{category}/{year or '未知年份'}"
            else:
                key = category
            buckets[key].append(item)
        order = [name for name, _extensions in BUILTIN_TYPES]
        for _ext, category in custom:
            clean = normalize_category(category)
            if clean and clean not in order:
                order.append(clean)
        order.extend(["未归类", "无扩展名"])
        rank = {name: index for index, name in enumerate(order)}

        def sort_key(name: str):
            head = name.split("/", 1)[0]
            return (rank.get(head, 1000), name_sort_key(name))

        groups = []
        for key in sorted(buckets, key=sort_key):
            groups.append(Group(f"类型 {key}", _sort_name(buckets[key]), set()))
        return groups

    @staticmethod
    def group_by_basename(files: list[FileRecord], settings: AppSettings | None = None) -> list[Group]:
        settings = settings or AppSettings()
        buckets: dict[str, list[FileRecord]] = defaultdict(list)
        for item in files:
            buckets[clean_stem(item.path.stem, settings.clean_copies, settings.clean_tags)].append(item)
        groups = []
        for key in sorted(buckets, key=name_sort_key):
            chosen = buckets[key]
            if len(chosen) < 2:
                continue
            chosen = sorted(chosen, key=lambda item: keep_sort_key(item, settings))
            refs = {item.id for item in chosen if is_reference(item.path, settings.reference_paths)}
            groups.append(Group(f"重复 · {key}", chosen, refs or {chosen[0].id}))
        return groups

    @staticmethod
    def group_by_fullname(files: list[FileRecord]) -> list[Group]:
        buckets: dict[str, list[FileRecord]] = defaultdict(list)
        for item in files:
            buckets[item.name].append(item)
        groups = []
        for key in sorted(buckets, key=name_sort_key):
            chosen = sorted(buckets[key], key=lambda item: name_sort_key(str(item.path)))
            if len(chosen) < 2:
                continue
            groups.append(Group(f"同名 · {key}", chosen, {chosen[0].id}))
        return groups

    @staticmethod
    def group_by_hash(files: list[FileRecord], cancel: threading.Event, progress, settings: AppSettings | None = None) -> list[Group] | None:
        settings = settings or AppSettings()
        by_size: dict[int, list[FileRecord]] = defaultdict(list)
        for item in files:
            by_size[item.size].append(item)
        need = [item for bucket in by_size.values() if len(bucket) > 1 for item in bucket]
        progress(0, len(need))
        found: dict[tuple[str, int], list[FileRecord]] = defaultdict(list)
        samples: dict[str, str] = {}
        for index, item in enumerate(need, start=1):
            if cancel.is_set():
                return None
            digest = file_sample_hash(item.path, cancel)
            progress(index, max(len(need), 1))
            if digest:
                samples[item.id] = digest
        candidates: list[FileRecord] = []
        buckets: dict[tuple[str, int], list[FileRecord]] = defaultdict(list)
        for item in need:
            digest = samples.get(item.id)
            if digest:
                buckets[(digest, item.size)].append(item)
        for bucket in buckets.values():
            if len(bucket) > 1:
                if all(item.size <= 65536 for item in bucket):
                    for item in bucket:
                        found[(samples[item.id], item.size)].append(item)
                    continue
                candidates.extend(bucket)
        for index, item in enumerate(candidates, start=1):
            if cancel.is_set():
                return None
            digest = file_hash(item.path, cancel)
            progress(index, max(len(candidates), 1))
            if digest:
                found[(digest, item.size)].append(item)
        groups = []
        for (_digest, size), chosen in found.items():
            if len(chosen) < 2:
                continue
            chosen = sorted(
                chosen,
                key=lambda item: (
                    0 if is_reference(item.path, settings.reference_paths) else 1,
                    len(item.name),
                    item.mtime,
                    name_sort_key(str(item.path)),
                ),
            )
            refs = {item.id for item in chosen if is_reference(item.path, settings.reference_paths)}
            groups.append(Group(f"内容相同 · {format_size(size)}", chosen, refs or {chosen[0].id}))
        groups.sort(key=lambda group: name_sort_key(group.label))
        return groups

    @staticmethod
    def group_non_overlapping(files: list[FileRecord], settings: AppSettings | None = None) -> list[Group]:
        settings = settings or AppSettings()
        buckets: dict[str, list[FileRecord]] = defaultdict(list)
        for item in _sort_name(files):
            buckets[clean_stem(item.path.stem, settings.clean_copies, settings.clean_tags)].append(item)
        if not buckets:
            return []
        width = max(len(items) for items in buckets.values())
        columns: list[list[FileRecord]] = [[] for _ in range(width)]
        for stem in sorted(buckets, key=name_sort_key):
            for index, item in enumerate(buckets[stem]):
                columns[index].append(item)
        return [Group(f"第 {index + 1} 组", column, set()) for index, column in enumerate(columns) if column]

    @staticmethod
    def group_empty(files: list[FileRecord]) -> list[Group]:
        chosen = _sort_name([item for item in files if item.size == 0])
        if not chosen:
            return []
        return [Group("空文件", chosen, set())]

    @staticmethod
    def group_large(files: list[FileRecord], min_bytes: int) -> list[Group]:
        chosen = sorted((item for item in files if item.size >= min_bytes), key=lambda item: (-item.size, name_sort_key(str(item.path))))
        if not chosen:
            return []
        return [Group(f"大文件 · 不少于 {format_size(min_bytes)}", chosen, {item.id for item in chosen})]

    @staticmethod
    def delete_empty_dirs(root: Path) -> tuple[list[Path], list[str]]:
        removed: list[Path] = []
        errors: list[str] = []
        root_resolved = root.resolve()
        for dirpath, _dirnames, _filenames in os.walk(root, topdown=False, followlinks=False):
            folder = Path(dirpath)
            try:
                if folder.resolve() == root_resolved or folder.is_symlink():
                    continue
                if any(folder.iterdir()):
                    continue
                folder.rmdir()
                removed.append(folder)
            except OSError as exc:
                errors.append(f"{folder}: {exc}")
        return removed, errors

    @staticmethod
    def delete_emptied_dirs(root: Path, sources: list[Path], keep: list[Path] | None = None) -> tuple[list[Path], list[str]]:
        """删掉移走文件后变空的文件夹。不删除根目录，也不删除仍要用来放文件的目录。"""
        removed: list[Path] = []
        errors: list[str] = []
        try:
            root_resolved = root.resolve()
        except OSError as exc:
            return removed, [str(exc)]
        protected = {root_resolved}
        for folder in keep or []:
            try:
                protected.add(folder.resolve())
            except OSError:
                continue
        pending = sorted({item.parent for item in sources}, key=lambda item: len(item.parts), reverse=True)
        seen: set[Path] = set()
        for start in pending:
            folder = start
            while folder != folder.parent:
                try:
                    resolved = folder.resolve()
                except OSError:
                    break
                if resolved in seen or resolved in protected:
                    break
                try:
                    resolved.relative_to(root_resolved)
                except ValueError:
                    break
                seen.add(resolved)
                if folder.is_symlink() or not folder.is_dir():
                    break
                try:
                    if any(folder.iterdir()):
                        break
                    folder.rmdir()
                    removed.append(folder)
                except OSError as exc:
                    errors.append(f"{folder}: {exc}")
                    break
                folder = folder.parent
        return removed, errors

