export type OrganizerRules = {
  keepOrder: string[];
  cleanCopies: boolean;
  cleanTags: boolean;
  minBytes: number;
  excludeDirs: string[];
  referencePaths: string[];
  typeWithYear: boolean;
  largeBytes: number;
  ignoreNames: string[];
};

export const DEFAULT_KEEP_ORDER = ["epub", "azw3", "mobi", "azw", "pdf", "docx", "xlsx", "png", "jpg", "mp4", "mp3", "zip", "txt"];

export const DEFAULT_EXCLUDE_DIRS = [".git", "node_modules", "__pycache__", ".venv", "venv"];

export const DEFAULT_IGNORE_NAMES = ["Thumbs.db", "desktop.ini", ".DS_Store"];

export const DEFAULT_RULES: OrganizerRules = {
  keepOrder: [...DEFAULT_KEEP_ORDER],
  cleanCopies: true,
  cleanTags: false,
  minBytes: 0,
  excludeDirs: [...DEFAULT_EXCLUDE_DIRS],
  referencePaths: [],
  typeWithYear: false,
  largeBytes: 100 * 1024 * 1024,
  ignoreNames: [...DEFAULT_IGNORE_NAMES],
};

const COPY_RE = /(?:\s*[-_]\s*|\s+)?(?:副本|复制|copy)(?:\s*[（(]\d+[）)])?$/i;
const NUMBER_RE = /\s*[（(]\d+[）)]$/;
const TAG_RE = /\s*(?:\u3010|\u005b)[^\u3011\u005d]{1,24}(?:\u3011|\u005d)$/;

export function cleanStem(stem: string, copies: boolean, tags: boolean): string {
  let current = stem.trim();
  if (!copies && !tags) return current || stem;
  let previous = "";
  while (current && current !== previous) {
    previous = current;
    if (copies) {
      current = current.replace(NUMBER_RE, "").replace(COPY_RE, "").trim();
    }
    if (tags) current = current.replace(TAG_RE, "").trim();
  }
  return current || stem;
}

export function isReferencePath(path: string, patterns: string[]): boolean {
  const parts = path.replace(/\\/g, "/").split("/").filter(Boolean);
  const folded = parts.map((part) => part.toLowerCase());
  for (const raw of patterns) {
    const token = raw.trim().replace(/\\/g, "/").replace(/^\/+|\/+$/g, "");
    if (!token) continue;
    const want = token.split("/").filter(Boolean).map((part) => part.toLowerCase());
    if (want.length === 1) {
      if (folded.includes(want[0])) return true;
      continue;
    }
    for (let index = 0; index <= folded.length - want.length; index += 1) {
      if (want.every((part, offset) => folded[index + offset] === part)) return true;
    }
  }
  return false;
}

export function keepRank(ext: string, order: string[]): number {
  const index = order.findIndex((item) => item.toLowerCase() === ext.toLowerCase());
  return index === -1 ? 1000 : index;
}

export function passesScan(path: string, size: number, rules: Pick<OrganizerRules, "minBytes" | "excludeDirs" | "ignoreNames">): boolean {
  if (size < Math.max(0, rules.minBytes)) return false;
  const base = path.split(/[/\\]/).pop()?.toLowerCase() ?? "";
  const ignored = new Set(rules.ignoreNames.map((name) => name.trim().toLowerCase()).filter(Boolean));
  if (base && ignored.has(base)) return false;
  const banned = new Set(rules.excludeDirs.map((name) => name.trim().toLowerCase()).filter(Boolean));
  if (banned.size === 0) return true;
  return !path.split(/[/\\]/).some((part) => banned.has(part.toLowerCase()));
}

export function fileYear(mtime: number): string {
  if (!mtime) return "未知年份";
  const year = new Date(mtime).getFullYear();
  return Number.isFinite(year) ? String(year) : "未知年份";
}

export function linesToList(text: string): string[] {
  const seen = new Set<string>();
  const list: string[] = [];
  for (const line of text.split(/[\n,，]/)) {
    const item = line.trim();
    if (!item) continue;
    const key = item.toLowerCase();
    if (seen.has(key)) continue;
    seen.add(key);
    list.push(item);
  }
  return list;
}

