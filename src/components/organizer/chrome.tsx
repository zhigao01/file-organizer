import {
  Archive,
  CheckCheck,
  Copy,
  Download,
  Eye,
  FileType,
  Files,
  FileWarning,
  FolderOpen,
  FolderTree,
  HardDrive,
  Hash,
  List,
  MonitorDown,
  Pencil,
  RefreshCw,
  Search,
  Settings,
  SplitSquareHorizontal,
  Tags,
  Trash2,
} from "lucide-react";
import { createDemoLibrary } from "@/lib/demo-library";
import { formatSize } from "@/lib/organizer";
import { SORTS } from "./shared";
import type { useClassifyActions } from "./use-classify";
import type { useFileActions } from "./use-files";
import type { OrganizerModel } from "./use-model";
import { ToolButton, ToolGroup } from "./widgets";

export type OrganizerApi = OrganizerModel & ReturnType<typeof useClassifyActions> & ReturnType<typeof useFileActions>;

export function OrganizerHeader({ api }: { api: OrganizerApi }) {
  const { dirRef, fileRef, busy, loadFiles, onPick, setDialog } = api;
  return (
      <header className="border-b border-line bg-card">
        <div className="mx-auto flex max-w-6xl flex-col gap-5 px-4 py-5 sm:px-6 sm:py-6">
          <div className="flex flex-col gap-4 sm:flex-row sm:items-end sm:justify-between">
            <div className="max-w-2xl">
              <p className="text-sm font-medium text-pine">本地整理 · 文件不上传</p>
              <h1 className="mt-1 font-serif text-3xl font-semibold text-ink sm:text-4xl">文件整理器</h1>
              <p className="mt-2 text-sm text-pretty text-muted">
                通用的本地文件整理：按类型、名称和内容归类，也能批量改名。浏览器版只预览和打包；桌面版在 Windows 与 Linux 上直接移动、改名和删除。
              </p>
            </div>
            <a
              href="/file-organizer.zip"
              download="file-organizer.zip"
              className="inline-flex h-11 shrink-0 items-center justify-center gap-2 rounded-xl bg-pine px-4 text-sm font-medium text-card"
            >
              <MonitorDown className="size-4" aria-hidden="true" />
              下载桌面版
            </a>
          </div>
          <div className="flex flex-col gap-2 sm:flex-row">
            <button type="button" className="inline-flex h-11 items-center justify-center gap-2 rounded-xl bg-pine px-4 text-sm font-medium text-card" onClick={() => dirRef.current?.click()} disabled={Boolean(busy)}>
              <FolderOpen className="size-4" aria-hidden="true" />
              选择文件夹
            </button>
            <button type="button" className="inline-flex h-11 items-center justify-center gap-2 rounded-xl border border-line bg-card px-4 text-sm font-medium" onClick={() => fileRef.current?.click()} disabled={Boolean(busy)}>
              添加文件
            </button>
            <button type="button" className="inline-flex h-11 items-center justify-center gap-2 rounded-xl border border-line bg-card px-4 text-sm font-medium" onClick={() => loadFiles(createDemoLibrary(), "示例书库")} disabled={Boolean(busy)}>
              <RefreshCw className="size-4" aria-hidden="true" />
              示例书库
            </button>
            <button type="button" className="inline-flex h-11 items-center justify-center gap-2 rounded-xl border border-line bg-card px-4 text-sm font-medium" onClick={() => setDialog({ kind: "settings" })}>
              <Settings className="size-4" aria-hidden="true" />
              设置
            </button>
          </div>
          <input ref={dirRef} className="sr-only" type="file" multiple tabIndex={-1} onChange={(event) => { onPick(event.target.files, true); event.target.value = ""; }} />
          <input ref={fileRef} className="sr-only" type="file" multiple tabIndex={-1} onChange={(event) => { onPick(event.target.files, false); event.target.value = ""; }} />
        </div>
      </header>
  );
}

