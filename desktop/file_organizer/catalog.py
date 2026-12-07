from __future__ import annotations

"""内置文件类型。和网页版 src/lib/file-types.ts 保持同一张表。"""

import re

_INVALID = re.compile("[<>:\"/\\\\|?*\\x00-\\x1f]")
_EXT_RE = re.compile(r"^[a-z0-9+#_~-]{1,16}$")
_RESERVED = {
    "CON", "PRN", "AUX", "NUL",
    *(f"COM{i}" for i in range(1, 10)),
    *(f"LPT{i}" for i in range(1, 10)),
}

BUILTIN_TYPES: tuple[tuple[str, tuple[str, ...]], ...] = (
    ("文档", ("pdf", "doc", "docx", "docm", "dot", "dotx", "odt", "rtf", "txt", "text", "md", "markdown", "rst", "tex", "wps", "pages", "log", "csv", "tsv", "jsonl")),
    ("表格", ("xls", "xlsx", "xlsm", "xlsb", "ods", "et", "numbers")),
    ("演示", ("ppt", "pptx", "pptm", "pps", "ppsx", "odp", "dps", "key")),
    ("电子书", ("epub", "mobi", "azw", "azw3", "azw4", "fb2", "djvu", "djv", "cbr", "cbz", "ibooks", "lit", "pdb")),
    ("图片", ("jpg", "jpeg", "jpe", "png", "gif", "webp", "bmp", "tif", "tiff", "heic", "heif", "svg", "ico", "jfif", "avif", "psd", "ai", "eps", "sketch", "xd", "fig")),
    ("原片", ("raw", "cr2", "cr3", "nef", "nrw", "arw", "dng", "raf", "orf", "rw2", "pef", "sr2")),
    ("视频", ("mp4", "m4v", "mkv", "avi", "mov", "wmv", "flv", "webm", "mpeg", "mpg", "mpe", "ts", "m2ts", "rmvb", "rm", "3gp", "3g2", "vob", "f4v")),
    ("音频", ("mp3", "flac", "wav", "aac", "m4a", "ogg", "oga", "wma", "ape", "opus", "aiff", "aif", "mid", "midi", "amr", "dsf")),
    ("压缩包", ("zip", "rar", "7z", "tar", "gz", "tgz", "bz2", "xz", "zst", "iso", "cab", "lz", "lzma", "img")),
    ("代码", ("py", "pyw", "ipynb", "js", "mjs", "cjs", "ts", "tsx", "jsx", "vue", "java", "kt", "kts", "c", "h", "cpp", "cc", "cxx", "hpp", "cs", "go", "rs", "rb", "php", "swift", "sh", "bash", "zsh", "ps1", "bat", "cmd", "html", "htm", "css", "scss", "less", "json", "xml", "yaml", "yml", "toml", "ini", "sql", "lua", "r", "dart", "pl", "scala", "hs")),
    ("安装包", ("exe", "msi", "msu", "apk", "aab", "dmg", "pkg", "deb", "rpm", "appimage", "snap", "jar", "whl")),
    ("字体", ("ttf", "otf", "woff", "woff2", "ttc", "eot")),
    ("字幕", ("srt", "ass", "ssa", "vtt", "sub")),
    ("三维", ("obj", "fbx", "stl", "blend", "glb", "gltf", "3ds", "dae")),
)


def normalize_ext(text: str) -> str:
    ext = text.strip().lower().lstrip(".")
    return ext if ext and _EXT_RE.fullmatch(ext) else ""


def normalize_category(text: str) -> str:
    name = _INVALID.sub(" ", text)
    name = re.sub(r"\s+", " ", name).strip().rstrip(". ")
    if name in {"未归类", "无扩展名"}:
        return ""
    return name[:40]


def type_map(custom: list[tuple[str, str]]) -> dict[str, str]:
    mapping: dict[str, str] = {}
    for name, extensions in BUILTIN_TYPES:
        for ext in extensions:
            mapping[ext] = name
    for ext, category in custom:
        clean_ext = normalize_ext(ext)
        clean_name = normalize_category(category)
        if clean_ext and clean_name:
            mapping[clean_ext] = clean_name
    return mapping