export function parseRules(raw: unknown): OrganizerRules {
  const source = raw && typeof raw === "object" ? (raw as Partial<OrganizerRules>) : {};
  const keepOrder = Array.isArray(source.keepOrder)
    ? source.keepOrder.map((item) => String(item).trim().replace(/^\.+/, "").toLowerCase()).filter((item) => /^[a-z0-9+#_~-]{1,16}$/.test(item))
    : [...DEFAULT_KEEP_ORDER];
  const excludeDirs = Array.isArray(source.excludeDirs) ? source.excludeDirs.map((item) => String(item).trim()).filter(Boolean) : [...DEFAULT_EXCLUDE_DIRS];
  const referencePaths = Array.isArray(source.referencePaths) ? source.referencePaths.map((item) => String(item).trim()).filter(Boolean) : [];
  const ignoreNames = Array.isArray(source.ignoreNames)
    ? linesToList(source.ignoreNames.map((item) => String(item)).join("\n"))
    : [...DEFAULT_IGNORE_NAMES];
  const minBytes = Number(source.minBytes);
  const largeBytes = Number(source.largeBytes);
  return {
    keepOrder: keepOrder.length > 0 ? [...new Set(keepOrder)] : [...DEFAULT_KEEP_ORDER],
    cleanCopies: source.cleanCopies !== false,
    cleanTags: source.cleanTags === true,
    minBytes: Number.isFinite(minBytes) && minBytes > 0 ? Math.floor(minBytes) : 0,
    excludeDirs,
    referencePaths,
    typeWithYear: source.typeWithYear === true,
    largeBytes: Number.isFinite(largeBytes) && largeBytes > 0 ? Math.floor(largeBytes) : DEFAULT_RULES.largeBytes,
    ignoreNames,
  };
}

/**
 * 整理模块。界面上的每个动作对应这里的一项。
 * 要加一种整理：在 organizer.ts 写分组函数，再在这份表和界面对应的处理函数里登记。
 * 扫描过滤、保留顺序、改名规则放在本文件，不写进界面。
 */
export const ORGANIZER_MODULES = [
  { id: "directory", label: "目录" },
  { id: "flat", label: "平铺" },
  { id: "extension", label: "扩展名" },
  { id: "type", label: "类型" },
  { id: "basename", label: "同名" },
  { id: "fullname", label: "全名" },
  { id: "hash", label: "内容" },
  { id: "split", label: "不重复" },
  { id: "empty", label: "空文件" },
  { id: "large", label: "大文件" },
  { id: "rename", label: "改名" },
  { id: "quarantine", label: "隔离打包" },
  { id: "preview", label: "预览" },
] as const;

export type RenameMode = "replace" | "prefix" | "suffix" | "clean" | "number" | "regex" | "date";

export type RenameRequest = {
  mode: RenameMode;
  find: string;
  replace: string;
  text: string;
  start: number;
  stripTags: boolean;
};

function splitName(name: string): { stem: string; ext: string } {
  const base = name.split(/[/\\]/).pop() ?? name;
  const dot = base.lastIndexOf(".");
  if (dot <= 0) return { stem: base, ext: "" };
  return { stem: base.slice(0, dot), ext: base.slice(dot + 1) };
}

const NAME_TOKEN = /\{(stem|ext|date|year|month|day|n)\}/g;

export function fillNameTemplate(template: string, stem: string, ext: string, index: number, mtime: number): string {
  const when = new Date(mtime || 0);
  const pad = (value: number) => String(value).padStart(2, "0");
  const values: Record<string, string> = {
    stem,
    ext,
    date: `${when.getFullYear()}-${pad(when.getMonth() + 1)}-${pad(when.getDate())}`,
    year: String(when.getFullYear()),
    month: pad(when.getMonth() + 1),
    day: pad(when.getDate()),
    n: String(index).padStart(3, "0"),
  };
  NAME_TOKEN.lastIndex = 0;
  return template.replace(NAME_TOKEN, (token, key: string) => values[key] ?? token);
}

export function renamePatternError(mode: RenameMode, find: string): string {
  if (mode !== "regex" || !find) return "";
  if (find.length > 200) return "正则最长 200 个字符。";
  try {
    new RegExp(find);
    return "";
  } catch {
    return "这不是一条有效的正则。";
  }
}

function captureGroups(rest: unknown[]): string[] {
  let end = rest.length;
  const last = rest[end - 1];
  if (last !== null && typeof last === "object") end -= 1;
  end -= 2;
  if (end < 0) return [];
  return rest.slice(0, end).map((item) => (item == null ? "" : String(item)));
}

export function folderKey(path: string | undefined, name: string): string {
  const folder = (path ?? name).replace(/\\/g, "/").split("/").slice(0, -1).join("/");
  return folder.toLowerCase();
}

export function reserveFileName(folder: string, filename: string, used: Set<string>): string {
  const dot = filename.lastIndexOf(".");
  const stem = dot > 0 ? filename.slice(0, dot) : filename;
  const ext = dot > 0 ? filename.slice(dot) : "";
  let candidate = filename;
  let n = 1;
  while (used.has(`${folder}/${candidate}`.toLowerCase())) {
    candidate = `${stem} (${n})${ext}`;
    n += 1;
  }
  used.add(`${folder}/${candidate}`.toLowerCase());
  return candidate;
}

function expandReplacement(template: string, groups: string[], stem: string, ext: string, index: number, mtime: number): string {
  const withTokens = fillNameTemplate(template, stem, ext, index, mtime);
  return withTokens.replace(/\\(\d+)|\$(\d+)/g, (_all, numbered: string | undefined, dollar: string | undefined) => {
    const at = Number(numbered ?? dollar) - 1;
    return groups[at] ?? "";
  });
}

export function safeFileName(name: string): string {
  const base = (name.split(/[/\\]/).pop() ?? "").trim();
  let cleaned = "";
  for (const char of base) {
    const code = char.charCodeAt(0);
    cleaned += code < 32 || "<>:\"/\\|?*".includes(char) ? " " : char;
  }
  return cleaned.replace(/\s+/g, " ").trim().replace(/[. ]+$/g, "");
}

export function renamePlan(
  files: { id: string; name: string; path?: string; mtime?: number }[],
  request: RenameRequest,
  taken: { path?: string; name: string }[] = [],
): { id: string; from: string; to: string }[] {
  if (renamePatternError(request.mode, request.find)) return [];
  const used = new Set<string>();
  for (const file of taken) used.add(`${folderKey(file.path, file.name)}/${file.name}`.toLowerCase());
  const plans: { id: string; from: string; to: string }[] = [];
  files.forEach((file, index) => {
    const { stem, ext } = splitName(file.name);
    const serial = (request.start || 1) + index;
    const mtime = file.mtime ?? 0;
    let nextStem = stem;
    let skip = false;
    if (request.mode === "replace") {
      if (!request.find) skip = true;
      else nextStem = stem.split(request.find).join(fillNameTemplate(request.replace, stem, ext, serial, mtime));
    } else if (request.mode === "prefix") {
      nextStem = `${fillNameTemplate(request.text, stem, ext, serial, mtime)}${stem}`;
    } else if (request.mode === "suffix") {
      nextStem = `${stem}${fillNameTemplate(request.text, stem, ext, serial, mtime)}`;
    } else if (request.mode === "clean") {
      nextStem = cleanStem(stem, true, request.stripTags);
    } else if (request.mode === "regex") {
      if (!request.find) skip = true;
      else {
        const pattern = new RegExp(request.find, "g");
        nextStem = stem.replace(pattern, (...args: unknown[]) => {
          const groups = captureGroups(args.slice(1));
          return expandReplacement(request.replace, groups, stem, ext, serial, mtime);
        });
      }
    } else if (request.mode === "date") {
      nextStem = fillNameTemplate(request.text.trim() || "{date} {stem}", stem, ext, serial, mtime);
    } else {
      const number = String(serial).padStart(3, "0");
      const head = fillNameTemplate(request.text, stem, ext, serial, mtime);
      nextStem = `${head || stem} ${number}`.trim();
    }
    const folder = folderKey(file.path, file.name);
    if (skip) {
      reserveFileName(folder, file.name, used);
      return;
    }
    nextStem = nextStem.trim() || stem;
    const filename = safeFileName(ext ? `${nextStem}.${ext}` : nextStem) || file.name;
    const candidate = reserveFileName(folder, filename, used);
    if (candidate !== file.name) plans.push({ id: file.id, from: file.name, to: candidate });
  });
  return plans;
}

export function previewText(bytes: Uint8Array): string | null {
  if (bytes.length === 0) return "（空文件）";
  const slice = bytes.subarray(0, 1600);
  for (const byte of slice) {
    if (byte === 0) return null;
  }
  const text = new TextDecoder("utf-8", { fatal: false }).decode(slice);
  return bytes.length > slice.length ? `${text}\n…` : text;
}

export async function sampleBlob(file: Blob): Promise<Uint8Array> {
  const width = 65536;
  if (file.size <= width * 2) return new Uint8Array(await file.arrayBuffer());
  const head = new Uint8Array(await file.slice(0, width).arrayBuffer());
  const tail = new Uint8Array(await file.slice(file.size - width).arrayBuffer());
  const out = new Uint8Array(head.length + tail.length);
  out.set(head, 0);
  out.set(tail, head.length);
  return out;
}
