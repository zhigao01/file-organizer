import type { WorkFile } from "@/lib/demo-library";
import { groupByType } from "@/lib/file-types";
import {
  extensionOf,
  filesNeedingHash,
  groupByBaseName,
  groupByExtension,
  groupByFullName,
  groupByHash,
  groupNonOverlapping,
  type FileGroup,
  type SortKey,
} from "@/lib/organizer";
import { sampleBlob } from "@/lib/rules";
import { digestHex } from "./shared";
import type { OrganizerModel } from "./use-model";

export function useClassifyActions(model: OrganizerModel) {
  const {
    selected, byId, filtered, setNote, setGroups, setMode, setChecked, setCheckedOnly, setLimit,
    rules, customTypes, abortRef, setBusy, setProgress, files, source, setFiles, setSource,
    setQuery, setExtFilter, toggleAllRef, visibleIds, allOn, sortKey, setSortKey, setSortDesc,
  } = model;

  function targets(): WorkFile[] {
    if (selected.length > 0) return selected.map((id) => byId.get(id)).filter((file): file is WorkFile => Boolean(file));
    return filtered;
  }

  function applyGroups(next: FileGroup[], message: string, selectNonKeep = true) {
    const marks = new Set<string>();
    if (selectNonKeep) {
      for (const group of next) {
        const keep = new Set(group.keepIds);
        for (const id of group.fileIds) if (!keep.has(id)) marks.add(id);
      }
    }
    setGroups(next);
    setMode("groups");
    setChecked(marks);
    const total = next.reduce((sum, group) => sum + group.fileIds.length, 0);
    const onlyChecked = selectNonKeep && marks.size > 0 && marks.size < total;
    setCheckedOnly(onlyChecked);
    setNote(onlyChecked ? `${message} 现在只显示已勾选的文件，再点「只看已勾选」可看全部。` : message);
    setLimit(240);
  }

  function showDirs() {
    setMode("dirs");
    setGroups(null);
    setChecked(new Set());
    setCheckedOnly(false);
    setNote("按所在文件夹浏览。勾选后再分类，会只处理勾选的文件。");
    setLimit(240);
  }

  function showFlat() {
    setMode("flat");
    setGroups(null);
    setCheckedOnly(false);
    setNote("已平铺当前列表。");
    setLimit(240);
  }

  function setSort(key: SortKey) {
    if (key === sortKey) setSortDesc((value) => !value);
    else {
      setSortKey(key);
      setSortDesc(key === "size" || key === "mtime");
    }
  }

  function toggleOne(id: string) {
    setChecked((prev) => {
      const next = new Set(prev);
      if (next.has(id)) next.delete(id);
      else next.add(id);
      return next;
    });
  }

  function setMany(ids: string[], on: boolean) {
    setChecked((prev) => {
      const next = new Set(prev);
      for (const id of ids) {
        if (on) next.add(id);
        else next.delete(id);
      }
      return next;
    });
  }

  function toggleAllVisible() {
    setMany(visibleIds, !allOn);
  }
  toggleAllRef.current = toggleAllVisible;

  function loadFiles(next: WorkFile[], label: string) {
    abortRef.current?.abort();
    setFiles(next);
    setSource(label);
    setMode("dirs");
    setGroups(null);
    setChecked(new Set());
    setQuery("");
    setExtFilter(null);
    setCheckedOnly(false);
    setLimit(240);
    setBusy(null);
    setProgress(null);
    setNote(next.length ? `已载入 ${next.length} 个文件。分类和打包都在这台设备上完成。` : "这个文件夹里没有文件。");
  }

  function onPick(list: FileList | null, asDirectory: boolean) {
    if (!list || list.length === 0) return;
    const next: WorkFile[] = [];
    let rootName = "已选文件";
    for (const file of Array.from(list)) {
      const rel = (file.webkitRelativePath || file.name).replace(/\\/g, "/");
      if (asDirectory && next.length === 0) rootName = rel.split("/")[0] || file.name;
      const id = `${rel}::${file.size}::${file.lastModified}::${next.length}`;
      next.push({
        id,
        name: file.name,
        path: rel,
        ext: extensionOf(file.name),
        size: file.size,
        mtime: file.lastModified,
        getBytes: async () => new Uint8Array(await file.arrayBuffer()),
        getSample: async () => sampleBlob(file),
        getPreview: async () => new Uint8Array(await file.slice(0, 1600).arrayBuffer()),
      });
    }
    if (!asDirectory && files.length > 0 && source !== "示例书库") {
      const merged = [...files];
      const seen = new Set(merged.map((file) => file.path + ":" + file.size));
      let added = 0;
      for (const file of next) {
        const key = file.path + ":" + file.size;
        if (seen.has(key)) continue;
        seen.add(key);
        merged.push(file);
        added += 1;
      }
      loadFiles(merged, source);
      setNote(added ? `已加入 ${added} 个文件。` : "这些文件已经在列表里。");
      return;
    }
    loadFiles(next, rootName);
  }

  function classify(kind: "ext" | "base" | "full" | "split") {
    const chosen = targets();
    if (chosen.length === 0) {
      setNote("没有可分类的文件。");
      return;
    }
    const scope = selected.length > 0 ? "已勾选的文件" : "当前列表的全部文件";
    if (kind === "ext") {
      const next = groupByExtension(chosen);
      applyGroups(next, `按扩展名分成 ${next.length} 组（${scope}）。保存时会把勾选的文件放进对应文件夹。`);
      return;
    }
    if (kind === "base") {
      const next = groupByBaseName(chosen, rules);
      if (next.length === 0) {
        setNote("没有名称重复的文件。比较前会按设置去掉「副本」和 (1)；扩展名不同也算同一组。");
        return;
      }
      const shown = next.reduce((sum, group) => sum + group.fileIds.length, 0);
      applyGroups(
        next,
        `按名称分成 ${next.length} 组，隐藏 ${chosen.length - shown} 个无重复文件。未勾选的是建议保留的一份：先看参考路径，再按设置里的扩展名顺序，同一种格式留更大的。`,
      );
      return;
    }
    if (kind === "full") {
      const next = groupByFullName(chosen);
      if (next.length === 0) {
        setNote("没有完全同名的文件。");
        return;
      }
      const shown = next.reduce((sum, group) => sum + group.fileIds.length, 0);
      applyGroups(next, `按全名分成 ${next.length} 组，隐藏 ${chosen.length - shown} 个无重名文件。每组第一份不勾选。`);
      return;
    }
    const next = groupNonOverlapping(chosen, rules);
    applyGroups(next, `已拆成 ${next.length} 组。每一组里，同一个基本名只出现一次。勾选某一组后可以单独打包。`, false);
  }

  function classifyType() {
    const chosen = targets();
    if (chosen.length === 0) {
      setNote("没有可分类的文件。");
      return;
    }
    const scope = selected.length > 0 ? "已勾选的文件" : "当前列表的全部文件";
    const next = groupByType(chosen, customTypes, rules.typeWithYear);
    const unknown = next.find((group) => group.label.startsWith("类型 未归类"));
    const extra = unknown ? `有 ${unknown.fileIds.length} 个文件的扩展名还没归类，可以在设置里补上。` : rules.typeWithYear ? "已按类型和修改年份分成子文件夹。" : "保存时会按类型放进对应文件夹。";
    applyGroups(next, `按类型分成 ${next.length} 组（${scope}）。${extra}`);
  }

  async function classifyHash() {
    const chosen = targets();
    if (chosen.length < 2) {
      setNote("至少需要两个文件才能比对内容。");
      return;
    }
    const need = filesNeedingHash(chosen);
    if (need.length < 2) {
      setNote("没有大小相同的文件，因此不可能是内容重复。");
      return;
    }
    abortRef.current?.abort();
    const controller = new AbortController();
    abortRef.current = controller;
    setBusy("正在比对内容");
    setProgress({ done: 0, total: need.length });
    try {
      const sampleHashes = new Map<string, string>();
      for (let index = 0; index < need.length; index += 1) {
        if (controller.signal.aborted) return;
        const file = need[index];
        sampleHashes.set(file.id, await digestHex(await file.getSample()));
        if (controller.signal.aborted) return;
        setProgress({ done: index + 1, total: need.length });
        await new Promise((resolve) => setTimeout(resolve, 0));
      }
      const buckets = new Map<string, WorkFile[]>();
      for (const file of need) {
        const key = `${file.size}:${sampleHashes.get(file.id) ?? ""}`;
        const list = buckets.get(key);
        if (list) list.push(file);
        else buckets.set(key, [file]);
      }
      const fullNeed = [...buckets.values()].filter((list) => list.length > 1).flat();
      if (fullNeed.length < 2) {
        setNote("大小相同，但文件开头和结尾不同。");
        return;
      }
      setProgress({ done: 0, total: fullNeed.length });
      const hashes = new Map<string, string>();
      for (let index = 0; index < fullNeed.length; index += 1) {
        if (controller.signal.aborted) return;
        const file = fullNeed[index];
        hashes.set(file.id, await digestHex(await file.getBytes()));
        if (controller.signal.aborted) return;
        setProgress({ done: index + 1, total: fullNeed.length });
        await new Promise((resolve) => setTimeout(resolve, 0));
      }
      const next = groupByHash(chosen, hashes, rules.referencePaths);
      if (next.length === 0) {
        setNote("大小相同，但内容都不同。");
        return;
      }
      const shown = next.reduce((sum, group) => sum + group.fileIds.length, 0);
      applyGroups(next, `按内容分成 ${next.length} 组（${shown} 个文件）。先比对首尾，只有可能相同的才计算完整内容。每组保留名字较短、修改较早的一份。`);
    } catch (error) {
      if (!controller.signal.aborted) setNote(error instanceof Error ? error.message : "比对失败");
    } finally {
      if (abortRef.current === controller) {
        setBusy(null);
        setProgress(null);
      }
    }
  }
  return {
    targets, applyGroups, showDirs, showFlat, setSort, toggleOne, setMany, toggleAllVisible,
    loadFiles, onPick, classify, classifyType, classifyHash,
  };
}
