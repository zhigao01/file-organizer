"""FileOrganizerUI 的一部分方法。由 ui.py 在导入时装到类上。"""

def open_settings(self) -> None:
    existing = self.settings_win
    if existing is not None and existing.winfo_exists():
        existing.lift()
        existing.focus_set()
        return
    win = tk.Toplevel(self.root)
    self.settings_win = win
    win.title("设置")
    win.geometry("560x640")
    win.minsize(420, 480)
    win.configure(bg=self.colors["paper"])
    win.columnconfigure(0, weight=1)
    win.rowconfigure(2, weight=1)

    head = ttk.Frame(win, padding=(16, 14, 16, 4))
    head.grid(row=0, column=0, sticky="ew")
    ttk.Label(head, text="设置", style="Title.TLabel").pack(anchor="w")
    ttk.Label(head, text="类型规则保存在用户目录的 .file-organizer 里，Windows 和 Linux 通用。", style="Muted.TLabel").pack(anchor="w", pady=(2, 0))

    options = ttk.Frame(win, padding=(16, 8, 16, 4))
    options.grid(row=1, column=0, sticky="ew")
    ttk.Checkbutton(
        options,
        text="扫描时包含隐藏文件",
        variable=self.hidden_var,
        command=self._on_hidden_toggle,
    ).pack(anchor="w")

    body = ttk.Frame(win, padding=(16, 4, 16, 8))
    body.grid(row=2, column=0, sticky="nsew")
    body.columnconfigure(0, weight=1)
    body.rowconfigure(1, weight=1)
    count = sum(len(extensions) for _name, extensions in BUILTIN_TYPES)
    ttk.Label(
        body,
        text=f"已内置 {count} 种常见扩展名。手动添加会覆盖同名规则。认不出来的文件归到「未归类」。",
        style="Muted.TLabel",
        wraplength=500,
    ).grid(row=0, column=0, sticky="w", pady=(0, 6))
    catalog = tk.Text(body, height=8, wrap="word", relief="flat", font=self.fonts["body"], bg=self.colors["card"], fg=self.colors["ink"])
    for name, extensions in BUILTIN_TYPES:
        catalog.insert("end", f"{name}（{len(extensions)}）\n")
        catalog.insert("end", "  " + "  ".join(f".{ext}" for ext in extensions) + "\n")
    catalog.configure(state="disabled")
    catalog.grid(row=1, column=0, sticky="nsew")

    custom_box = tk.Listbox(body, height=5, font=self.fonts["body"], bg=self.colors["card"], fg=self.colors["ink"], relief="flat", activestyle="none")
    custom_box.grid(row=2, column=0, sticky="ew", pady=(8, 0))

    form = ttk.Frame(win, padding=(16, 8, 16, 14))
    form.grid(row=3, column=0, sticky="ew")
    ext_var = tk.StringVar()
    cat_var = tk.StringVar()
    ttk.Label(form, text="扩展名").grid(row=0, column=0, sticky="w")
    ttk.Entry(form, textvariable=ext_var, width=16).grid(row=1, column=0, sticky="w", padx=(0, 8))
    ttk.Label(form, text="类型").grid(row=0, column=1, sticky="w")
    categories = [name for name, _extensions in BUILTIN_TYPES]
    for _ext, category in self.settings.types:
        if category not in categories:
            categories.append(category)
    cat_box = ttk.Combobox(form, textvariable=cat_var, values=categories, width=16)
    cat_box.grid(row=1, column=1, sticky="ew", padx=(0, 8))
    if categories:
        cat_var.set(categories[0])
    form.columnconfigure(1, weight=1)

    def refresh_custom() -> None:
        custom_box.delete(0, "end")
        for ext, category in self.settings.types:
            custom_box.insert("end", f".{ext}  →  {category}")
        known = [name for name, _extensions in BUILTIN_TYPES]
        for _ext, category in self.settings.types:
            if category not in known:
                known.append(category)
        cat_box.configure(values=known)

    def add_rule() -> None:
        ext = normalize_ext(ext_var.get())
        category = normalize_category(cat_var.get())
        if not ext:
            messagebox.showwarning("文件类型", "扩展名只接受 1 到 16 位的字母、数字，以及 + # _ ~ -。", parent=win)
            return
        if not category:
            messagebox.showwarning("文件类型", "请填写类型名称。未归类和无扩展名是保留名字。", parent=win)
            return
        self.settings.types = [(item_ext, item_name) for item_ext, item_name in self.settings.types if item_ext != ext]
        self.settings.types.append((ext, category))
        self._persist_settings()
        ext_var.set("")
        refresh_custom()
        self.status(f"已把 .{ext} 归到「{category}」。再点「类型」就会用上。")

    def remove_rule() -> None:
        selection = custom_box.curselection()
        if not selection:
            return
        del self.settings.types[selection[0]]
        self._persist_settings()
        refresh_custom()

    def clear_rules() -> None:
        if not self.settings.types:
            return
        if not messagebox.askyesno("文件类型", "清空全部手动添加的类型？内置规则会留下来。", parent=win):
            return
        self.settings.types = []
        self._persist_settings()
        refresh_custom()

    def apply_rules() -> None:
        self.settings_win = None
        win.destroy()
        self.classify_type()

    buttons = ttk.Frame(form)
    buttons.grid(row=1, column=2, sticky="e")
    ttk.Button(buttons, text="添加", style="Primary.TButton", command=add_rule).pack(side="left", padx=(0, 6))
    ttk.Button(buttons, text="删除选中", command=remove_rule).pack(side="left", padx=(0, 6))
    ttk.Button(buttons, text="清空手动", command=clear_rules).pack(side="left")
    ttk.Button(form, text="按这些规则整理", command=apply_rules).grid(row=2, column=0, columnspan=3, sticky="w", pady=(10, 0))
    ttk.Button(form, text="整理规则…", command=self.open_match_rules).grid(row=3, column=0, columnspan=3, sticky="w", pady=(6, 0))
    refresh_custom()

    def on_close() -> None:
        self.settings_win = None
        win.destroy()

    win.protocol("WM_DELETE_WINDOW", on_close)

