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
        visible_files = files[:room]
        if len(files) > room:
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
            count_label = f"{len(visible_files)}/{total} 个" if len(files) > room else f"{total} 个"
            self.tree.insert("", "end", iid=gid, values=(mark, group.label, "", count_label, "", ""), tags=("group",), open=True)
            self.row_meta[gid] = ("group", [item.id for item in files])
            parent = gid
        for item in visible_files:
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
    if self.tree.identify_region(event.x, event.y) not in {"cell", "tree"}:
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
    self.checked.update(ids)
    if self.checked_only:
        self.render()
    else:
        self.sync_marks()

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
    initial = str(self.root_path) if self.root_path else str(Path.home())
    chosen = self.choose_directory("选择文件夹", initial, multiple=True)
    if not chosen:
        return
    self.open_folders([Path(item) for item in chosen])

def choose_directory(self, title: str, initial: str | None = None, multiple: bool = False) -> str | list[str]:
    """自己画的目录窗口。Tk 自带对话框的路径下拉一点就消失。"""
    start = Path(initial).expanduser() if initial else Path.home()
    if not start.is_dir():
        start = Path.home()
    chosen: dict[str, list[str]] = {"paths": []}
    filling = {"on": False}
    win = tk.Toplevel(self.root)
    win.title(title)
    win.transient(self.root)
    win.geometry("720x480")
    win.minsize(520, 360)
    current = tk.StringVar(value=str(start))
    head = ttk.Frame(win, padding=(12, 12, 12, 6))
    head.pack(fill="x")
    ttk.Label(head, text="当前文件夹").pack(anchor="w")
    entry = ttk.Entry(head, textvariable=current)
    entry.pack(fill="x", pady=(4, 0))
    ttk.Label(head, text="左边点上级会跳过去。右边按住 Ctrl 或 Shift 可多选，再点「打开选中」。双击仍是进入。" if multiple else "左边点上级会跳过去，右边双击文件夹会进入。列表会留在窗口里。", style="Muted.TLabel").pack(anchor="w", pady=(6, 0))
    body = ttk.Frame(win, padding=(12, 0, 12, 0))
    body.pack(fill="both", expand=True)
    body.columnconfigure(0, weight=2)
    body.columnconfigure(1, weight=3)
    body.rowconfigure(1, weight=1)
    ttk.Label(body, text="上级位置").grid(row=0, column=0, sticky="w")
    ttk.Label(body, text="里面的文件夹").grid(row=0, column=1, sticky="w", padx=(8, 0))
    font = (self.font_name, 11) if self.font_name else None
    left = ttk.Frame(body)
    right = ttk.Frame(body)
    left.grid(row=1, column=0, sticky="nsew", pady=(4, 0))
    right.grid(row=1, column=1, sticky="nsew", padx=(8, 0), pady=(4, 0))
    parents = tk.Listbox(left, activestyle="none", exportselection=False, font=font)
    children = tk.Listbox(right, activestyle="none", exportselection=False, font=font, selectmode="extended" if multiple else "browse")
    for box in (parents, children):
        box.configure(
            bg="#fbf8f3",
            fg="#221e1a",
            selectbackground="#1f5c40",
            selectforeground="#fbf8f3",
            relief="flat",
            highlightthickness=1,
            highlightbackground="#e4ddd0",
        )
    parent_scroll = ttk.Scrollbar(left, orient="vertical", command=parents.yview)
    child_scroll = ttk.Scrollbar(right, orient="vertical", command=children.yview)
    parents.configure(yscrollcommand=parent_scroll.set)
    children.configure(yscrollcommand=child_scroll.set)
    parents.pack(side="left", fill="both", expand=True)
    parent_scroll.pack(side="right", fill="y")
    children.pack(side="left", fill="both", expand=True)
    child_scroll.pack(side="right", fill="y")

    def fill(path: Path) -> None:
        path = path.expanduser()
        if not path.is_dir():
            return
        filling["on"] = True
        current.set(str(path))
        parents.delete(0, "end")
        chain = list(reversed(list(path.parents)))
        chain.append(path)
        for item in chain:
            parents.insert("end", str(item))
        parents.see("end")
        parents.selection_clear(0, "end")
        parents.selection_set("end")
        children.delete(0, "end")
        try:
            names = sorted((item.name for item in path.iterdir() if item.is_dir()), key=str.casefold)
        except OSError:
            names = []
        for name in names:
            children.insert("end", name or str(path))
        filling["on"] = False

    def jump_parent(_event=None) -> None:
        if filling["on"]:
            return
        selected = parents.curselection()
        if not selected:
            return
        path = Path(parents.get(selected[0]))
        if path == Path(current.get()):
            return
        fill(path)

    def enter_child(_event=None) -> None:
        if _event is not None:
            index = children.nearest(_event.y)
        else:
            selected = children.curselection()
            index = selected[0] if selected else -1
        if index < 0:
            return
        fill(Path(current.get()) / children.get(index))

    def accept() -> None:
        path = Path(current.get()).expanduser()
        if not path.is_dir():
            return
        chosen["paths"] = [str(path)]
        win.destroy()

    def accept_selected() -> None:
        indexes = list(children.curselection())
        if not indexes:
            return
        base = Path(current.get()).expanduser()
        paths = []
        for index in indexes:
            folder = base / children.get(index)
            if folder.is_dir():
                paths.append(str(folder))
        if not paths:
            return
        chosen["paths"] = paths
        win.destroy()

    parents.bind("<<ListboxSelect>>", jump_parent)
    children.bind("<Double-Button-1>", enter_child)
    entry.bind("<Return>", lambda _event: fill(Path(current.get())))
    win.bind("<Escape>", lambda _event: win.destroy())
    buttons = ttk.Frame(win, padding=(12, 10, 12, 12))
    buttons.pack(fill="x")
    ttk.Button(buttons, text="上级", command=lambda: fill(Path(current.get()).parent)).pack(side="left")
    ttk.Button(buttons, text="取消", command=win.destroy).pack(side="right")
    ttk.Button(buttons, text="选择此文件夹", style="Primary.TButton", command=accept).pack(side="right", padx=(0, 8))
    if multiple:
        ttk.Button(buttons, text="打开选中", style="Primary.TButton", command=accept_selected).pack(side="right", padx=(0, 8))
    fill(start)
    win.grab_set()
    win.focus_set()
    entry.focus_set()
    entry.selection_range(0, "end")
    self.root.wait_window(win)
    if multiple:
        return chosen["paths"]
    return chosen["paths"][0] if chosen["paths"] else ""

