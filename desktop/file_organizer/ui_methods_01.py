"""FileOrganizerUI 的一部分方法。由 ui.py 在导入时装到类上。"""

def __init__(self) -> None:
    self.root = tk.Tk()
    self.root.title("文件整理器")
    self.root.geometry("1040x680")
    self.root.minsize(760, 480)
    picked = self._pick_font()
    if isinstance(picked, str):
        low = picked.casefold()
        self.font_name = picked
        self.font_has_zh = any(hint in low for hint in ("cjk", "source han", "wqy", "wenquanyi", "hei", "pingfang", "yahei", "uming", "ukai", "droid sans fallback"))
    else:
        self.font_name, self.font_has_zh = picked
    self._apply_theme()
    self.records: list[FileRecord] = []
    self.by_id: dict[str, FileRecord] = {}
    self.groups: list[Group] | None = None
    self.view = "dirs"
    self.checked: set[str] = set()
    self.root_path: Path | None = None
    self.sort_key = "name"
    self.sort_desc = False
    self.settings = load_settings()
    self.ext_filter = ""
    self.checked_only = False
    self.query_var = tk.StringVar()
    self.hidden_var = tk.BooleanVar(value=self.settings.include_hidden)
    self.settings_win = None
    self.status_var = tk.StringVar(value="打开一个文件夹开始整理。")
    if self.font_has_zh and not self.font_ready:
        self.status_var.set(f"Tk did not load font {self.font_name}")
    self.count_var = tk.StringVar(value="未打开文件夹")
    self.busy = False
    self.job = 0
    self.cancel_event = threading.Event()
    self.queue: queue.Queue = queue.Queue()
    self.undo_stack: list[tuple[str, list[tuple[Path, Path]], list[Path]]] = []
    self.row_meta: dict[str, tuple] = {}
    self.suspend_poll = False
    self._build()
    self.query_var.trace_add("write", lambda *_args: self.render())
    self.root.after(80, self._poll)
    self.root.protocol("WM_DELETE_WINDOW", self.on_quit)
    self._bind_keys()
    missing = []
    if _lazy_pinyin is None:
        missing.append("pypinyin")
    if _xxhash is None:
        missing.append("xxhash")
    if _send2trash is None:
        missing.append("send2trash")
    if missing:
        self.status_var.set("未安装 " + "、".join(missing) + "，已降级运行。可执行 pip install " + " ".join(missing))
    last = Path(self.settings.last_folder) if self.settings.last_folder else None
    if last is not None and last.is_dir():
        self.root.after(200, lambda folder=last: self.open_folder(folder))

def run(self) -> None:
    self.root.mainloop()

def _font_actual(self, family: str) -> str:
    try:
        got = tkfont.Font(root=self.root, family=family, size=10).actual().get("family", "")
    except tk.TclError:
        return ""
    return str(got or "")

def _pick_font(self) -> tuple[str, bool]:
    self.font_ready = False
    names = [name for name in BUNDLED_FAMILIES if name]
    if BUNDLED_FAMILY and BUNDLED_FAMILY not in names:
        names.insert(0, BUNDLED_FAMILY)
    if not names:
        return "TkDefaultFont", False
    listed = {item.casefold(): item for item in tkfont.families(self.root)}
    ordered: list[str] = []
    for name in names:
        found = listed.get(name.casefold())
        if found and found not in ordered:
            ordered.append(found)
    for name in names:
        if name not in ordered:
            ordered.append(name)
    latin = {"dejavu sans", "noto sans", "liberation sans", "sans", "tkdefaultfont", "helvetica", "arial"}
    for name in ordered:
        actual = self._font_actual(name)
        low = actual.casefold()
        if low and low not in latin and any(low == item.casefold() or item.casefold() in low or low in item.casefold() for item in names):
            self.font_ready = True
            return actual, True
    return ordered[0], True

def _apply_theme(self) -> None:
    paper, card, ink, muted = "#efeae0", "#fbf8f3", "#221e1a", "#6f675e"
    line, pine, pine_deep, mist = "#ddd4c6", "#1f5c40", "#143d2b", "#e5efe8"
    self.colors = {
        "paper": paper, "card": card, "ink": ink, "muted": muted,
        "line": line, "pine": pine, "keeper": "#f3e6d4",
    }
    style = ttk.Style(self.root)
    if "clam" in style.theme_names():
        style.theme_use("clam")
    self.root.configure(bg=paper)
    if self.font_has_zh and self.font_name and self.font_name != "TkDefaultFont":
        safe = self.font_name.replace("\\", "\\\\").replace("{", "").replace("}", "")
        self.root.option_add("*Font", "{" + safe + "} 10")
        for named, size, weight in (
            ("TkDefaultFont", 10, "normal"),
            ("TkTextFont", 10, "normal"),
            ("TkHeadingFont", 10, "bold"),
            ("TkMenuFont", 10, "normal"),
            ("TkCaptionFont", 11, "bold"),
            ("TkTooltipFont", 9, "normal"),
        ):
            try:
                tkfont.nametofont(named).configure(family=self.font_name, size=size, weight=weight)
            except tk.TclError:
                pass
    font = (self.font_name, 10)
    bold = (self.font_name, 10, "bold")
    title = (self.font_name, 18, "bold")
    self.fonts = {"body": font, "bold": bold, "title": title}
    style.configure(".", background=paper, foreground=ink, font=font)
    style.configure("TFrame", background=paper)
    style.configure("Card.TFrame", background=card)
    style.configure("TLabel", background=paper, foreground=ink, font=font)
    style.configure("Muted.TLabel", background=paper, foreground=muted, font=font)
    style.configure("Title.TLabel", background=paper, foreground=ink, font=title)
    style.configure("TButton", padding=(10, 6), font=font, background=card, foreground=ink, bordercolor=line)
    style.map("TButton", background=[("active", mist), ("disabled", line)])
    style.configure("Primary.TButton", padding=(12, 6), background=pine, foreground="#fbf8f3", bordercolor=pine, font=bold)
    style.map("Primary.TButton", background=[("active", pine_deep), ("disabled", line)], foreground=[("disabled", muted)])
    style.configure("Danger.TButton", padding=(10, 6), background="#8e342c", foreground="#fbf8f3", bordercolor="#8e342c")
    style.map("Danger.TButton", background=[("active", "#6f2822")])
    style.configure("TCheckbutton", background=paper, foreground=ink, font=font)
    style.configure("TEntry", fieldbackground=card, foreground=ink, bordercolor=line, lightcolor=line, darkcolor=line)
    style.configure("Treeview", background=card, fieldbackground=card, foreground=ink, rowheight=32, borderwidth=0, font=font)
    style.configure("Treeview.Heading", background=paper, foreground=ink, font=bold, relief="flat")
    style.map("Treeview", background=[("selected", mist)], foreground=[("selected", ink)])
    style.configure("Pine.Horizontal.TProgressbar", background=pine, troughcolor=line, borderwidth=0, thickness=8)
    style.configure("Vertical.TScrollbar", background=card, troughcolor=paper, arrowcolor=ink, bordercolor=paper)