def _on_hidden_toggle(self) -> None:
    self._persist_settings()
    if self.root_path is not None:
        self.refresh()

def show_help(self) -> None:
    messagebox.showinfo(
        "使用说明",
        "打开文件夹后可以搜索、排序和勾选。\n\n"
        "分类：\n"
        "· 扩展名：.epub、.pdf 各自成组，默认全选，便于保存进对应文件夹。\n"
        "· 类型：按设置里的文件类型收成文档、图片、视频等。可以再按年份分一层。\n"
        "· 同名：去掉扩展名、副本和 (1) 后相同。保留顺序可在「整理规则」里改，参考路径里的文件不勾选。\n"
        "· 全名：文件名完全相同。\n"
        "· 内容：先比大小，只给大小相同的文件计算哈希。\n"
        "· 不重复：同一名称的多份文件被拆进第 1 组、第 2 组……每组每个名字只出现一次。\n"
        "· 改名：可替换文字、加前后缀、去掉副本，或按编号重排。隔离会把勾选文件移动到 _Duplicates，可撤销。\n\n"
        "保存分组会把勾选的文件移动到所选文件夹下、以组名命名的子文件夹。\n"
        "删除在安装 send2trash 后进入回收站。\n\n"
        "双击打开文件，右键可复制路径。Ctrl+Z 撤销最近一次移动。",
    )

def show_about(self) -> None:
    extras = []
    extras.append("拼音排序：已启用" if _lazy_pinyin else "拼音排序：未安装 pypinyin，改用系统排序")
    extras.append("内容哈希：xxhash" if _xxhash else "内容哈希：标准库 blake2b")
    extras.append("删除：回收站" if _send2trash else "删除：永久删除")
    messagebox.showinfo("关于文件整理器", f"文件整理器 {VERSION}\n适用于 Windows 与 Linux。\n\n" + "\n".join(extras))

