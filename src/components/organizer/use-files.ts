import type { WorkFile } from "@/lib/demo-library";
import { extensionOf, folderFromLabel, formatSize, groupEmpty, groupLarge, uniqueChildName, type FileGroup } from "@/lib/organizer";
import { previewText } from "@/lib/rules";
import { downloadZip, type ZipEntry } from "@/lib/zip-store";
import { askConfirm } from "./shared";
import type { OrganizerModel } from "./use-model";

export function useFileActions(
  model: OrganizerModel,
  targets: () => WorkFile[],
  applyGroups: (next: FileGroup[], message: string, selectNonKeep?: boolean) => void,
) {
  const {
    selected, byId, setNote, setBusy, setProgress, view, rules, preview, setPreview,
    setFiles, setGroups, setMode, setCheckedOnly, setChecked, setDialog, progress,
  } = model;

  async function pack(byGroup: boolean) {
    const ids = selected;
    if (ids.length === 0) {
      setNote("先勾选要打包的文件。");
      return;
    }
    const bytesTotal = ids.reduce((sum, id) => sum + (byId.get(id)?.size ?? 0), 0);
    if (bytesTotal > 180 * 1024 * 1024) {
      setNote("选中内容超过 180 MB，浏览器打包可能很慢或失败。桌面版更适合大批量移动。");
      return;
    }
    setBusy("正在打包");
    setProgress({ done: 0, total: ids.length });
    try {
      const used = new Set<string>();
      const entries: ZipEntry[] = [];
      const chosen = new Set(ids);
      if (byGroup) {
        for (const group of view) {
            const folder = folderFromLabel(group.label || "已选文件");
          for (const id of group.fileIds) {
            if (!chosen.has(id)) continue;
            const file = byId.get(id);
            if (!file) continue;
            const data = await file.getBytes();
            entries.push({ path: uniqueChildName(used, folder, file.name), data });
            setProgress({ done: entries.length, total: ids.length });
          }
        }
      } else {
        for (const id of ids) {
          const file = byId.get(id);
          if (!file) continue;
          const data = await file.getBytes();
          const safe = file.path.replace(/^[\\/]+/, "") || file.name;
          let path = safe;
          let n = 1;
          while (used.has(path)) {
            const dot = file.name.lastIndexOf(".");
            const stem = dot > 0 ? file.name.slice(0, dot) : file.name;
            const ext = dot > 0 ? file.name.slice(dot) : "";
            path = `${stem} (${n})${ext}`;
            n += 1;
          }
          used.add(path);
          entries.push({ path, data });
          setProgress({ done: entries.length, total: ids.length });
        }
      }
      if (entries.length === 0) {
        setNote("没有可打包的文件。");
        return;
      }
      downloadZip(entries, byGroup ? "文件整理-按分组.zip" : "文件整理-原路径.zip");
      setNote(`已开始下载，共 ${entries.length} 个文件。压缩包不会改动原始文件。`);
    } catch (error) {
      setNote(error instanceof Error ? error.message : "打包失败");
    } finally {
      setBusy(null);
      setProgress(null);
    }
  }

  function classifyEmpty() {
    const next = groupEmpty(targets());
    if (next.length === 0) {
      setNote("当前列表里没有 0 字节的空文件。如果设置了最小体积，空文件会被排除在列表之外。");
      return;
    }
    applyGroups(next, `找到 ${next[0].fileIds.length} 个空文件，已全部勾选。`);
  }

  function classifyLarge() {
    const next = groupLarge(targets(), rules.largeBytes);
    if (next.length === 0) {
      setNote(`没有达到 ${formatSize(rules.largeBytes)} 的文件。可以在设置里调低「大文件」的门槛。`);
      return;
    }
    applyGroups(next, `列出 ${next[0].fileIds.length} 个不小于 ${formatSize(rules.largeBytes)} 的文件。默认不勾选，避免误删。`, false);
  }

  async function showPreview(id: string) {
    const file = byId.get(id);
    if (!file) return;
    if (preview?.id === id) {
      setPreview(null);
      return;
    }
    try {
      const text = previewText(await file.getPreview());
      setPreview({ id, text: text ?? "这不是纯文本。浏览器不能打开磁盘上的程序；桌面版可以双击用系统程序打开。" });
    } catch (error) {
      setPreview({ id, text: error instanceof Error ? error.message : "无法预览" });
    }
  }

  function applyRename(plans: { id: string; to: string }[]) {
    if (plans.length === 0) {
      setNote("没有需要修改的文件名。");
      return;
    }
    const byPlan = new Map(plans.map((item) => [item.id, item.to]));
    setFiles((prev) =>
      prev.map((file) => {
        const nextName = byPlan.get(file.id);
        if (!nextName) return file;
        const parts = file.path.split("/");
        parts[parts.length - 1] = nextName;
        return { ...file, name: nextName, path: parts.join("/"), ext: extensionOf(nextName) };
      }),
    );
    setGroups(null);
    setMode("flat");
    setPreview(null);
    setNote(`已在列表里改了 ${plans.length} 个文件名。浏览器碰不到硬盘；打包时会用新名字。桌面版才会真正改磁盘上的名字。`);
  }

  function duplicateSelected() {
    if (selected.length === 0) {
      setNote("先勾选要复制的文件。浏览器会在列表里加一份，原文件还在；桌面版会复制到你选的文件夹。");
      return;
    }
    const chosen = selected;
    setFiles((prev) => {
      const used = new Set(prev.map((file) => file.path.toLowerCase()));
      const added: WorkFile[] = [];
      chosen.forEach((id, index) => {
        const file = prev.find((item) => item.id === id);
        if (!file) return;
        const dot = file.name.lastIndexOf(".");
        const stem = dot > 0 ? file.name.slice(0, dot) : file.name;
        const ext = dot > 0 ? file.name.slice(dot) : "";
        const dir = file.path.includes("/") ? file.path.slice(0, file.path.lastIndexOf("/")) : "";
        let name = "";
        let path = "";
        let n = 0;
        do {
          n += 1;
          const suffix = n === 1 ? " 副本" : ` 副本 (${n})`;
          name = `${stem}${suffix}${ext}`;
          path = dir ? `${dir}/${name}` : name;
        } while (used.has(path.toLowerCase()));
        used.add(path.toLowerCase());
        added.push({ ...file, id: `${file.id}::copy::${index}::${n}`, name, path, ext: extensionOf(name) });
      });
      return [...prev, ...added];
    });
    setCheckedOnly(false);
    setMode("flat");
    setGroups(null);
    setNote(`已在列表中复制 ${chosen.length} 个文件，原来的还在。打包会带上这些副本。`);
  }

  async function packQuarantine() {
    const ids = selected;
    if (ids.length === 0) {
      setNote("先勾选要隔离的文件。浏览器会把它们打进「_Duplicates」文件夹，不会删除原文件。");
      return;
    }
    setBusy("正在打包隔离副本");
    setProgress({ done: 0, total: ids.length });
    try {
      const used = new Set<string>();
      const entries: ZipEntry[] = [];
      for (const id of ids) {
        const file = byId.get(id);
        if (!file) continue;
        const data = await file.getBytes();
        entries.push({ path: uniqueChildName(used, "_Duplicates", file.name), data });
        setProgress({ done: entries.length, total: ids.length });
      }
      if (entries.length === 0) return;
      downloadZip(entries, "文件整理-隔离.zip");
      setNote(`已把 ${entries.length} 个文件打包到 _Duplicates。原始文件还在。桌面版会把它们移动到所选文件夹下的 _Duplicates。`);
    } catch (error) {
      setNote(error instanceof Error ? error.message : "打包失败");
    } finally {
      setBusy(null);
      setProgress(null);
    }
  }

  function removeSelected() {
    if (selected.length === 0) {
      setNote("先勾选要从列表里移出的文件。这不会删除磁盘上的原文件。");
      return;
    }
    const ids = new Set(selected);
    setDialog(
      askConfirm({
        title: "移出列表",
        body: `从当前列表移出 ${ids.size} 个文件。浏览器碰不到你的硬盘，原始文件还在。`,
        confirmLabel: "移出",
        danger: true,
        run: () => {
          setFiles((prev) => prev.filter((file) => !ids.has(file.id)));
          setGroups((prev) =>
            prev
              ?.map((group) => ({
                ...group,
                fileIds: group.fileIds.filter((id) => !ids.has(id)),
                keepIds: group.keepIds.filter((id) => !ids.has(id)),
              }))
              .filter((group) => group.fileIds.length > 0) ?? null,
          );
          setChecked(new Set());
          setNote(`已从列表移出 ${ids.size} 个文件。`);
        },
      }),
    );
  }

  const percent = progress && progress.total > 0 ? Math.round((progress.done / progress.total) * 100) : 0;

  return {
    pack, classifyEmpty, classifyLarge, showPreview, applyRename, duplicateSelected, packQuarantine, removeSelected, percent,
  };
}
