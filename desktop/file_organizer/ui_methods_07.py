"""FileOrganizerUI 的一部分方法。由 ui.py 在导入时装到类上。"""

def open_rename(self) -> None:
    if not self.require_idle():
        return
    ids = [item for item in self.visible_file_ids() if item in self.checked]
    records = [self.by_id[item] for item in ids if item in self.by_id]
    if not records:
        records = [self.by_id[item] for item in self.visible_file_ids() if item in self.by_id]
    if not records:
        self.status("没有可改名的文件。")
        return
    win = tk.Toplevel(self.root)
    win.title("改名")
    win.geometry("640x560")
    win.transient(self.root)
    mode = tk.StringVar(value="single" if len(records) == 1 else "clean")
    find_var = tk.StringVar()
    repl_var = tk.StringVar()
    text_var = tk.StringVar()
    single_var = tk.StringVar(value=records[0].name if len(records) == 1 else "")
    hint_var = tk.StringVar()
    body = ttk.Frame(win, padding=12)
    body.pack(fill="both", expand=True)
    ttk.Label(body, text=f"作用于 {len(records)} 个文件。先看下面的预览，再改磁盘。").pack(anchor="w")
    if len(records) == 1:
        ttk.Label(body, text="新文件名").pack(anchor="w", pady=(8, 0))
        ttk.Entry(body, textvariable=single_var).pack(fill="x")
        ttk.Radiobutton(body, text="就用上面这个名字", variable=mode, value="single").pack(anchor="w")
    for value, label in (
        ("replace", "替换文字"),
        ("regex", "正则"),
        ("date", "日期"),
        ("prefix", "加前缀"),
        ("suffix", "加后缀"),
        ("clean", "去掉副本和序号"),
        ("number", "编号"),
    ):
        ttk.Radiobutton(body, text=label, variable=mode, value=value).pack(anchor="w")
    ttk.Label(body, textvariable=hint_var, style="Muted.TLabel", wraplength=580).pack(anchor="w", pady=(4, 0))
    form = ttk.Frame(body)
    form.pack(fill="x", pady=6)
    ttk.Label(form, text="查找或正则").grid(row=0, column=0, sticky="w")
    ttk.Entry(form, textvariable=find_var, width=18).grid(row=1, column=0, padx=(0, 6))
    ttk.Label(form, text="替换为").grid(row=0, column=1, sticky="w")
    ttk.Entry(form, textvariable=repl_var, width=16).grid(row=1, column=1, padx=(0, 6))
    ttk.Label(form, text="前缀、模板或编号名").grid(row=0, column=2, sticky="w")
    ttk.Entry(form, textvariable=text_var, width=20).grid(row=1, column=2)
    preview = tk.Listbox(body, height=8)
    preview.pack(fill="both", expand=True, pady=8)

    def current_plans() -> list[tuple[FileRecord, str]]:
        chosen_mode = mode.get()
        plans: list[tuple[FileRecord, str]] = []
        used: set[str] = set()
        renaming = {record.id for record in records}
        for item in self.records:
            if item.id in renaming:
                continue
            used.add(f"{str(item.path.parent).casefold()}\n{item.name.casefold()}")
        for index, record in enumerate(records, start=1):
            if chosen_mode == "single":
                filename = safe_filename(single_var.get()) or record.name
            else:
                filename = planned_name(
                    record.name, record.ext, chosen_mode, find_var.get(), repl_var.get(), text_var.get(), index, self.settings.clean_tags, record.mtime
                ) or record.name
            folder = str(record.path.parent).casefold()
            candidate = reserve_filename(folder, filename, used)
            if candidate != record.name:
                plans.append((record, candidate))
        return plans

    def refresh_preview(*_args) -> None:
        chosen_mode = mode.get()
        if chosen_mode == "regex":
            hint_var.set("正则写在左边，替换可用 \\1 或 $1，也可以写 {date}。例：第(\\d+)章 → Chapter \\1")
        elif chosen_mode == "date":
            hint_var.set("模板可用 {date} {year} {month} {day} {stem} {ext} {n}。留空则是 {date} {stem}。")
        elif chosen_mode in {"prefix", "suffix", "replace", "number"}:
            hint_var.set("前缀、后缀、替换和编号里也可以写 {date}、{year}、{n}。")
        else:
            hint_var.set("")
        preview.delete(0, "end")
        error = rename_pattern_error(chosen_mode, find_var.get())
        if error:
            preview.insert("end", error)
            return
        built = current_plans()
        if not built:
            preview.insert("end", "没有变化")
            return
        for record, filename in built[:40]:
            preview.insert("end", f"{record.name}  →  {filename}")

    for variable in (mode, find_var, repl_var, text_var, single_var):
        variable.trace_add("write", refresh_preview)
    refresh_preview()

    def apply_rename() -> None:
        error = rename_pattern_error(mode.get(), find_var.get())
        if error:
            self.status(error)
            return
        plans = []
        reserved: set[str] = set()
        for record, filename in current_plans():
            target = unique_path(record.path.with_name(filename), reserved)
            reserved.add(str(target))
            if target.name == record.name:
                continue
            plans.append((record.path, target))
        if not plans:
            self.status("没有需要修改的文件名。")
            win.destroy()
            return
        if not messagebox.askyesno("改名", f"在磁盘上重命名 {len(plans)} 个文件？可以撤销。", parent=win):
            return
        win.destroy()
        self._execute_moves(plans, f"已重命名 {len(plans)} 个文件。")

    ttk.Button(body, text="应用", style="Primary.TButton", command=apply_rename).pack(anchor="w")