def refresh(self) -> None:
    folders = self.roots or ([self.root_path] if self.root_path else [])
    if not folders:
        self.status("请先打开一个文件夹。")
        return
    if not self.require_idle():
        return
    self.open_folders(folders)

def open_folder(self, path: Path) -> None:
    self.open_folders([path])

def open_folders(self, paths: list[Path]) -> None:
    folders: list[Path] = []
    seen: set[Path] = set()
    for path in paths:
        try:
            resolved = path.expanduser().resolve()
        except OSError:
            continue
        if resolved.is_dir() and resolved not in seen:
            seen.add(resolved)
            folders.append(resolved)
    if not folders:
        self.status("没有可打开的文件夹。")
        return
    self.roots = folders
    if len(folders) == 1:
        self.root_path = folders[0]
        title = folders[0].name
        label = str(folders[0])
    else:
        try:
            self.root_path = Path(os.path.commonpath([str(item) for item in folders]))
        except ValueError:
            self.root_path = folders[0]
        title = f"{len(folders)} 个文件夹"
        label = "、".join(item.name for item in folders[:4])
        if len(folders) > 4:
            label += f" 等 {len(folders)} 个"
    self.settings.last_folder = str(folders[0])
    self._persist_settings()
    self.root.title(f"文件整理器 — {title}")
    self.job += 1
    job = self.job
    self.cancel_event.set()
    self.cancel_event = threading.Event()
    event = self.cancel_event
    include_hidden = bool(self.hidden_var.get())
    self.set_busy(True)
    self.status(f"正在读取 {label} …")

    def work() -> None:
        records: list[FileRecord] = []
        errors: list[str] = []
        cancelled = False
        seen_files: set[str] = set()
        for folder in folders:
            if event.is_set():
                cancelled = True
                break
            found, errs, cancelled = FileOrganizer.scan(
                folder, include_hidden, event, lambda count: self.queue.put(("scan_progress", job, count)),
                self.settings.exclude_dirs, self.settings.min_bytes, self.settings.ignore_names,
            )
            errors.extend(errs)
            for record in found:
                key = str(record.path)
                if key in seen_files:
                    continue
                seen_files.add(key)
                records.append(record)
            if cancelled:
                break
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

