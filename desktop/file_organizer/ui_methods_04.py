"""FileOrganizerUI 的一部分方法。由 ui.py 在导入时装到类上。"""

def render(self) -> None:
    anchor = self.tree.yview()
    children = self.tree.get_children()
    if children:
        self.tree.delete(*children)
    self.row_meta = {}
    serial = 0
    shown = 0
    truncated = False
    for group in self.view_groups():
        if shown >= DISPLAY_LIMIT:
            truncated = True
            break
        files = self.sort_files(group.files)
        total = len(files)
        if not files:
            continue
        room = DISPLAY_LIMIT - shown
        clipped = len(files) > room
        if clipped:
            files = files[:room]
            truncated = True
        parent = ""
        if group.label:
            serial += 1
            gid = f"g{serial}"
            marks = [item.id in self.checked for item in files]
            if all(marks):
                mark = "✔"
            elif any(marks):
                mark = "✘"
            else:
                mark = "☐"
            count_label = f"{len(files)}/{total} 个" if clipped else f"{total} 个"
            self.tree.insert("", "end", iid=gid, values=(mark, group.label, "", count_label, "", ""), tags=("group",), open=True)
            self.row_meta[gid] = ("group", [item.id for item in files])
            parent = gid
        for item in files:
            serial += 1
            iid = f"f{serial}"
            mark = "☑" if item.id in self.checked else "☐"
            tags = ("keeper",) if item.id in group.keep_ids else ()
            ext = f".{item.ext}" if item.ext else "无"
            self.tree.insert(
                parent,
                "end",
                iid=iid,
                values=(mark, item.name, ext, format_size(item.size), format_mtime(item.mtime), str(item.path)),
                tags=tags,
            )
            self.row_meta[iid] = ("file", item.id)
            shown += 1
    self._update_counts(truncated, shown)
    self.refresh_ext_bar()
    if anchor:
        try:
            self.tree.yview_moveto(anchor[0])
        except tk.TclError:
            pass

def _update_counts(self, truncated: bool = False, shown: int = 0) -> None:
    visible = []
    for kind, data in self.row_meta.values():
        if kind == "file":
            record = self.by_id.get(data)
            if record:
                visible.append(record)
    selected = [item for item in visible if item.id in self.checked]
    folder = str(self.root_path) if self.root_path else "未打开文件夹"
    if len(folder) > 72:
        folder = "…" + folder[-71:]
    extra = f" · 只显示前 {shown} 个，分类仍处理全部" if truncated else ""
    self.count_var.set(f"已选 {len(selected)}/{len(visible)} · {format_size(sum(item.size for item in selected))} · {folder}{extra}")

def sync_marks(self) -> None:
    for iid, meta in self.row_meta.items():
        kind, data = meta
        if kind == "file":
            self.tree.set(iid, "status", "☑" if data in self.checked else "☐")
        else:
            ids = data
            marks = [item in self.checked for item in ids]
            if marks and all(marks):
                mark = "✔"
            elif any(marks):
                mark = "✘"
            else:
                mark = "☐"
            self.tree.set(iid, "status", mark)
    self._update_counts()

def on_click(self, event) -> None:
    if self.tree.identify_region(event.y) not in {"cell", "tree"}:
        return
    row = self.tree.identify_row(event.y)
    if not row or self.tree.identify_column(event.x) != "#1":
        return
    meta = self.row_meta.get(row)
    if not meta:
        return
    kind, data = meta
    if kind == "group":
        self._toggle_ids(data)
    else:
        self._toggle_ids([data])

def _toggle_ids(self, ids: list[str]) -> None:
    if ids and all(item in self.checked for item in ids):
        for item in ids:
            self.checked.discard(item)
    else:
        self.checked.update(ids)
    if self.checked_only:
        self.render()
    else:
        self.sync_marks()

def visible_file_ids(self) -> list[str]:
    return [data for kind, data in self.row_meta.values() if kind == "file"]

def select_all(self) -> None:
    ids = self.visible_file_ids()
    if not ids:
        self.status("没有可选择的文件。")
        return
    self._toggle_ids(ids)

def clear_selection(self) -> None:
    for item in self.visible_file_ids():
        self.checked.discard(item)
    if self.checked_only:
        self.render()
    else:
        self.sync_marks()

