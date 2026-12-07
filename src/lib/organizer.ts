import { cleanStem, isReferencePath, keepRank } from "@/lib/rules";

export type SortKey = "name" | "size" | "mtime" | "path" | "ext";

export type MatchOptions = {
  keepOrder: string[];
  cleanCopies: boolean;
  cleanTags: boolean;
  referencePaths: string[];
};

export type OrganizerFile = {
  id: string;
  name: string;
  path: string;
  ext: string;
  size: number;
  mtime: number;
};

export type FileGroup = {
  id: string;
  label: string;
  fileIds: string[];
  keepIds: string[];
};

/** Lower rank is kept. Same rank keeps the larger file. */
export const EBOOK_RANK: Record<string, number> = {
  epub: 1,
  azw3: 2,
  mobi: 3,
  azw: 4,
  pdf: 5,
  txt: 6,
};

const RESERVED = new Set([
  "CON",
  "PRN",
  "AUX",
  "NUL",
  "COM1",
  "COM2",
  "COM3",
  "COM4",
  "COM5",
  "COM6",
  "COM7",
  "COM8",
  "COM9",
  "LPT1",
  "LPT2",
  "LPT3",
  "LPT4",
  "LPT5",
  "LPT6",
  "LPT7",
  "LPT8",
  "LPT9",
]);

export function extensionOf(name: string): string {
  const base = name.split(/[/\\]/).pop() ?? name;
  const i = base.lastIndexOf(".");
  if (i <= 0) return "";
  return base.slice(i + 1).toLowerCase();
}

export function stemOf(name: string): string {
  const base = name.split(/[/\\]/).pop() ?? name;
  const i = base.lastIndexOf(".");
  if (i <= 0) return base;
  return base.slice(0, i);
}

export function compareName(a: string, b: string): number {
  return a.localeCompare(b, "zh-CN", { numeric: true, sensitivity: "accent" });
}

export function sortFiles<T extends OrganizerFile>(files: T[], key: SortKey, desc = false): T[] {
  const copy = [...files];
  copy.sort((a, b) => {
    let delta = 0;
    if (key === "size") delta = a.size - b.size;
    else if (key === "mtime") delta = a.mtime - b.mtime;
    else if (key === "path") delta = compareName(a.path, b.path);
    else if (key === "ext") delta = compareName(a.ext, b.ext) || compareName(a.name, b.name);
    else delta = compareName(a.name, b.name);
    if (delta === 0) delta = compareName(a.path, b.path);
    return desc ? -delta : delta;
  });
  return copy;
}

export function formatSize(n: number): string {
  if (!Number.isFinite(n) || n < 0) return "—";
  if (n < 1024) return `${n} B`;
  if (n < 1024 * 1024) return `${(n / 1024).toFixed(n < 10 * 1024 ? 1 : 0)} KB`;
  if (n < 1024 * 1024 * 1024) return `${(n / 1024 / 1024).toFixed(1)} MB`;
  return `${(n / 1024 / 1024 / 1024).toFixed(2)} GB`;
}

export function formatTime(ms: number): string {
  if (!ms) return "—";
  const d = new Date(ms);
  const p = (x: number) => String(x).padStart(2, "0");
  return `${d.getFullYear()}-${p(d.getMonth() + 1)}-${p(d.getDate())} ${p(d.getHours())}:${p(d.getMinutes())}`;
}

export function compareForKeep(a: OrganizerFile, b: OrganizerFile, options: MatchOptions): number {
  const reference = Number(isReferencePath(b.path, options.referencePaths)) - Number(isReferencePath(a.path, options.referencePaths));
  if (reference !== 0) return reference;
  const rank = keepRank(a.ext, options.keepOrder) - keepRank(b.ext, options.keepOrder);
  if (rank !== 0) return rank;
  if (a.size !== b.size) return b.size - a.size;
  if (a.name.length !== b.name.length) return a.name.length - b.name.length;
  return compareName(a.name, b.name) || compareName(a.path, b.path);
}

