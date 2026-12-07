import { compareName, sortFiles, type FileGroup, type OrganizerFile } from "@/lib/organizer";
import { fileYear } from "@/lib/rules";

export type CustomTypeRule = { ext: string; category: string };

export const BUILTIN_TYPES: { name: string; extensions: string[] }[] = [
  {
    name: "文档",
    extensions: ["pdf", "doc", "docx", "docm", "dot", "dotx", "odt", "rtf", "txt", "text", "md", "markdown", "rst", "tex", "wps", "pages", "log", "csv", "tsv", "jsonl"],
  },
  {
    name: "表格",
    extensions: ["xls", "xlsx", "xlsm", "xlsb", "ods", "et", "numbers"],
  },
  {
    name: "演示",
    extensions: ["ppt", "pptx", "pptm", "pps", "ppsx", "odp", "dps", "key"],
  },
  {
    name: "电子书",
    extensions: ["epub", "mobi", "azw", "azw3", "azw4", "fb2", "djvu", "djv", "cbr", "cbz", "ibooks", "lit", "pdb"],
  },
  {
    name: "图片",
    extensions: ["jpg", "jpeg", "jpe", "png", "gif", "webp", "bmp", "tif", "tiff", "heic", "heif", "svg", "ico", "jfif", "avif", "psd", "ai", "eps", "sketch", "xd", "fig"],
  },
  {
    name: "原片",
    extensions: ["raw", "cr2", "cr3", "nef", "nrw", "arw", "dng", "raf", "orf", "rw2", "pef", "sr2"],
  },
  {
    name: "视频",
    extensions: ["mp4", "m4v", "mkv", "avi", "mov", "wmv", "flv", "webm", "mpeg", "mpg", "mpe", "ts", "m2ts", "rmvb", "rm", "3gp", "3g2", "vob", "f4v"],
  },
  {
    name: "音频",
    extensions: ["mp3", "flac", "wav", "aac", "m4a", "ogg", "oga", "wma", "ape", "opus", "aiff", "aif", "mid", "midi", "amr", "dsf"],
  },
  {
    name: "压缩包",
    extensions: ["zip", "rar", "7z", "tar", "gz", "tgz", "bz2", "xz", "zst", "iso", "cab", "lz", "lzma", "img"],
  },
  {
    name: "代码",
    extensions: [
      "py", "pyw", "ipynb", "js", "mjs", "cjs", "ts", "tsx", "jsx", "vue", "java", "kt", "kts", "c", "h", "cpp", "cc", "cxx", "hpp",
      "cs", "go", "rs", "rb", "php", "swift", "sh", "bash", "zsh", "ps1", "bat", "cmd", "html", "htm", "css", "scss", "less",
      "json", "xml", "yaml", "yml", "toml", "ini", "sql", "lua", "r", "dart", "pl", "scala", "hs",
    ],
  },
  {
    name: "安装包",
    extensions: ["exe", "msi", "msu", "apk", "aab", "dmg", "pkg", "deb", "rpm", "appimage", "snap", "jar", "whl"],
  },
  {
    name: "字体",
    extensions: ["ttf", "otf", "woff", "woff2", "ttc", "eot"],
  },
  {
    name: "字幕",
    extensions: ["srt", "ass", "ssa", "vtt", "sub"],
  },
  {
    name: "三维",
    extensions: ["obj", "fbx", "stl", "blend", "glb", "gltf", "3ds", "dae"],
  },
];

