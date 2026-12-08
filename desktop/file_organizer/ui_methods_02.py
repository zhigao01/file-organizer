"""FileOrganizerUI 的一部分方法。由 ui.py 在导入时装到类上。"""

def _build(self) -> None:
    self.root.columnconfigure(0, weight=1)
    self.root.rowconfigure(3, weight=1)
    header = ttk.Frame(self.root, padding=(16, 14, 16, 6))
    header.grid(row=0, column=0, sticky="ew")
    ttk.Label(header, text="文件整理器", style="Title.TLabel").pack(anchor="w")
    draws = False
    if self.font_has_zh and self.font_name and self.font_name != "TkDefaultFont":
        try:
            sample = tkfont.Font(root=self.root, family=self.font_name, size=32)
            draws = sample.measure("永") > 4
        except tk.TclError:
            draws = False
    if draws:
        subtitle = "通用文件整理：分类、改名、隔离重复项。未勾选时处理当前列表；勾选后只处理勾选的文件。"
    elif self.font_has_zh:
        subtitle = f"Chinese font did not draw. Tk is using {self.font_name}. Rename the file to SimHei.ttf with no spaces."
    else:
        subtitle = "Put SimHei.ttf in the font folder next to file-organizer.py, then restart."
    ttk.Label(
        header,
        text=subtitle,
        style="Muted.TLabel",
    ).pack(anchor="w", pady=(2, 0))

    tools = ttk.Frame(self.root, padding=(16, 4, 16, 8))
    tools.grid(row=1, column=0, sticky="ew")
    tools.columnconfigure(0, weight=1)
    row1 = ttk.Frame(tools)
    row1.grid(row=0, column=0, sticky="ew", pady=(0, 6))
    ttk.Button(row1, text="打开", style="Primary.TButton", command=self.browse_folder).pack(side="left", padx=(0, 6))
    ttk.Button(row1, text="刷新", command=self.refresh).pack(side="left", padx=(0, 6))
    ttk.Button(row1, text="移动", command=self.move_selected).pack(side="left", padx=(0, 6))
    ttk.Button(row1, text="删除", style="Danger.TButton", command=self.delete_selected).pack(side="left", padx=(0, 6))
    ttk.Button(row1, text="空文件夹", command=self.delete_empty).pack(side="left", padx=(0, 6))
    ttk.Button(row1, text="撤销", command=self.undo).pack(side="left", padx=(0, 6))
    self.cancel_button = ttk.Button(row1, text="取消", command=self.cancel_work)
    self.cancel_button.pack(side="left", padx=(0, 6))
    self.cancel_button.state(["disabled"])
    ttk.Button(row1, text="设置", command=self.open_settings).pack(side="left", padx=(8, 0))
    search = ttk.Frame(row1)
    search.pack(side="right")
    ttk.Label(search, text="搜索").pack(side="left", padx=(0, 6))
    self.search = ttk.Entry(search, textvariable=self.query_var, width=28)
    self.search.pack(side="left")

    row2 = ttk.Frame(tools)
    row2.grid(row=1, column=0, sticky="ew")
    # 新增整理动作：写一个方法，再加进对应分组。按钮会自动换行，不再挤成一条横滑。
    self.tool_groups = (
        ("查看", (
            ("目录", self.show_dirs),
            ("平铺", self.show_flat),
            ("全选", self.select_all),
            ("反选", self.invert_selection),
            ("只看勾选", self.toggle_checked_only),
        )),
        ("分类", (
            ("扩展名", self.classify_extension),
            ("类型", self.classify_type),
            ("同名", self.classify_basename),
            ("全名", self.classify_fullname),
            ("内容", self.classify_hash),
            ("不重复", self.classify_split),
            ("空文件", self.classify_empty),
            ("大文件", self.classify_large),
        )),
        ("处理", (
            ("改名", self.open_rename),
            ("复制", self.copy_selected),
            ("预览", self.preview_selected),
            ("隔离", self.quarantine_selected),
            ("保存分组", self.save_groups),
        )),
    )
    self.tool_actions = tuple(action for _title, actions in self.tool_groups for action in actions)
    for index, (title, actions) in enumerate(self.tool_groups):
        line = ttk.Frame(row2)
        line.pack(fill="x", pady=(0, 4))
        ttk.Label(line, text=title, style="Muted.TLabel", width=4).pack(side="left", padx=(0, 8))
        buttons = ttk.Frame(line)
        buttons.pack(side="left", fill="x", expand=True)
        for text, command in actions:
            ttk.Button(buttons, text=text, command=command).pack(side="left", padx=(0, 6), pady=(0, 4))

    self.ext_bar = ttk.Frame(self.root, padding=(16, 0, 16, 6))
    self.ext_bar.grid(row=2, column=0, sticky="ew")

    body = ttk.Frame(self.root, padding=(16, 0, 12, 0))
    body.grid(row=3, column=0, sticky="nsew")
    body.rowconfigure(0, weight=1)
    body.columnconfigure(0, weight=1)
    columns = ("status", "name", "ext", "size", "mtime", "path")
    self.tree = ttk.Treeview(body, columns=columns, show="headings", selectmode="browse")
    headings = {
        "status": ("选", 52, "center", False),
        "name": ("名称", 240, "w", True),
        "ext": ("扩展名", 80, "w", False),
        "size": ("大小", 90, "e", False),
        "mtime": ("修改时间", 140, "w", False),
        "path": ("路径", 360, "w", True),
    }
    for key, (label, width, anchor, stretch) in headings.items():
        self.tree.heading(key, text=label)
        self.tree.column(key, width=width, anchor=anchor, stretch=stretch)
    self.tree.heading("name", command=lambda: self.set_sort("name"))
    self.tree.heading("ext", command=lambda: self.set_sort("ext"))
    self.tree.heading("size", command=lambda: self.set_sort("size"))
    self.tree.heading("mtime", command=lambda: self.set_sort("mtime"))
    self.tree.heading("path", command=lambda: self.set_sort("path"))
    self.tree.tag_configure("keeper", background=self.colors["keeper"])
    self.tree.tag_configure("group", font=self.fonts["bold"])
    scroll = ttk.Scrollbar(body, orient="vertical", command=self.tree.yview)
    self.tree.configure(yscrollcommand=scroll.set)
    self.tree.grid(row=0, column=0, sticky="nsew")
    scroll.grid(row=0, column=1, sticky="ns")
    self._column_lines: list[tk.Frame] = []
    self.tree.bind("<Button-1>", self.on_click)
    self.tree.bind("<ButtonRelease-1>", lambda _event: self.root.after_idle(self._place_column_lines), add="+")
    self.tree.bind("<Configure>", lambda _event: self._place_column_lines(), add="+")
    self._place_column_lines()
    self.tree.bind("<Double-1>", self.on_open)
    self.tree.bind("<Button-3>", self.on_context)
    self.tree.bind("<Button-2>", self.on_context)
    self.menu = tk.Menu(self.root, tearoff=0, font=self.fonts["body"])
    self.menu.add_command(label="打开", command=self.open_context)
    self.menu.add_command(label="打开所在文件夹", command=self.reveal_context)
    self.menu.add_command(label="复制路径", command=self.copy_context)
    self.menu.add_command(label="预览开头", command=self.preview_selected)
    self.menu.add_separator()
    self.menu.add_command(label="勾选", command=lambda: self._check_context(True))
    self.menu.add_command(label="取消勾选", command=lambda: self._check_context(False))
    self.context_row = ""

    self._build_menu()
    status = ttk.Frame(self.root, padding=(16, 8, 16, 10))
    status.grid(row=4, column=0, sticky="ew")
    status.columnconfigure(0, weight=1)
    ttk.Label(status, textvariable=self.status_var).grid(row=0, column=0, sticky="w")
    ttk.Label(status, textvariable=self.count_var, style="Muted.TLabel").grid(row=0, column=1, sticky="e", padx=(12, 0))
    self.progress = ttk.Progressbar(status, style="Pine.Horizontal.TProgressbar", mode="determinate")
    self.progress.grid(row=1, column=0, columnspan=2, sticky="ew", pady=(6, 0))
    self.refresh_headings()

def _place_column_lines(self) -> None:
    columns = list(self.tree["columns"])
    if len(self._column_lines) != len(columns) - 1:
        for line in self._column_lines:
            line.destroy()
        self._column_lines = [tk.Frame(self.tree, width=1, bg="#c4b8a6") for _key in columns[:-1]]
    x = 0
    for line, key in zip(self._column_lines, columns[:-1]):
        x += int(self.tree.column(key, "width"))
        line.place(x=x, y=0, relheight=1)
        line.lift()