export function keepIdsFor(files: OrganizerFile[], options: MatchOptions): string[] {
  const refs = files.filter((file) => isReferencePath(file.path, options.referencePaths));
  if (refs.length > 0) return refs.map((file) => file.id);
  return files[0] ? [files[0].id] : [];
}

export function matchStem(name: string, options: MatchOptions): string {
  const stem = stemOf(name);
  return cleanStem(stem, options.cleanCopies, options.cleanTags);
}

export function folderFromLabel(label: string): string {
  const parts = label.split(/[/\\]/).map((part) => sanitizeFolderName(part)).filter(Boolean);
  return parts.join("/") || "未命名";
}

export function sanitizeFolderName(name: string): string {
  let cleaned = "";
  for (const char of name) {
    const code = char.charCodeAt(0);
    cleaned += code < 32 || "<>:\"/\\|?*".includes(char) ? " " : char;
  }
  let s = cleaned.replace(/\s+/g, " ").trim().replace(/[. ]+$/g, "");
  if (!s) s = "未命名";
  const head = s.split(".", 1)[0]?.toUpperCase() ?? s;
  if (RESERVED.has(head)) s = `_${s}`;
  if (s.length > 80) s = s.slice(0, 80).replace(/[. ]+$/g, "");
  return s || "未命名";
}

export function uniqueChildName(used: Set<string>, folder: string, filename: string): string {
  const dir = folder.replace(/\\/g, "/").replace(/\/+$/g, "");
  const dot = filename.lastIndexOf(".");
  const stem = dot > 0 ? filename.slice(0, dot) : filename;
  const ext = dot > 0 ? filename.slice(dot) : "";
  let candidate = `${dir}/${filename}`;
  let n = 1;
  while (used.has(candidate)) {
    candidate = `${dir}/${stem} (${n})${ext}`;
    n += 1;
  }
  used.add(candidate);
  return candidate;
}

function makeGroup(prefix: string, index: number, label: string, files: OrganizerFile[], keepIds: string[]): FileGroup {
  return {
    id: `${prefix}:${index}:${label}`,
    label,
    fileIds: files.map((f) => f.id),
    keepIds,
  };
}

export function groupByExtension(files: OrganizerFile[]): FileGroup[] {
  const map = new Map<string, OrganizerFile[]>();
  for (const file of files) {
    const key = file.ext || "无扩展名";
    const list = map.get(key);
    if (list) list.push(file);
    else map.set(key, [file]);
  }
  return [...map.keys()].sort(compareName).map((key, index) => {
    const list = sortFiles(map.get(key) ?? [], "name");
    const label = key === "无扩展名" ? "扩展名 无扩展名" : `扩展名 .${key}`;
    return makeGroup("ext", index, label, list, []);
  });
}

export function groupByBaseName(files: OrganizerFile[], options: MatchOptions): FileGroup[] {
  const map = new Map<string, OrganizerFile[]>();
  for (const file of files) {
    const key = matchStem(file.name, options);
    const list = map.get(key);
    if (list) list.push(file);
    else map.set(key, [file]);
  }
  const groups: FileGroup[] = [];
  for (const key of [...map.keys()].sort(compareName)) {
    const list = map.get(key) ?? [];
    if (list.length < 2) continue;
    list.sort((a, b) => compareForKeep(a, b, options));
    groups.push(makeGroup("base", groups.length, `重复 · ${key}`, list, keepIdsFor(list, options)));
  }
  return groups;
}

export function groupByFullName(files: OrganizerFile[]): FileGroup[] {
  const map = new Map<string, OrganizerFile[]>();
  for (const file of files) {
    const list = map.get(file.name);
    if (list) list.push(file);
    else map.set(file.name, [file]);
  }
  const groups: FileGroup[] = [];
  for (const key of [...map.keys()].sort(compareName)) {
    const list = [...(map.get(key) ?? [])].sort((a, b) => compareName(a.path, b.path));
    if (list.length < 2) continue;
    groups.push(makeGroup("full", groups.length, `同名 · ${key}`, list, [list[0].id]));
  }
  return groups;
}

