"""FileOrganizerUI 的一部分方法。由 ui.py 在导入时装到类上。"""

def open_match_rules(self) -> None:
    win = tk.Toplevel(self.root)
    win.title("整理规则")
    win.geometry("520x640")
    win.transient(self.root)
    body = ttk.Frame(win, padding=12)
    body.pack(fill="both", expand=True)
    copies = tk.BooleanVar(value=self.settings.clean_copies)
    tags = tk.BooleanVar(value=self.settings.clean_tags)
    year = tk.BooleanVar(value=self.settings.type_with_year)
    keep = tk.StringVar(value=", ".join(self.settings.keep_order))
    min_kb = tk.StringVar(value=str(self.settings.min_bytes // 1024))
    large_mb = tk.StringVar(value=str(max(1, self.settings.large_bytes // (1024 * 1024))))
    ttk.Checkbutton(body, text="比较名称时去掉「副本」「copy」和末尾的 (1)", variable=copies).pack(anchor="w")
    ttk.Checkbutton(body, text="再去掉末尾的【标签】", variable=tags).pack(anchor="w")
    ttk.Checkbutton(body, text="按类型分组时再按修改年份分一层", variable=year).pack(anchor="w", pady=(0, 8))
    ttk.Label(body, text="同名时优先保留的扩展名，逗号分隔，越靠前越优先").pack(anchor="w")
    ttk.Entry(body, textvariable=keep).pack(fill="x", pady=(0, 8))
    ttk.Label(body, text="排除这些文件夹，一行一个").pack(anchor="w")
    exclude = tk.Text(body, height=4, font=self.fonts["body"])
    exclude.insert("1.0", "\n".join(self.settings.exclude_dirs))
    exclude.pack(fill="x")
    ttk.Label(body, text="参考路径，一行一个。这些文件夹里的文件在同名分组中不勾选").pack(anchor="w", pady=(8, 0))
    reference = tk.Text(body, height=3, font=self.fonts["body"])
    reference.insert("1.0", "\n".join(self.settings.reference_paths))
    reference.pack(fill="x")
    ttk.Label(body, text="忽略这些文件名，一行一个").pack(anchor="w", pady=(8, 0))
    ignore = tk.Text(body, height=3, font=self.fonts["body"])
    ignore.insert("1.0", "\n".join(self.settings.ignore_names))
    ignore.pack(fill="x")
    sizes = ttk.Frame(body)
    sizes.pack(fill="x", pady=8)
    ttk.Label(sizes, text="忽略小于 KB").pack(side="left")
    ttk.Entry(sizes, textvariable=min_kb, width=8).pack(side="left", padx=(6, 12))
    ttk.Label(sizes, text="大文件门槛 MB").pack(side="left")
    ttk.Entry(sizes, textvariable=large_mb, width=8).pack(side="left", padx=(6, 0))

    def save() -> None:
        order: list[str] = []
        for part in keep.get().replace("，", ",").split(","):
            ext = normalize_ext(part)
            if ext and ext not in order:
                order.append(ext)
        if order:
            self.settings.keep_order = order
        self.settings.clean_copies = bool(copies.get())
        self.settings.clean_tags = bool(tags.get())
        self.settings.type_with_year = bool(year.get())
        self.settings.exclude_dirs = [line.strip() for line in exclude.get("1.0", "end").splitlines() if line.strip()]
        self.settings.reference_paths = [line.strip() for line in reference.get("1.0", "end").splitlines() if line.strip()]
        self.settings.ignore_names = [line.strip() for line in ignore.get("1.0", "end").splitlines() if line.strip()]
        try:
            self.settings.min_bytes = max(0, int(float(min_kb.get() or 0) * 1024))
        except ValueError:
            self.settings.min_bytes = 0
        try:
            self.settings.large_bytes = max(1, int(float(large_mb.get() or 1) * 1024 * 1024))
        except ValueError:
            pass
        self._persist_settings()
        win.destroy()
        self.status("整理规则已保存。重新分类后生效。")

    ttk.Button(body, text="保存", style="Primary.TButton", command=save).pack(anchor="w", pady=(8, 0))

