import type { CustomTypeRule } from "@/lib/file-types";
import { parseCustomTypes } from "@/lib/file-types";
import type { SortKey } from "@/lib/organizer";
import { DEFAULT_RULES, parseRules, type OrganizerRules } from "@/lib/rules";

export type Mode = "dirs" | "flat" | "groups";
export type Dialog =
  | { kind: "settings" }
  | { kind: "rename" }
  | { kind: "confirm"; title: string; body: string; confirmLabel: string; danger?: boolean; run: () => void };

export const SETTINGS_KEY = "file-organizer-settings";

export function readSettings(): { showTime: boolean; types: CustomTypeRule[]; rules: OrganizerRules } {
try {
  const raw = localStorage.getItem(SETTINGS_KEY);
  if (!raw) return { showTime: true, types: [], rules: DEFAULT_RULES };
  const data = JSON.parse(raw) as { showTime?: unknown; types?: unknown; rules?: unknown };
  return { showTime: data.showTime !== false, types: parseCustomTypes(data.types), rules: parseRules(data.rules) };
} catch {
  return { showTime: true, types: [], rules: DEFAULT_RULES };
}
}

export const SORTS: { key: SortKey; label: string }[] = [
  { key: "name", label: "名称" },
  { key: "size", label: "大小" },
  { key: "mtime", label: "时间" },
  { key: "path", label: "路径" },
];

export function askConfirm(partial: Omit<Extract<Dialog, { kind: "confirm" }>, "kind">): Dialog {
  return { kind: "confirm", ...partial };
}

export async function digestHex(bytes: Uint8Array): Promise<string> {
const buffer = new ArrayBuffer(bytes.byteLength);
new Uint8Array(buffer).set(bytes);
const digest = await crypto.subtle.digest("SHA-256", buffer);
return [...new Uint8Array(digest)].map((byte) => byte.toString(16).padStart(2, "0")).join("");
}