def classify_hash(self) -> None:
    if not self.require_idle():
        return
    chosen = self.targets()
    if len(chosen) < 2:
        self.status("至少需要两个文件才能比对内容。")
        return
    self.job += 1
    job = self.job
    self.cancel_event.set()
    self.cancel_event = threading.Event()
    event = self.cancel_event
    self.set_busy(True)
    self.status("正在按内容比对…")

    def work() -> None:
        try:
            groups = FileOrganizer.group_by_hash(
                chosen, event, lambda done, total: self.queue.put(("progress", job, done, total)), self.settings
            )
        except Exception as exc:
            self.queue.put(("hash_fail", job, str(exc)))
            return
        self.queue.put(("hash_done", job, groups, len(chosen)))

    threading.Thread(target=work, daemon=True).start()

def save_groups(self) -> None:
    if not self.require_idle():
        return
    if self.view != "grouped" or not self.groups or self.root_path is None:
        messagebox.showinfo("保存分组", "请先打开文件夹并完成一次分类，再保存。")
        return
    jobs: list[tuple[Path, list[str], str]] = []
    for group in self.view_groups():
        parts = [sanitize_folder_name(part) for part in group.label.replace("\\", "/").split("/") if part.strip()]
        if not parts:
            parts = ["未命名"]
        for item in group.files:
            if item.id not in self.checked:
                continue
            jobs.append((item.path, parts, item.name))
    if not jobs:
        messagebox.showinfo("保存分组", "没有勾选的文件。未勾选的会留在原地。")
        return
    dest_holder = {"path": ""}
    win = tk.Toplevel(self.root)
    win.title("保存分组")
    win.geometry("680x440")
    win.minsize(480, 280)
    win.transient(self.root)
    win.grab_set()
    frame = ttk.Frame(win, padding=12)
    frame.pack(fill="both", expand=True)
    ttk.Label(frame, text=f"共 {len(jobs)} 个文件。点「移动」后先选择目标文件夹，再确认才会移动。").pack(anchor="w")
    box = tk.Listbox(frame, font=self.fonts["body"])
    box.pack(fill="both", expand=True, pady=8)
    for src, parts, name in jobs[:300]:
        box.insert("end", f"{src.name}  →  {'/'.join(parts)}/{name}")
    if len(jobs) > 300:
        box.insert("end", f"… 还有 {len(jobs) - 300} 个")
    buttons = ttk.Frame(frame)
    buttons.pack(anchor="e")

    def move() -> None:
        win.grab_release()
        picked = self.choose_directory("选择分组要移动到的文件夹", str(self.root_path) if self.root_path else str(Path.home()))
        if not picked:
            if win.winfo_exists():
                win.grab_set()
            return
        dest_holder["path"] = str(picked)
        win.destroy()

    ttk.Button(buttons, text="取消", command=win.destroy).pack(side="right")
    ttk.Button(buttons, text="移动", style="Primary.TButton", command=move).pack(side="right", padx=(0, 8))
    win.bind("<Escape>", lambda _event: win.destroy())
    self.root.wait_window(win)
    if not dest_holder["path"]:
        return
    dest_root = Path(dest_holder["path"])
    plans: list[tuple[Path, Path]] = []
    reserved: set[str] = set()
    for src, parts, name in jobs:
        target = unique_path(dest_root.joinpath(*parts) / name, reserved)
        reserved.add(str(target))
        try:
            if src.resolve() == target.resolve():
                continue
        except OSError:
            pass
        plans.append((src, target))
    if not plans:
        messagebox.showinfo("保存分组", "这些文件已经在目标位置。")
        return
    if not self.confirm_plans("确认移动", plans, "移动", "确认"):
        return
    self._execute_moves(plans, "已按分组移动文件。")

def move_selected(self) -> None:
    self._transfer_selected("move")

def copy_selected(self) -> None:
    self._transfer_selected("copy")

def _transfer_selected(self, kind: str) -> None:
    if not self.require_idle():
        return
    verb = "复制" if kind == "copy" else "移动"
    ids = [item for item in self.visible_file_ids() if item in self.checked]
    if not ids:
        messagebox.showwarning(verb, f"请先勾选要{verb}的文件。")
        return
    chosen = self.choose_directory(f"选择{verb}到的文件夹", str(self.root_path) if self.root_path else str(Path.home()))
    if not chosen:
        return
    dest = Path(chosen)
    plans: list[tuple[Path, Path]] = []
    reserved: set[str] = set()
    for item_id in ids:
        record = self.by_id.get(item_id)
        if record is None:
            continue
        target = unique_path(dest / record.name, reserved)
        reserved.add(str(target))
        try:
            if record.path.resolve() == target.resolve():
                continue
        except OSError:
            pass
        plans.append((record.path, target))
    if not plans:
        return
    if not self.confirm_plans(verb, plans, verb):
        return
    self._execute_moves(plans, f"选中的文件已{verb}。", kind)

