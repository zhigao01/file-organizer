"""FileOrganizerUI 的一部分方法。由 ui.py 在导入时装到类上。"""

def confirm_plans(self, title: str, plans: list[tuple[Path, Path]], verb: str = "移动", button: str | None = None) -> bool:
    win = tk.Toplevel(self.root)
    win.title(title)
    win.geometry("680x440")
    win.minsize(480, 280)
    win.transient(self.root)
    win.grab_set()
    accepted = {"ok": False}
    frame = ttk.Frame(win, padding=12)
    frame.pack(fill="both", expand=True)
    ttk.Label(frame, text=f"共 {len(plans)} 个文件。确认后才会{verb}。" + ("原文件会留在原地，撤销会删掉这份副本。" if verb == "复制" else "之后可以撤销。变空的文件夹会删掉。")).pack(anchor="w")
    box = tk.Listbox(frame, font=self.fonts["body"])
    box.pack(fill="both", expand=True, pady=8)
    for src, dst in plans[:300]:
        box.insert("end", f"{src}  →  {dst}")
    if len(plans) > 300:
        box.insert("end", f"… 还有 {len(plans) - 300} 个")
    buttons = ttk.Frame(frame)
    buttons.pack(anchor="e")

    def accept() -> None:
        accepted["ok"] = True
        win.destroy()

    ttk.Button(buttons, text="取消", command=win.destroy).pack(side="right")
    ttk.Button(buttons, text=button or verb, style="Primary.TButton", command=accept).pack(side="right", padx=(0, 8))
    win.bind("<Escape>", lambda _event: win.destroy())
    self.root.wait_window(win)
    return accepted["ok"]

def _execute_moves(self, plans: list[tuple[Path, Path]], done_message: str, kind: str = "move") -> None:
    done: list[tuple[Path, Path]] = []
    created: list[Path] = []
    errors: list[str] = []
    self.set_busy(True)
    self.suspend_poll = True
    try:
        for index, (src, dst) in enumerate(plans, start=1):
            try:
                if not src.is_file():
                    errors.append(f"找不到 {src.name}")
                    continue
                final = unique_path(dst)
                missing: list[Path] = []
                parent = final.parent
                while not parent.exists():
                    missing.append(parent)
                    parent = parent.parent
                final.parent.mkdir(parents=True, exist_ok=True)
                if kind == "copy":
                    shutil.copy2(fs_path(src), fs_path(final))
                    self._add_record(record_from_path(final))
                else:
                    shutil.move(fs_path(src), fs_path(final))
                    self._replace_record(str(src), record_from_path(final))
                done.append((src, final))
                created.extend(missing)
            except OSError as exc:
                errors.append(f"{src.name}: {exc}")
            self.set_progress(index, len(plans))
            self.root.update_idletasks()
    finally:
        self.suspend_poll = False
        self.set_busy(False)
        self.set_progress(0, 0)
    emptied: list[Path] = []
    empty_errors: list[str] = []
    if kind == "move" and done and self.root_path is not None:
        emptied, empty_errors = FileOrganizer.delete_emptied_dirs(
            self.root_path,
            [src for src, _dst in done],
            [dst.parent for _src, dst in done],
        )
    if done:
        self.undo_stack.append((kind, done, created))
    if kind == "copy" and done:
        self.view = "flat"
        self.groups = None
        self.checked_only = False
    self.render()
    note = f" 已删除 {len(emptied)} 个空文件夹。" if emptied else ""
    self.status((done_message if not errors else f"{done_message} {len(errors)} 个失败。") + note)
    _show_errors("处理文件时出现问题", errors + empty_errors)

def undo(self) -> None:
    if not self.require_idle():
        return
    if not self.undo_stack:
        self.status("没有可撤销的移动或复制。")
        return
    kind, done, created = self.undo_stack.pop()
    errors: list[str] = []
    if kind == "copy":
        drop: set[str] = set()
        for src, dst in reversed(done):
            try:
                if dst.is_file() and src.is_file():
                    dst.unlink()
                    drop.add(str(dst))
                else:
                    errors.append(f"无法删除副本 {dst.name}")
            except OSError as exc:
                errors.append(str(exc))
        self._drop_ids(drop)
    else:
        for src, dst in reversed(done):
            try:
                if dst.exists() and not src.exists():
                    src.parent.mkdir(parents=True, exist_ok=True)
                    shutil.move(fs_path(dst), fs_path(src))
                    self._replace_record(str(dst), record_from_path(src))
                else:
                    errors.append(f"无法放回 {dst.name}")
            except OSError as exc:
                errors.append(str(exc))
    for folder in sorted(created, key=lambda item: len(item.parts), reverse=True):
        try:
            if folder.exists() and folder.is_dir() and not any(folder.iterdir()):
                folder.rmdir()
        except OSError:
            pass
    self.render()
    self.status("已撤销上次操作。" if not errors else "撤销未全部完成。")
    _show_errors("撤销", errors)