const EXT_PATTERN = /^[a-z0-9+#_~-]{1,16}$/;

export function builtinExtensionCount(): number {
  return BUILTIN_TYPES.reduce((sum, rule) => sum + rule.extensions.length, 0);
}

export function normalizeExt(raw: string): string {
  const ext = raw.trim().toLowerCase().replace(/^\.+/, "");
  return EXT_PATTERN.test(ext) ? ext : "";
}

export function normalizeCategory(raw: string): string {
  let cleaned = "";
  for (const char of raw) {
    const code = char.charCodeAt(0);
    cleaned += code < 32 || "<>:\"/\\|?*".includes(char) ? " " : char;
  }
  const name = cleaned.replace(/\s+/g, " ").trim().replace(/[. ]+$/g, "");
  return name.slice(0, 40);
}

export function parseCustomTypes(raw: unknown): CustomTypeRule[] {
  let data = raw;
  if (typeof raw === "string") {
    if (!raw) return [];
    try {
      data = JSON.parse(raw) as unknown;
    } catch {
      return [];
    }
  }
  if (!Array.isArray(data)) return [];
  const byExt = new Map<string, CustomTypeRule>();
  for (const item of data) {
    if (!item || typeof item !== "object") continue;
    const record = item as { ext?: unknown; category?: unknown };
    const ext = normalizeExt(String(record.ext ?? ""));
    const category = normalizeCategory(String(record.category ?? ""));
    if (ext && category) byExt.set(ext, { ext, category });
  }
  return [...byExt.values()];
}

export function buildTypeMap(custom: CustomTypeRule[]): Map<string, string> {
  const map = new Map<string, string>();
  for (const rule of BUILTIN_TYPES) {
    for (const ext of rule.extensions) map.set(ext, rule.name);
  }
  for (const rule of custom) {
    const ext = normalizeExt(rule.ext);
    const category = normalizeCategory(rule.category);
    if (ext && category) map.set(ext, category);
  }
  return map;
}

export function categoryNames(custom: CustomTypeRule[]): string[] {
  const names = BUILTIN_TYPES.map((rule) => rule.name);
  for (const rule of custom) {
    const category = normalizeCategory(rule.category);
    if (category && !names.includes(category)) names.push(category);
  }
  return names;
}

export type TypeChip = { ext: string; custom: boolean };

export function describeTypes(custom: CustomTypeRule[]): { name: string; extensions: TypeChip[] }[] {
  const customExts = new Set(custom.map((rule) => normalizeExt(rule.ext)).filter(Boolean));
  const grouped = new Map<string, TypeChip[]>();
  for (const [ext, category] of buildTypeMap(custom)) {
    const list = grouped.get(category) ?? [];
    list.push({ ext, custom: customExts.has(ext) });
    grouped.set(category, list);
  }
  const order = [...categoryNames(custom)];
  for (const name of grouped.keys()) {
    if (!order.includes(name)) order.push(name);
  }
  return order
    .filter((name) => grouped.has(name))
    .map((name) => ({
      name,
      extensions: (grouped.get(name) ?? []).sort((a, b) => compareName(a.ext, b.ext)),
    }));
}

export function groupByType(files: OrganizerFile[], custom: CustomTypeRule[], withYear = false): FileGroup[] {
  const mapping = buildTypeMap(custom);
  const order = [...categoryNames(custom), "未归类", "无扩展名"];
  const buckets = new Map<string, OrganizerFile[]>();
  for (const file of files) {
    const category = !file.ext ? "无扩展名" : (mapping.get(file.ext) ?? "未归类");
    const key = withYear ? `${category}/${fileYear(file.mtime)}` : category;
    const list = buckets.get(key);
    if (list) list.push(file);
    else buckets.set(key, [file]);
  }
  const names = [...buckets.keys()].sort((a, b) => {
    const ca = a.split("/")[0] ?? a;
    const cb = b.split("/")[0] ?? b;
    const ia = order.indexOf(ca);
    const ib = order.indexOf(cb);
    const delta = (ia === -1 ? 1000 : ia) - (ib === -1 ? 1000 : ib);
    return delta || compareName(a, b);
  });
  return names.map((name, index) => {
    const list = sortFiles(buckets.get(name) ?? [], "name");
    const label = `类型 ${name}`;
    return {
      id: `type:${index}:${name}`,
      label,
      fileIds: list.map((file) => file.id),
      keepIds: [],
    };
  });
}