export function groupByHash(files: OrganizerFile[], hashes: Map<string, string>, referencePaths: string[] = []): FileGroup[] {
  const map = new Map<string, OrganizerFile[]>();
  for (const file of files) {
    const hash = hashes.get(file.id);
    if (!hash) continue;
    const key = `${hash}:${file.size}`;
    const list = map.get(key);
    if (list) list.push(file);
    else map.set(key, [file]);
  }
  const groups: FileGroup[] = [];
  for (const list of map.values()) {
    if (list.length < 2) continue;
    list.sort((a, b) => {
      const reference = Number(isReferencePath(b.path, referencePaths)) - Number(isReferencePath(a.path, referencePaths));
      if (reference !== 0) return reference;
      return a.name.length - b.name.length || a.mtime - b.mtime || compareName(a.path, b.path);
    });
    const refs = list.filter((file) => isReferencePath(file.path, referencePaths));
    groups.push(makeGroup("hash", groups.length, `内容相同 · ${formatSize(list[0].size)}`, list, refs.length > 0 ? refs.map((file) => file.id) : [list[0].id]));
  }
  groups.sort((a, b) => compareName(a.label, b.label) || compareName(a.id, b.id));
  return groups;
}

export function groupNonOverlapping(files: OrganizerFile[], options: MatchOptions): FileGroup[] {
  const map = new Map<string, OrganizerFile[]>();
  for (const file of sortFiles(files, "name")) {
    const key = matchStem(file.name, options);
    const list = map.get(key);
    if (list) list.push(file);
    else map.set(key, [file]);
  }
  if (map.size === 0) return [];
  let width = 0;
  for (const list of map.values()) width = Math.max(width, list.length);
  const buckets: OrganizerFile[][] = Array.from({ length: width }, () => []);
  for (const stem of [...map.keys()].sort(compareName)) {
    for (const [index, file] of (map.get(stem) ?? []).entries()) buckets[index]?.push(file);
  }
  return buckets
    .filter((list) => list.length > 0)
    .map((list, index) => makeGroup("split", index, `第 ${index + 1} 组`, list, []));
}

export function groupByDirectory(files: OrganizerFile[]): FileGroup[] {
  const map = new Map<string, OrganizerFile[]>();
  for (const file of files) {
    const parts = file.path.split(/[/\\]/);
    const dir = parts.length > 1 ? parts.slice(0, -1).join("/") : "（所选文件夹）";
    const list = map.get(dir);
    if (list) list.push(file);
    else map.set(dir, [file]);
  }
  return [...map.keys()].sort(compareName).map((dir, index) => {
    const list = sortFiles(map.get(dir) ?? [], "name");
    return makeGroup("dir", index, dir, list, []);
  });
}

export function groupEmpty(files: OrganizerFile[]): FileGroup[] {
  const list = sortFiles(files.filter((file) => file.size === 0), "path");
  if (list.length === 0) return [];
  return [makeGroup("empty", 0, "空文件", list, [])];
}

export function groupLarge(files: OrganizerFile[], minBytes: number): FileGroup[] {
  const list = [...files.filter((file) => file.size >= minBytes)].sort((a, b) => b.size - a.size || compareName(a.path, b.path));
  if (list.length === 0) return [];
  return [makeGroup("large", 0, `大文件 · 不少于 ${formatSize(minBytes)}`, list, list.map((file) => file.id))];
}

export function filesNeedingHash<T extends OrganizerFile>(files: T[]): T[] {
  const bySize = new Map<number, T[]>();
  for (const file of files) {
    const list = bySize.get(file.size);
    if (list) list.push(file);
    else bySize.set(file.size, [file]);
  }
  const need: T[] = [];
  for (const list of bySize.values()) {
    if (list.length > 1) need.push(...list);
  }
  return need;
}