def delete_selected(self) -> None:
    if not self.require_idle():
        return
    ids = [item for item in self.visible_file_ids() if item in self.checked]
    if not ids:
        messagebox.showwarning("删除", "请先勾选要删除的文件。")
        return
    trash = _send2trash is not None
    hint = "文件会进入系统回收站。" if trash else "未安装 send2trash，文件会被永久删除。"
    if not messagebox.askyesno("确认删除", f"处理 {len(ids)} 个文件？\n{hint}"):
        return
    removed: set[str] = set()
    errors: list[str] = []
    self.set_busy(True)
    self.suspend_poll = True
    try:
        for index, item_id in enumerate(ids, start=1):
            record = self.by_id.get(item_id)
            if record is None:
                continue
            try:
                if trash:
                    _send2trash(str(record.path))
                else:
                    os.remove(fs_path(record.path))
                removed.add(item_id)
            except Exception as exc:
                errors.append(f"{record.name}: {exc}")
            self.set_progress(index, len(ids))
            self.root.update_idletasks()
    finally:
        self.suspend_poll = False
        self.set_busy(False)
        self.set_progress(0, 0)
    self._drop_ids(removed)
    self.render()
    self.status(f"已处理 {len(removed)} 个文件。" if not errors else f"已处理 {len(removed)} 个，{len(errors)} 个失败。")
    _show_errors("删除时出现问题", errors)

def delete_empty(self) -> None:
    if not self.require_idle():
        return
    roots = list(self.roots) if self.roots else ([self.root_path] if self.root_path else [])
    if not roots:
        messagebox.showwarning("空文件夹", "请先打开一个文件夹。")
        return
    if not messagebox.askyesno("空文件夹", "删除所选文件夹中的空目录？不会删除任何文件。"):
        return
    removed: list[Path] = []
    errors: list[str] = []
    for folder in roots:
        part, errs = FileOrganizer.delete_empty_dirs(folder)
        removed.extend(part)
        errors.extend(errs)
    if removed:
        self.status(f"已删除 {len(removed)} 个空文件夹。")
        messagebox.showinfo("空文件夹", f"已删除 {len(removed)} 个空文件夹。")
    else:
        self.status("没有空文件夹。")
        messagebox.showinfo("空文件夹", "没有找到空文件夹。")
    _show_errors("删除空文件夹", errors)

def _add_record(self, record: FileRecord) -> None:
    self.records.append(record)
    self.by_id[record.id] = record

def _replace_record(self, old_id: str, new_record: FileRecord) -> None:
    self.records = [new_record if item.id == old_id else item for item in self.records]
    self.by_id.pop(old_id, None)
    self.by_id[new_record.id] = new_record
    if old_id in self.checked:
        self.checked.discard(old_id)
        self.checked.add(new_record.id)
    if self.groups is None:
        return
    updated = []
    for group in self.groups:
        files = [new_record if item.id == old_id else item for item in group.files]
        keep = {new_record.id if item == old_id else item for item in group.keep_ids}
        updated.append(Group(group.label, files, keep))
    self.groups = updated

def _drop_ids(self, ids: set[str]) -> None:
    if not ids:
        return
    self.records = [item for item in self.records if item.id not in ids]
    for item in ids:
        self.by_id.pop(item, None)
        self.checked.discard(item)
    if self.groups is not None:
        kept = []
        for group in self.groups:
            files = [item for item in group.files if item.id not in ids]
            if files:
                kept.append(Group(group.label, files, group.keep_ids - ids))
        self.groups = kept

def _persist_settings(self) -> None:
    self.settings.include_hidden = bool(self.hidden_var.get())
    try:
        save_settings(self.settings)
    except OSError as exc:
        self.status(f"设置没能保存：{exc}")

