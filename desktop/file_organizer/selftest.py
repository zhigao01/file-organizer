from __future__ import annotations

"""不打开窗口的逻辑检查。"""

import shutil
import threading
from datetime import datetime
from pathlib import Path

from .catalog import normalize_category, normalize_ext
from .engine import FileOrganizer
from .files import record_from_path, sanitize_folder_name, unique_path
from .rename import planned_name, reserve_filename
from .rules import clean_stem

def run_self_test() -> int:
    import tempfile
    failures: list[str] = []

    def check(condition: bool, message: str) -> None:
        if not condition:
            failures.append(message)

    check(sanitize_folder_name('扩展名: .pdf') == "扩展名 .pdf", "sanitize colon")
    check(sanitize_folder_name("CON") == "_CON", "sanitize reserved")
    check(sanitize_folder_name("  ") == "未命名", "sanitize blank")
    check(sanitize_folder_name("文件夹.") == "文件夹", "sanitize trailing dot")

    with tempfile.TemporaryDirectory() as tmp:
        root = Path(tmp)
        (root / "小说").mkdir()
        (root / "资料").mkdir()
        (root / "空").mkdir()
        (root / "空" / "更空").mkdir()
        epub = root / "小说" / "三体.epub"
        mobi = root / "小说" / "三体.mobi"
        txt = root / "小说" / "三体.txt"
        copy = root / "小说" / "三体 - 副本.epub"
        other = root / "资料" / "活着.epub"
        (root / "下载").mkdir()
        same_a = root / "资料" / "备忘.txt"
        same_b = root / "下载" / "备忘.txt"
        epub.write_bytes(b"same-body")
        copy.write_bytes(b"same-body")
        mobi.write_bytes(b"mobi-smaller")
        txt.write_bytes(b"txt")
        other.write_bytes(b"unique-book")
        same_a.write_text("memo", encoding="utf-8")
        same_b.write_bytes(b"memo")
        records, errors, cancelled = FileOrganizer.scan(root, False, threading.Event(), lambda _n: None)
        check(not cancelled and not errors, "scan errors")
        names = {item.name for item in records}
        check(len(records) == 7, "scan count")
        check(names == {"三体.epub", "三体.mobi", "三体.txt", "三体 - 副本.epub", "活着.epub", "备忘.txt"}, "scan names")
        base_groups = FileOrganizer.group_by_basename(records)
        base_map = {group.label: group for group in base_groups}
        check("重复 · 三体" in base_map and "重复 · 活着" not in base_map, "basename groups")
        kept = next(item for item in base_map["重复 · 三体"].files if item.id in base_map["重复 · 三体"].keep_ids)
        check(kept.name == "三体.epub", "ebook priority keeps epub")
        full_groups = FileOrganizer.group_by_fullname(records)
        check(len(full_groups) == 1 and full_groups[0].label == "同名 · 备忘.txt", "fullname group")
        hashed = FileOrganizer.group_by_hash(records, threading.Event(), lambda _d, _t: None)
        check(hashed is not None and any(len(group.files) == 2 and {item.name for item in group.files} == {"三体.epub", "三体 - 副本.epub"} for group in hashed), "hash group")
        memo_hash = FileOrganizer.group_by_hash(
            [item for item in records if item.name == "备忘.txt"], threading.Event(), lambda _d, _t: None
        )
        check(memo_hash is not None and len(memo_hash) == 1, "same content different paths")
        split = FileOrganizer.group_non_overlapping([item for item in records if item.path.stem == "三体"])
        check(len(split) == 3 and all(len(group.files) == 1 for group in split), "non overlapping")
        check(FileOrganizer.group_non_overlapping([]) == [], "empty split")
        typed = FileOrganizer.group_by_type(records, [])
        labels = {group.label for group in typed}
        check("类型 电子书" in labels and "类型 文档" in labels, "builtin types")
        ebook = next(group for group in typed if group.label == "类型 电子书")
        docs = next(group for group in typed if group.label == "类型 文档")
        check({item.ext for item in ebook.files} <= {"epub", "mobi"}, "ebooks stay together")
        check({item.ext for item in docs.files} == {"txt"}, "txt is a document")
        overridden = FileOrganizer.group_by_type(records, [("txt", "电子书")])
        moved = next(group for group in overridden if group.label == "类型 电子书")
        check(any(item.ext == "txt" for item in moved.files), "custom type overrides builtin")
        check(all(group.label != "类型 文档" for group in overridden), "txt left documents")
        check(normalize_ext(".MP3") == "mp3" and normalize_ext("c++") == "c++", "normalize ext")
        check(normalize_ext("../x") == "" and normalize_category("未归类") == "", "reject bad type")
        check(clean_stem("报告 - 副本", True, False) == "报告", "clean copy")
        check(clean_stem("报告 (1)", True, False) == "报告", "clean number")
        check(clean_stem("三体【精校】", False, True) == "三体", "clean tag")
        check(planned_name("报告.txt", "txt", "prefix", "", "", "旧-", 1, False) == "旧-报告.txt", "rename prefix")
        check(planned_name("第01章.txt", "txt", "regex", r"第(\d+)章", r"Chapter \1", "", 1, False) == "Chapter 01.txt", "rename regex")
        check(planned_name("第01章.txt", "txt", "regex", "(", "", "", 1, False) == "第01章.txt", "bad regex kept")
        stamp = 1_700_000_000
        dated = datetime.fromtimestamp(stamp).strftime("%Y-%m-%d")
        check(planned_name("报告.txt", "txt", "date", "", "", "", 1, False, stamp) == f"{dated} 报告.txt", "rename date")
        check(planned_name("报告.txt", "txt", "prefix", "", "", "{year}-", 1, False, stamp) == f"{datetime.fromtimestamp(stamp).strftime('%Y')}-报告.txt", "rename year token")
        stable_a = planned_name("报告.txt", "txt", "date", "", "", "", 1, False, 0)
        stable_b = planned_name("报告.txt", "txt", "date", "", "", "", 1, False, 0)
        check(stable_a == stable_b and stable_a.endswith("报告.txt"), "date without mtime stays put")
        occupied = {"小说\n三体.epub"}
        check(reserve_filename("小说", "三体.epub", occupied) == "三体 (1).epub", "reserve existing name")
        (root / "node_modules").mkdir()
        (root / "node_modules" / "skip.txt").write_text("skip", encoding="utf-8")
        (root / "小说" / "空白.txt").write_bytes(b"")
        filtered, filter_errors, filter_cancelled = FileOrganizer.scan(
            root, False, threading.Event(), lambda _n: None, ["node_modules"], 1
        )
        check(not filter_cancelled and not filter_errors, "filtered scan")
        check(all("node_modules" not in str(item.path) for item in filtered), "exclude dir")
        check(all(item.size >= 1 for item in filtered), "min bytes")
        (root / "Thumbs.db").write_bytes(b"junk")
        skipped, _skip_errors, skip_cancelled = FileOrganizer.scan(root, False, threading.Event(), lambda _n: None, None, 0, ["Thumbs.db"])
        check(not skip_cancelled and all(item.name != "Thumbs.db" for item in skipped), "ignore junk name")
        check(FileOrganizer.group_empty([record_from_path(root / "小说" / "空白.txt")])[0].label == "空文件", "empty file group")
        empty_groups = FileOrganizer.group_empty([])
        check(empty_groups == [], "no empty")
        removed, _errs = FileOrganizer.delete_empty_dirs(root)
        check(not (root / "空").exists() and (root / "小说").exists(), "empty dirs removed")
        check(any(path.name == "更空" for path in removed), "nested empty removed")
        target = unique_path(root / "小说" / "三体.epub")
        check(target.name == "三体 (1).epub", "unique path")
        src = root / "资料" / "活着.epub"
        dest_dir = root / "归档"
        dest = dest_dir / src.name
        missing: list[Path] = []
        parent = dest.parent
        while not parent.exists():
            missing.append(parent)
            parent = parent.parent
        dest.parent.mkdir(parents=True, exist_ok=True)
        shutil.move(str(src), str(dest))
        check(dest.is_file() and not src.exists(), "move")
        src.parent.mkdir(parents=True, exist_ok=True)
        shutil.move(str(dest), str(src))
        for folder in sorted(missing, key=lambda item: len(item.parts), reverse=True):
            if folder.exists() and not any(folder.iterdir()):
                folder.rmdir()
        check(src.is_file() and not dest_dir.exists(), "undo move")
        nest = root / "待清空" / "里"
        nest.mkdir(parents=True)
        (nest / "a.txt").write_text("a", encoding="utf-8")
        kept = root / "小说"
        shutil.move(str(nest / "a.txt"), str(kept / "a.txt"))
        gone, gone_errors = FileOrganizer.delete_emptied_dirs(root, [nest / "a.txt"], [kept])
        check(not gone_errors and not nest.exists() and not (root / "待清空").exists(), "emptied dirs removed")
        check((kept / "a.txt").is_file() and any(path.name == "里" for path in gone), "moved file kept")

    if failures:
        print("SELF-TEST FAILED")
        for item in failures:
            print(" -", item)
        return 1
    print("SELF-TEST OK")
    return 0

