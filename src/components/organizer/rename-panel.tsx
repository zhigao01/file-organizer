import { useState } from "react";
import { X } from "lucide-react";
import type { WorkFile } from "@/lib/demo-library";
import { folderKey, renamePatternError, renamePlan, reserveFileName, safeFileName, type RenameRequest } from "@/lib/rules";

export function RenamePanel({
  files,
  library,
  stripTags,
  onClose,
  onApply,
}: {
  files: WorkFile[];
  library: WorkFile[];
  stripTags: boolean;
  onClose: () => void;
  onApply: (plans: { id: string; to: string }[]) => void;
}) {
  const [mode, setMode] = useState<RenameRequest["mode"]>(files.length === 1 ? "replace" : "clean");
  const [find, setFind] = useState("");
  const [replace, setReplace] = useState("");
  const [text, setText] = useState("");
  const [single, setSingle] = useState(files.length === 1 ? files[0].name : "");
  const request: RenameRequest = { mode, find, replace, text, start: 1, stripTags };
  const patternError = renamePatternError(mode, find);
  const renaming = new Set(files.map((file) => file.id));
  const taken = library.filter((file) => !renaming.has(file.id)).map((file) => ({ path: file.path, name: file.name }));
  const plans = renamePlan(
    files.map((file) => ({ id: file.id, name: file.name, path: file.path, mtime: file.mtime })),
    request,
    taken,
  );
  const manual = safeFileName(single.trim());
  const singlePlan = (() => {
    if (files.length !== 1 || !manual || manual === files[0].name) return [];
    const used = new Set(taken.map((file) => `${folderKey(file.path, file.name)}/${file.name}`.toLowerCase()));
    const nextName = reserveFileName(folderKey(files[0].path, files[0].name), manual, used);
    return nextName === files[0].name ? [] : [{ id: files[0].id, to: nextName }];
  })();
  const shown = files.length === 1 && mode === "replace" && !find ? singlePlan : plans;

  return (
    <div className="flex min-h-0 flex-1 flex-col">
      <div className="flex items-start justify-between gap-3">
        <div>
          <h2 className="font-serif text-2xl">改名</h2>
          <p className="mt-1 text-sm text-muted">{files.length === 1 ? "修改这一个文件。" : `将作用于 ${files.length} 个文件。先看预览，再应用。`}</p>
        </div>
        <button type="button" className="inline-flex size-11 items-center justify-center rounded-xl border border-line" onClick={onClose} aria-label="关闭">
          <X className="size-4" aria-hidden="true" />
        </button>
      </div>
      <div className="mt-4 min-h-0 flex-1 space-y-3 overflow-y-auto pr-1">
        {files.length === 1 && mode === "replace" ? (
          <label className="block text-sm">
            新文件名
            <input value={single} onChange={(event) => setSingle(event.target.value)} className="mt-1 h-11 w-full rounded-xl border border-line bg-paper px-3 text-sm" />
          </label>
        ) : null}
        <div className="flex flex-wrap gap-2">
          {([
            ["replace", "替换文字"],
            ["regex", "正则"],
            ["date", "日期"],
            ["prefix", "加前缀"],
            ["suffix", "加后缀"],
            ["clean", "去掉副本"],
            ["number", "编号"],
          ] as const).map(([value, label]) => (
            <button key={value} type="button" className={"h-9 rounded-full px-3 text-sm " + (mode === value ? "bg-pine text-card" : "bg-paper text-muted")} onClick={() => setMode(value)}>
              {label}
            </button>
          ))}
        </div>
        {mode === "replace" || mode === "regex" ? (
          <div className="flex gap-2">
            <input value={find} onChange={(event) => setFind(event.target.value)} placeholder={mode === "regex" ? "正则，如 第(\\d+)章" : "查找"} aria-label="查找" className="h-11 min-w-0 flex-1 rounded-xl border border-line bg-paper px-3 text-sm" />
            <input value={replace} onChange={(event) => setReplace(event.target.value)} placeholder={mode === "regex" ? "替换，如 Chapter \\1" : "替换为，可用 {date}"} aria-label="替换为" className="h-11 min-w-0 flex-1 rounded-xl border border-line bg-paper px-3 text-sm" />
          </div>
        ) : null}
        {mode === "prefix" || mode === "suffix" || mode === "number" || mode === "date" ? (
          <input value={text} onChange={(event) => setText(event.target.value)} placeholder={mode === "date" ? "模板，留空为 {date} {stem}" : mode === "number" ? "编号前的名字，可用 {date}" : mode === "prefix" ? "前缀，可用 {date}" : "后缀，加在扩展名之前"} aria-label="改名文本" className="h-11 w-full rounded-xl border border-line bg-paper px-3 text-sm" />
        ) : null}
        {mode === "clean" ? <p className="text-sm text-muted">去掉「副本」「copy」和末尾的 (1)。{stripTags ? "也会去掉末尾的【标签】。" : "末尾【标签】可在设置里打开。"}</p> : null}
        {mode === "regex" || mode === "date" ? <p className="text-sm text-muted">{"可用 {date}、{year}、{month}、{day}、{stem}、{ext}、{n}。正则分组用 \\1 或 $1。"}</p> : null}
        {patternError ? <p className="text-sm text-danger">{patternError}</p> : null}
        <ul className="max-h-48 space-y-1 overflow-y-auto rounded-xl bg-paper p-3 text-sm">
          {(shown).slice(0, 30).map((item) => (
            <li key={item.id} className="truncate">
              <span className="text-muted">{files.find((file) => file.id === item.id)?.name}</span>
              <span> → {item.to}</span>
            </li>
          ))}
          {shown.length === 0 ? <li className="text-muted">没有变化。</li> : null}
        </ul>
        <button
          type="button"
          className="h-11 rounded-xl bg-pine px-4 text-sm font-medium text-card"
          disabled={Boolean(patternError)}
          onClick={() => onApply(shown)}
        >
          应用
        </button>
      </div>
    </div>
  );
}
