"""FileOrganizerUI 的一部分方法。由 ui.py 在导入时装到类上。"""

def _poll(self) -> None:
    if not self.root.winfo_exists():
        return
    if self.suspend_poll:
        self.root.after(80, self._poll)
        return
    try:
        while True:
            kind, *payload = self.queue.get_nowait()
            if kind == "scan_progress":
                job, count = payload
                if job == self.job:
                    self.status(f"正在读取… 已找到 {count} 个文件")
            elif kind == "scanned":
                job, records, errors, cancelled = payload
                if job != self.job:
                    continue
                self.set_busy(False)
                self.set_progress(0, 0)
                if cancelled:
                    self.status("读取已取消。")
                    continue
                self.records = records
                self.by_id = {item.id: item for item in records}
                self.groups = None
                self.view = "dirs"
                self.checked.clear()
                self.undo_stack.clear()
                self.render()
                self.status(f"共 {len(records)} 个文件。" + (f" {len(errors)} 个路径无法读取。" if errors else ""))
                _show_errors("读取时跳过了部分路径", errors)
            elif kind == "progress":
                job, done, total = payload
                if job == self.job:
                    self.set_progress(done, total)
                    self.status(f"正在比对内容 {done}/{total}")
            elif kind == "hash_done":
                job, groups, total = payload
                if job != self.job:
                    continue
                self.set_busy(False)
                self.set_progress(0, 0)
                if groups is None:
                    self.status("内容比对已取消。")
                    continue
                if not groups:
                    self.status("没有内容相同的文件。")
                    messagebox.showinfo("按内容", "没有发现内容相同的文件。")
                    continue
                shown = sum(len(group.files) for group in groups)
                self._apply_groups(groups, f"按内容分成 {len(groups)} 组（{shown}/{total}）。未勾选的是建议保留的一份。")
            elif kind == "hash_fail":
                job, text = payload
                if job != self.job:
                    continue
                self.set_busy(False)
                self.set_progress(0, 0)
                messagebox.showerror("按内容", text)
    except queue.Empty:
        pass
    self.root.after(80, self._poll)