export function OrganizerTools({ api }: { api: OrganizerApi }) {
  const {
    source, filtered, selected, selectedBytes, files, eligible, extFilter, setExtFilter, setLimit,
    extPills, searchRef, query, setQuery, showDirs, showFlat, allOn, toggleAllVisible, checkedOnly,
    setCheckedOnly, classify, classifyType, classifyHash, classifyEmpty, classifyLarge, setDialog,
    duplicateSelected, showPreview, visibleIds, pack, packQuarantine, removeSelected, sortKey, setSort,
    sortDesc, busy,
  } = api;
  return (
        <section className="flex flex-col gap-3 rounded-xl border border-line bg-card p-3 sm:p-4">
          <div className="flex flex-col gap-3 lg:flex-row lg:items-center lg:justify-between">
            <div className="min-w-0">
              <p className="truncate text-sm font-medium">{source}</p>
              <p className="text-sm tabular-nums text-muted">
                {filtered.length} 个文件 · 已选 {selected.length} · {formatSize(selectedBytes)}
                {files.length > eligible.length ? ` · 已忽略 ${files.length - eligible.length}` : ""}
              </p>
            </div>
            <div className="flex flex-wrap gap-2">
              {extFilter ? (
                <button type="button" className="rounded-full border border-line bg-card px-2.5 py-1 text-xs text-muted" onClick={() => setExtFilter(null)}>
                  全部
                </button>
              ) : null}
              {extPills.map(([ext, count]) => {
                const active = extFilter === ext;
                return (
                  <button
                    key={ext}
                    type="button"
                    aria-pressed={active}
                    onClick={() => {
                      setExtFilter(active ? null : ext);
                      setLimit(240);
                    }}
                    className={"rounded-full px-2.5 py-1 text-xs " + (active ? "bg-pine text-card" : "bg-mist text-pine")}
                  >
                    {ext === "无扩展名" ? ext : `.${ext}`} {count}
                  </button>
                );
              })}
            </div>
          </div>
          <label className="relative block">
            <Search className="pointer-events-none absolute top-1/2 left-3 size-4 -translate-y-1/2 text-muted" aria-hidden="true" />
            <input
              ref={searchRef}
              value={query}
              onChange={(event) => {
                setQuery(event.target.value);
                setLimit(240);
              }}
              placeholder="搜索文件名或路径"
              className="h-11 w-full rounded-xl border border-line bg-paper pr-3 pl-9 text-sm text-ink"
              aria-label="搜索文件"
            />
          </label>
          <div className="flex flex-col gap-3">
            <ToolGroup title="查看">
              <ToolButton icon={FolderTree} label="目录" onClick={showDirs} />
              <ToolButton icon={List} label="平铺" onClick={showFlat} />
              <ToolButton icon={CheckCheck} label={allOn ? "取消全选" : "全选"} onClick={toggleAllVisible} />
              <ToolButton icon={List} label={checkedOnly ? "显示全部" : "只看已勾选"} onClick={() => setCheckedOnly((value) => !value)} active={checkedOnly} />
            </ToolGroup>
            <ToolGroup title="分类">
              <ToolButton icon={FileType} label="扩展名" onClick={() => classify("ext")} />
              <ToolButton icon={Tags} label="类型" onClick={classifyType} />
              <ToolButton icon={Files} label="同名" onClick={() => classify("base")} />
              <ToolButton icon={Copy} label="全名" onClick={() => classify("full")} />
              <ToolButton icon={Hash} label="内容" onClick={() => void classifyHash()} disabled={Boolean(busy)} />
              <ToolButton icon={SplitSquareHorizontal} label="不重复" onClick={() => classify("split")} />
              <ToolButton icon={FileWarning} label="空文件" onClick={classifyEmpty} />
              <ToolButton icon={HardDrive} label="大文件" onClick={classifyLarge} />
            </ToolGroup>
            <ToolGroup title="处理">
              <ToolButton icon={Pencil} label="改名" onClick={() => setDialog({ kind: "rename" })} />
              <ToolButton icon={Copy} label="复制一份" onClick={duplicateSelected} />
              <ToolButton icon={Eye} label="预览" onClick={() => { const id = selected[0] ?? visibleIds[0]; if (id) void showPreview(id); }} />
              <ToolButton icon={Download} label="按分组打包" onClick={() => void pack(true)} disabled={Boolean(busy)} />
              <ToolButton icon={Download} label="按原路径打包" onClick={() => void pack(false)} disabled={Boolean(busy)} />
              <ToolButton icon={Archive} label="隔离打包" onClick={() => void packQuarantine()} disabled={Boolean(busy)} />
              <ToolButton icon={Trash2} label="移出列表" onClick={removeSelected} danger />
            </ToolGroup>
          </div>
          <div className="flex flex-wrap gap-2">
            {SORTS.map((item) => {
              const active = sortKey === item.key;
              return (
                <button
                  key={item.key}
                  type="button"
                  onClick={() => setSort(item.key)}
                  className={
                    "h-9 rounded-full px-3 text-sm " +
                    (active ? "bg-pine text-card" : "bg-paper text-muted")
                  }
                >
                  {item.label}
                  {active ? (sortDesc ? " ↓" : " ↑") : ""}
                </button>
              );
            })}
          </div>
        </section>
  );
}
