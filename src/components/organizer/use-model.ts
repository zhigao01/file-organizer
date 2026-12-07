import { useEffect, useMemo, useRef, useState } from "react";
import { createDemoLibrary, type WorkFile } from "@/lib/demo-library";
import { buildTypeMap, type CustomTypeRule } from "@/lib/file-types";
import { groupByDirectory, sortFiles, type FileGroup, type SortKey } from "@/lib/organizer";
import { DEFAULT_RULES, passesScan, type OrganizerRules } from "@/lib/rules";
import { readSettings, SETTINGS_KEY, type Dialog, type Mode } from "./shared";

export function useOrganizerModel() {
  const [files, setFiles] = useState<WorkFile[]>(() => createDemoLibrary());
  const [source, setSource] = useState("示例书库");
  const [mode, setMode] = useState<Mode>("dirs");
  const [groups, setGroups] = useState<FileGroup[] | null>(null);
  const [checked, setChecked] = useState<Set<string>>(() => new Set());
  const [sortKey, setSortKey] = useState<SortKey>("name");
  const [sortDesc, setSortDesc] = useState(false);
  const [query, setQuery] = useState("");
  const [extFilter, setExtFilter] = useState<string | null>(null);
  const [checkedOnly, setCheckedOnly] = useState(false);
  const [busy, setBusy] = useState<string | null>(null);
  const [progress, setProgress] = useState<{ done: number; total: number } | null>(null);
  const [note, setNote] = useState("示例数据只在这次打开的页面里，用来试用分类和改名，不会上传。");
  const [dialog, setDialog] = useState<Dialog | null>(null);
  const [limit, setLimit] = useState(240);
  const [showTime, setShowTime] = useState(false);
  const [customTypes, setCustomTypes] = useState<CustomTypeRule[]>([]);
  const [rules, setRules] = useState<OrganizerRules>(DEFAULT_RULES);
  const [settingsReady, setSettingsReady] = useState(false);
  const [preview, setPreview] = useState<{ id: string; text: string } | null>(null);
  const dirRef = useRef<HTMLInputElement>(null);
  const fileRef = useRef<HTMLInputElement>(null);
  const searchRef = useRef<HTMLInputElement>(null);
  const abortRef = useRef<AbortController | null>(null);
  const toggleAllRef = useRef<() => void>(() => {});

  useEffect(() => {
    dirRef.current?.setAttribute("webkitdirectory", "");
    const stored = readSettings();
    setCustomTypes(stored.types);
    setRules(stored.rules);
    setShowTime(stored.showTime);
    setSettingsReady(true);
    const pending = abortRef;
    return () => pending.current?.abort();
  }, []);

  useEffect(() => {
    if (!settingsReady) return;
    try {
      localStorage.setItem(SETTINGS_KEY, JSON.stringify({ showTime, types: customTypes, rules }));
    } catch {
      /* private browsing */
    }
  }, [settingsReady, showTime, customTypes, rules]);

  useEffect(() => {
    const onKey = (event: KeyboardEvent) => {
      const target = event.target as HTMLElement | null;
      const typing = target?.tagName === "INPUT" || target?.tagName === "TEXTAREA";
      if ((event.ctrlKey || event.metaKey) && event.key.toLowerCase() === "a" && !typing) {
        event.preventDefault();
        toggleAllRef.current();
      }
      if ((event.ctrlKey || event.metaKey) && event.key.toLowerCase() === "f") {
        event.preventDefault();
        searchRef.current?.focus();
        searchRef.current?.select();
      }
      if (event.key === "Escape") {
        abortRef.current?.abort();
        setDialog(null);
      }
    };
    window.addEventListener("keydown", onKey);
    return () => window.removeEventListener("keydown", onKey);
  }, []);

  const byId = useMemo(() => new Map(files.map((file) => [file.id, file])), [files]);
  const eligible = useMemo(() => files.filter((file) => passesScan(file.path, file.size, rules)), [files, rules]);

  const searched = useMemo(() => {
    const q = query.trim().toLowerCase();
    if (!q) return eligible;
    return eligible.filter((file) => file.name.toLowerCase().includes(q) || file.path.toLowerCase().includes(q));
  }, [eligible, query]);

  const filtered = useMemo(() => {
    const matched = extFilter ? searched.filter((file) => (file.ext || "无扩展名") === extFilter) : searched;
    if (!checkedOnly) return matched;
    return matched.filter((file) => checked.has(file.id));
  }, [checked, checkedOnly, extFilter, searched]);

  const view = useMemo(() => {
    const allowed = new Set(filtered.map((file) => file.id));
    let sourceGroups: FileGroup[];
    if (mode === "groups" && groups) {
      sourceGroups = groups
        .map((group) => ({ ...group, fileIds: group.fileIds.filter((id) => allowed.has(id)) }))
        .filter((group) => group.fileIds.length > 0);
    } else if (mode === "dirs") {
      sourceGroups = groupByDirectory(filtered);
    } else {
      sourceGroups = [{ id: "flat", label: "", fileIds: filtered.map((file) => file.id), keepIds: [] }];
    }
    return sourceGroups.map((group) => {
      const rows = sortFiles(
        group.fileIds.map((id) => byId.get(id)).filter((file): file is WorkFile => Boolean(file)),
        sortKey,
        sortDesc,
      );
      return { ...group, fileIds: rows.map((file) => file.id) };
    });
  }, [byId, filtered, groups, mode, sortDesc, sortKey]);

  const visibleIds = useMemo(() => view.flatMap((group) => group.fileIds), [view]);
  const selected = useMemo(() => visibleIds.filter((id) => checked.has(id)), [checked, visibleIds]);
  const selectedBytes = selected.reduce((sum, id) => sum + (byId.get(id)?.size ?? 0), 0);
  const allOn = visibleIds.length > 0 && selected.length === visibleIds.length;

  const extPills = useMemo(() => {
    const counts = new Map<string, number>();
    for (const file of searched) {
      const key = file.ext || "无扩展名";
      counts.set(key, (counts.get(key) ?? 0) + 1);
    }
    const ranked = [...counts.entries()].sort((a, b) => b[1] - a[1] || a[0].localeCompare(b[0], "zh-CN"));
    if (extFilter && !ranked.some(([ext]) => ext === extFilter)) ranked.unshift([extFilter, 0]);
    return ranked.slice(0, 16);
  }, [extFilter, searched]);

  const unknownExts = useMemo(() => {
    const mapping = buildTypeMap(customTypes);
    const counts = new Map<string, number>();
    for (const file of eligible) {
      if (file.ext && !mapping.has(file.ext)) counts.set(file.ext, (counts.get(file.ext) ?? 0) + 1);
    }
    return [...counts.entries()].sort((a, b) => b[1] - a[1] || a[0].localeCompare(b[0]));
  }, [customTypes, eligible]);

  let remaining = limit;
  const sections = view.flatMap((group) => {
    const total = group.fileIds.length;
    const fileIds = group.fileIds.slice(0, Math.max(remaining, 0));
    remaining -= fileIds.length;
    if (fileIds.length === 0) return [];
    return [{ ...group, fileIds, total }];
  });
  const hiddenByLimit = Math.max(0, visibleIds.length - limit);
  return {
    files, setFiles, source, setSource, mode, setMode, groups, setGroups, checked, setChecked,
    sortKey, setSortKey, sortDesc, setSortDesc, query, setQuery, extFilter, setExtFilter,
    checkedOnly, setCheckedOnly, busy, setBusy, progress, setProgress, note, setNote, dialog, setDialog,
    limit, setLimit, showTime, setShowTime, customTypes, setCustomTypes, rules, setRules,
    settingsReady, setSettingsReady, preview, setPreview, dirRef, fileRef, searchRef, abortRef, toggleAllRef,
    byId, eligible, searched, filtered, view, visibleIds, selected, selectedBytes, allOn, extPills,
    unknownExts, sections, hiddenByLimit,
  };
}

export type OrganizerModel = ReturnType<typeof useOrganizerModel>;
