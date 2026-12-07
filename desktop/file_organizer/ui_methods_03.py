"""FileOrganizerUI 的一部分方法。由 ui.py 在导入时装到类上。"""

def _build_menu(self) -> None:
    top = tk.Menu(self.root, tearoff=0)
    file_menu = tk.Menu(top, tearoff=0)
    file_menu.add_command(label="打开文件夹", command=self.browse_folder, accelerator="Ctrl+O")
    file_menu.add_command(label="刷新", command=self.refresh, accelerator="F5")
    file_menu.add_separator()
    file_menu.add_command(label="设置…", command=self.open_settings)
    file_menu.add_command(label="退出", command=self.on_quit)
    edit_menu = tk.Menu(top, tearoff=0)
    edit_menu.add_command(label="全选", command=self.select_all, accelerator="Ctrl+A")
    edit_menu.add_command(label="反选", command=self.invert_selection)
    edit_menu.add_command(label="取消选择", command=self.clear_selection)
    edit_menu.add_separator()
    edit_menu.add_command(label="移动到…", command=self.move_selected)
    edit_menu.add_command(label="删除", command=self.delete_selected, accelerator="Delete")
    edit_menu.add_command(label="删除空文件夹", command=self.delete_empty)
    edit_menu.add_command(label="撤销上次移动", command=self.undo, accelerator="Ctrl+Z")
    sort_menu = tk.Menu(top, tearoff=0)
    sort_menu.add_command(label="按名称", command=lambda: self.set_sort("name"))
    sort_menu.add_command(label="按大小", command=lambda: self.set_sort("size"))
    sort_menu.add_command(label="按时间", command=lambda: self.set_sort("mtime"))
    sort_menu.add_command(label="按路径", command=lambda: self.set_sort("path"))
    group_menu = tk.Menu(top, tearoff=0)
    group_menu.add_command(label="按扩展名", command=self.classify_extension)
    group_menu.add_command(label="按类型", command=self.classify_type)
    group_menu.add_command(label="按基本名", command=self.classify_basename)
    group_menu.add_command(label="按全名", command=self.classify_fullname)
    group_menu.add_command(label="按内容哈希", command=self.classify_hash)
    group_menu.add_command(label="按非重复拆分", command=self.classify_split)
    group_menu.add_separator()
    group_menu.add_command(label="保存分类结果", command=self.save_groups)
    group_menu.add_command(label="恢复目录视图", command=self.show_dirs)
    help_menu = tk.Menu(top, tearoff=0)
    help_menu.add_command(label="使用说明", command=self.show_help)
    help_menu.add_command(label="关于", command=self.show_about)
    top.add_cascade(label="文件", menu=file_menu)
    top.add_cascade(label="编辑", menu=edit_menu)
    top.add_cascade(label="排序", menu=sort_menu)
    top.add_cascade(label="分类", menu=group_menu)
    top.add_cascade(label="帮助", menu=help_menu)
    self.root.config(menu=top)

def _bind_keys(self) -> None:
    self.root.bind("<Control-o>", lambda _e: self.browse_folder())
    self.root.bind("<Control-O>", lambda _e: self.browse_folder())
    self.root.bind("<F5>", lambda _e: self.refresh())
    self.root.bind("<Delete>", self._delete_key)
    self.root.bind("<Control-a>", self._select_all_key)
    self.root.bind("<Control-A>", self._select_all_key)
    self.root.bind("<Control-z>", lambda _e: self.undo())
    self.root.bind("<Control-Z>", lambda _e: self.undo())
    self.root.bind("<Control-f>", self._focus_search)
    self.root.bind("<Control-F>", self._focus_search)
    self.root.bind("<Escape>", lambda _e: self.cancel_work())
    self.root.bind("<Control-comma>", lambda _e: self.open_settings())

def _typing(self) -> bool:
    widget = self.root.focus_get()
    return isinstance(widget, (tk.Entry, ttk.Entry))

def _delete_key(self, _event=None):
    if self._typing():
        return
    self.delete_selected()
    return "break"

def _select_all_key(self, _event=None):
    if self._typing():
        return
    self.select_all()
    return "break"

def _focus_search(self, _event=None):
    self.search.focus_set()
    self.search.select_range(0, "end")
    return "break"

def on_quit(self) -> None:
    self.cancel_event.set()
    self.root.destroy()