def invert_selection(self) -> None:
    for item in self.visible_file_ids():
        if item in self.checked:
            self.checked.discard(item)
        else:
            self.checked.add(item)
    if self.checked_only:
        self.render()
    else:
        self.sync_marks()

def on_open(self, event) -> None:
    row = self.tree.identify_row(event.y)
    meta = self.row_meta.get(row) if row else None
    if meta and meta[0] == "file":
        record = self.by_id.get(meta[1])
        if record:
            self._open_record(record)

def on_context(self, event) -> None:
    row = self.tree.identify_row(event.y)
    if not row:
        return
    self.context_row = row
    self.tree.selection_set(row)
    is_file = self.row_meta.get(row, ("",))[0] == "file"
    state = "normal" if is_file else "disabled"
    for index in (0, 1, 2):
        self.menu.entryconfig(index, state=state)
    self.menu.tk_popup(event.x_root, event.y_root)

def _context_record(self) -> FileRecord | None:
    meta = self.row_meta.get(self.context_row)
    if not meta or meta[0] != "file":
        return None
    return self.by_id.get(meta[1])

def open_context(self) -> None:
    record = self._context_record()
    if record:
        self._open_record(record)

def reveal_context(self) -> None:
    record = self._context_record()
    if record:
        try:
            reveal_in_folder(record.path)
        except Exception as exc:
            messagebox.showerror("打开所在文件夹", str(exc))

def copy_context(self) -> None:
    record = self._context_record()
    if not record:
        return
    self.root.clipboard_clear()
    self.root.clipboard_append(str(record.path))
    self.status("已复制路径。")

def _check_context(self, on: bool) -> None:
    meta = self.row_meta.get(self.context_row)
    if not meta:
        return
    ids = meta[1] if meta[0] == "group" else [meta[1]]
    if on:
        self.checked.update(ids)
    else:
        for item in ids:
            self.checked.discard(item)
    self.sync_marks()

def _open_record(self, record: FileRecord) -> None:
    try:
        open_with_system(record.path)
    except Exception as exc:
        messagebox.showerror("打开文件", f"{record.name}\n{exc}")

def browse_folder(self) -> None:
    chosen = filedialog.askdirectory()
    if not chosen:
        return
    self.open_folder(Path(chosen))

def refresh(self) -> None:
    if self.root_path is None:
        self.status("请先打开一个文件夹。")
        return
    if not self.require_idle():
        return
    self.open_folder(self.root_path)

def open_folder(self, path: Path) -> None:
    self.root_path = path
    self.settings.last_folder = str(path)
    self._persist_settings()
    self.root.title(f"文件整理器 — {path.name}")
    self.job += 1
    job = self.job
    self.cancel_event.set()
    self.cancel_event = threading.Event()
    event = self.cancel_event
    include_hidden = bool(self.hidden_var.get())
    self.set_busy(True)
    self.status(f"正在读取 {path} …")

    def work() -> None:
        records, errors, cancelled = FileOrganizer.scan(
            path, include_hidden, event, lambda count: self.queue.put(("scan_progress", job, count)),
            self.settings.exclude_dirs, self.settings.min_bytes, self.settings.ignore_names,
        )
        self.queue.put(("scanned", job, records, errors, cancelled))

    threading.Thread(target=work, daemon=True).start()

def show_dirs(self) -> None:
    self.view = "dirs"
    self.groups = None
    self.checked.clear()
    self.checked_only = False
    self.status("按所在文件夹浏览。")
    self.render()

def show_flat(self) -> None:
    self.view = "flat"
    self.groups = None
    self.checked_only = False
    self.status("已平铺当前文件。")
    self.render()

def toggle_checked_only(self) -> None:
    self.checked_only = not self.checked_only
    if self.checked_only:
        count = sum(1 for item in self.records if item.id in self.checked)
        self.status(
            f"只显示已勾选的 {count} 个文件。再点「只看勾选」可看全部。"
            if count
            else "没有已勾选的文件。再点「只看勾选」可看全部。"
        )
    else:
        self.status("已显示全部文件。")
    self.render()

def _scope_text(self, chosen: list[FileRecord], visible_count: int) -> str:
    if chosen and len(chosen) != visible_count and any(item.id in self.checked for item in chosen):
        return f"已勾选的 {len(chosen)} 个文件"
    return f"当前列表的 {len(chosen)} 个文件"

