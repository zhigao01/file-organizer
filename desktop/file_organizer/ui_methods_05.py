"""FileOrganizerUI 的一部分方法。由 ui.py 在导入时装到类上。"""

def _apply_groups(self, groups: list[Group], note: str, select: bool = True) -> None:
    self.groups = groups
    self.view = "grouped"
    self.checked = set()
    if select:
        for group in groups:
            for item in group.files:
                if item.id not in group.keep_ids:
                    self.checked.add(item.id)
    hidden = [item.id for group in groups for item in group.files if item.id not in self.checked]
    self.checked_only = bool(self.checked) and bool(hidden)
    if self.checked_only:
        note += " 已只显示勾选的文件，点「只看勾选」可看全部。"
    self.status(note)
    self.render()

def classify_extension(self) -> None:
    if not self.require_idle():
        return
    chosen = self.targets()
    if not chosen:
        self.status("没有可分类的文件。")
        return
    groups = FileOrganizer.group_by_extension(chosen)
    self._apply_groups(groups, f"按扩展名分成 {len(groups)} 组（{self._scope_text(chosen, len(self.filtered_records()))}）。")

def classify_type(self) -> None:
    if not self.require_idle():
        return
    chosen = self.targets()
    if not chosen:
        self.status("没有可分类的文件。")
        return
    groups = FileOrganizer.group_by_type(chosen, self.settings.types, self.settings.type_with_year)
    unknown = next((group for group in groups if group.label.startswith("类型 未归类")), None)
    extra = f"其中 {len(unknown.files)} 个扩展名还没归类，可以在设置里补上。" if unknown else "保存时会按类型放进对应文件夹。"
    self._apply_groups(groups, f"按类型分成 {len(groups)} 组（{self._scope_text(chosen, len(self.filtered_records()))}）。{extra}")

def classify_basename(self) -> None:
    if not self.require_idle():
        return
    chosen = self.targets()
    groups = FileOrganizer.group_by_basename(chosen, self.settings)
    if not groups:
        self.status("没有名称重复的文件。")
        messagebox.showinfo("按名称", "没有发现去掉扩展名、副本和序号后相同的文件。")
        return
    shown = sum(len(group.files) for group in groups)
    self._apply_groups(
        groups,
        f"按名称分成 {len(groups)} 组，隐藏 {len(chosen) - shown} 个无重复文件。未勾选的按扩展名顺序和参考路径保留。",
    )

def classify_fullname(self) -> None:
    if not self.require_idle():
        return
    chosen = self.targets()
    groups = FileOrganizer.group_by_fullname(chosen)
    if not groups:
        self.status("没有完全同名的文件。")
        messagebox.showinfo("按全名", "没有发现文件名完全相同的文件。")
        return
    shown = sum(len(group.files) for group in groups)
    self._apply_groups(groups, f"按全名分成 {len(groups)} 组，隐藏 {len(chosen) - shown} 个无重名文件。")

def classify_split(self) -> None:
    if not self.require_idle():
        return
    chosen = self.targets()
    if not chosen:
        self.status("没有可拆分的文件。")
        return
    groups = FileOrganizer.group_non_overlapping(chosen, self.settings)
    self._apply_groups(groups, f"已拆成 {len(groups)} 组。每组里同一个名称只出现一次，默认都不勾选。", select=False)

def classify_empty(self) -> None:
    if not self.require_idle():
        return
    groups = FileOrganizer.group_empty(self.targets())
    if not groups:
        self.status("没有 0 字节的空文件。如果设置了最小体积，空文件不会进入列表。")
        return
    self._apply_groups(groups, f"找到 {len(groups[0].files)} 个空文件。")

def classify_large(self) -> None:
    if not self.require_idle():
        return
    groups = FileOrganizer.group_large(self.targets(), self.settings.large_bytes)
    if not groups:
        self.status(f"没有达到 {format_size(self.settings.large_bytes)} 的文件。")
        return
    self._apply_groups(groups, f"列出 {len(groups[0].files)} 个大文件，默认不勾选。", select=False)

def preview_selected(self) -> None:
    record = None
    if self.context_row and self.context_row in self.by_id:
        record = self.by_id[self.context_row]
    else:
        for item_id in self.visible_file_ids():
            if item_id in self.checked:
                record = self.by_id.get(item_id)
                break
    if record is None:
        self.status("先勾选一个文件，或在文件上右键预览。")
        return
    try:
        with open(fs_path(record.path), "rb") as handle:
            data = handle.read(1600)
    except OSError as exc:
        messagebox.showerror("预览", str(exc))
        return
    if not data:
        text = "（空文件）"
    elif b"\0" in data:
        messagebox.showinfo("预览", "这不是纯文本，请双击用系统程序打开。")
        return
    else:
        text = data.decode("utf-8", errors="replace")
    win = tk.Toplevel(self.root)
    win.title(record.name)
    win.geometry("520x360")
    box = tk.Text(win, wrap="word", font=self.fonts["body"])
    box.insert("1.0", text)
    box.configure(state="disabled")
    box.pack(fill="both", expand=True)

def quarantine_selected(self) -> None:
    if not self.require_idle():
        return
    if self.root_path is None:
        messagebox.showinfo("隔离", "请先打开文件夹。")
        return
    ids = [item for item in self.visible_file_ids() if item in self.checked]
    if not ids:
        messagebox.showwarning("隔离", "请先勾选要隔离的文件。它们会被移动到 _Duplicates，而不是删除。")
        return
    plans: list[tuple[Path, Path]] = []
    reserved: set[str] = set()
    for item_id in ids:
        record = self.by_id.get(item_id)
        if record is None:
            continue
        try:
            relative = record.path.resolve().relative_to(self.root_path.resolve())
        except (OSError, ValueError):
            relative = Path(record.name)
        target = unique_path(self.root_path / "_Duplicates" / relative, reserved)
        reserved.add(str(target))
        plans.append((record.path, target))
    if not messagebox.askyesno("隔离", f"把 {len(plans)} 个文件移动到\n{self.root_path / '_Duplicates'}？\n之后可以用撤销放回。"):
        return
    self._execute_moves(plans, "已移动到 _Duplicates。")