def set_busy(self, busy: bool) -> None:
    self.busy = busy
    if busy:
        self.cancel_button.state(["!disabled"])
    else:
        self.cancel_button.state(["disabled"])

def require_idle(self) -> bool:
    if self.busy:
        self.status_var.set("请等待当前操作结束，或按 Esc 取消。")
        return False
    return True

def cancel_work(self) -> None:
    if not self.busy:
        return
    self.cancel_event.set()
    self.job += 1
    self.set_busy(False)
    self.set_progress(0, 0)
    self.status_var.set("已取消。")

def set_progress(self, done: int, total: int) -> None:
    self.progress["maximum"] = max(total, 1)
    self.progress["value"] = done if total else 0

def status(self, text: str) -> None:
    self.status_var.set(text)

def refresh_headings(self) -> None:
    labels = {"name": "名称", "ext": "扩展名", "size": "大小", "mtime": "修改时间", "path": "路径"}
    for key, label in labels.items():
        mark = ""
        if self.sort_key == key:
            mark = " ↓" if self.sort_desc else " ↑"
        self.tree.heading(key, text=label + mark)

def set_sort(self, key: str) -> None:
    if self.sort_key == key:
        self.sort_desc = not self.sort_desc
    else:
        self.sort_key = key
        self.sort_desc = key in {"size", "mtime"}
    self.refresh_headings()
    self.render()

def sort_files(self, files: list[FileRecord]) -> list[FileRecord]:
    key = self.sort_key
    if key == "size":
        ordered = sorted(files, key=lambda item: (item.size, name_sort_key(item.name)))
    elif key == "mtime":
        ordered = sorted(files, key=lambda item: (item.mtime, name_sort_key(item.name)))
    elif key == "path":
        ordered = sorted(files, key=lambda item: name_sort_key(str(item.path)))
    elif key == "ext":
        ordered = sorted(files, key=lambda item: (item.ext, name_sort_key(item.name)))
    else:
        ordered = sorted(files, key=lambda item: name_sort_key(item.name))
    if self.sort_desc:
        ordered.reverse()
    return ordered

def filtered_records(self) -> list[FileRecord]:
    items = self.records
    if self.ext_filter:
        items = [item for item in items if (item.ext or "无扩展名") == self.ext_filter]
    if self.checked_only:
        items = [item for item in items if item.id in self.checked]
    text = self.query_var.get().strip().casefold()
    if not text:
        return list(items)
    return [item for item in items if text in item.name.casefold() or text in str(item.path).casefold()]

def set_ext_filter(self, key: str) -> None:
    self.ext_filter = "" if self.ext_filter == key else key
    self.render()

def refresh_ext_bar(self) -> None:
    for child in self.ext_bar.winfo_children():
        child.destroy()
    counts: dict[str, int] = {}
    for item in self.records:
        key = item.ext or "无扩展名"
        counts[key] = counts.get(key, 0) + 1
    if not counts:
        return
    ranked = sorted(counts, key=lambda key: (-counts[key], name_sort_key(key)))[:16]
    buttons: list[tuple[str, str]] = [("", "全部")]
    for key in ranked:
        label = key if key == "无扩展名" else f".{key} {counts[key]}"
        buttons.append((key, label))
    for index, (key, label) in enumerate(buttons):
        active = self.ext_filter == key
        ttk.Button(
            self.ext_bar,
            text=label,
            style="Primary.TButton" if active else "TButton",
            command=lambda chosen=key: self.set_ext_filter(chosen),
        ).grid(row=index // 8, column=index % 8, sticky="w", padx=(0, 6), pady=(0, 4))

def view_groups(self) -> list[Group]:
    visible = {item.id: item for item in self.filtered_records()}
    if self.view == "grouped" and self.groups is not None:
        output = []
        for group in self.groups:
            files = [visible[item.id] for item in group.files if item.id in visible]
            if files:
                output.append(Group(group.label, files, set(group.keep_ids)))
        return output
    if self.view == "flat":
        return [Group("", list(visible.values()), set())]
    return FileOrganizer.group_by_directory(list(visible.values()), self.root_path)

def targets(self) -> list[FileRecord]:
    visible = self.filtered_records()
    chosen = [item for item in visible if item.id in self.checked]
    return chosen or visible

