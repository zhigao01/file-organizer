import { useEffect, useState } from "react";
import { X } from "lucide-react";
import { builtinExtensionCount, categoryNames, describeTypes, normalizeCategory, normalizeExt, type CustomTypeRule } from "@/lib/file-types";
import type { OrganizerRules } from "@/lib/rules";
import { SettingsExtra } from "./settings-rules";

export function SettingsPanel({
  showTime,
  onShowTime,
  rules,
  unknown,
  onChange,
  matchRules,
  onRules,
  onApply,
  onClose,
}: {
  showTime: boolean;
  onShowTime: (value: boolean) => void;
  rules: CustomTypeRule[];
  unknown: [string, number][];
  onChange: (rules: CustomTypeRule[]) => void;
  matchRules: OrganizerRules;
  onRules: (rules: OrganizerRules) => void;
  onApply: () => void;
  onClose: () => void;
}) {
  const names = categoryNames(rules);
  const catalog = describeTypes(rules);
  const [extInput, setExtInput] = useState("");
  const [category, setCategory] = useState(names[0] ?? "文档");
  const [creating, setCreating] = useState(false);
  const [newName, setNewName] = useState("");
  const [error, setError] = useState("");
  useEffect(() => {
    if (!creating && category && !names.includes(category)) setCategory(names[0] ?? "文档");
  }, [category, creating, names]);

  function submit() {
    const ext = normalizeExt(extInput);
    const name = creating ? normalizeCategory(newName) : normalizeCategory(category);
    if (!ext) {
      setError("扩展名只接受 1 到 16 位的字母、数字，以及 + # _ ~ -。例如 srt。");
      return;
    }
    if (!name || name === "未归类" || name === "无扩展名") {
      setError(name === "未归类" || name === "无扩展名" ? "这两个名字是系统保留的，请换一个类型名。" : "请填写类型名称。");
      return;
    }
    onChange(rules.filter((rule) => rule.ext !== ext).concat({ ext, category: name }));
    setExtInput("");
    setNewName("");
    setCreating(false);
    setCategory(name);
    setError("");
  }

  return (
    <div className="flex min-h-0 flex-1 flex-col">
      <div className="flex items-start justify-between gap-3">
        <div>
          <h2 className="font-serif text-2xl">设置</h2>
          <p className="mt-1 text-sm text-muted">类型规则保存在这台浏览器里，不会上传。</p>
        </div>
        <button type="button" className="inline-flex size-11 items-center justify-center rounded-xl border border-line" onClick={onClose} aria-label="关闭">
          <X className="size-4" aria-hidden="true" />
        </button>
      </div>
      <div className="mt-4 min-h-0 flex-1 space-y-5 overflow-y-auto pr-1">
        <section>
          <h3 className="text-sm font-medium">显示</h3>
          <label className="mt-2 flex min-h-11 items-center gap-3">
            <input type="checkbox" className="size-5 accent-pine" checked={showTime} onChange={(event) => onShowTime(event.target.checked)} />
            <span className="text-sm">显示修改时间</span>
          </label>
        </section>
        <section className="space-y-3">
          <h3 className="text-sm font-medium">文件类型</h3>
          <p className="text-sm text-pretty text-muted">
            已内置 {builtinExtensionCount()} 种常见扩展名，分成文档、表格、演示、电子书、图片、原片、视频、音频、压缩包、代码、安装包、字体、字幕和三维。手动添加会覆盖同名扩展名，点工具栏的「类型」后按这里的规则分组。
          </p>
          {unknown.length > 0 ? (
            <div>
              <p className="text-sm text-muted">当前列表里还没归类，点一下填进下面：</p>
              <div className="mt-2 flex flex-wrap gap-2">
                {unknown.map(([ext, count]) => (
                  <button
                    key={ext}
                    type="button"
                    className="rounded-full bg-brass-soft px-2.5 py-1 text-xs text-ink"
                    onClick={() => {
                      setExtInput(ext);
                      setError("");
                    }}
                  >
                    .{ext} {count}
                  </button>
                ))}
              </div>
            </div>
          ) : (
            <p className="text-sm text-muted">当前列表里的扩展名都已经归类。</p>
          )}
          <form
            className="space-y-2"
            onSubmit={(event) => {
              event.preventDefault();
              submit();
            }}
          >
            <div className="flex flex-col gap-2 sm:flex-row">
              <input
                value={extInput}
                onChange={(event) => setExtInput(event.target.value)}
                placeholder="扩展名，如 srt"
                aria-label="扩展名"
                className="h-11 min-w-0 flex-1 rounded-xl border border-line bg-paper px-3 text-sm"
              />
              <select
                value={creating ? "__new__" : category}
                aria-label="类型"
                className="h-11 rounded-xl border border-line bg-paper px-3 text-sm"
                onChange={(event) => {
                  if (event.target.value === "__new__") setCreating(true);
                  else {
                    setCreating(false);
                    setCategory(event.target.value);
                  }
                }}
              >
                {names.map((name) => (
                  <option key={name} value={name}>
                    {name}
                  </option>
                ))}
                <option value="__new__">新建类型…</option>
              </select>
              <button type="submit" className="h-11 rounded-xl bg-pine px-4 text-sm font-medium text-card">
                添加
              </button>
            </div>
            {creating ? (
              <input
                value={newName}
                onChange={(event) => setNewName(event.target.value)}
                placeholder="新类型名称，如字幕"
                aria-label="新类型名称"
                className="h-11 w-full rounded-xl border border-line bg-paper px-3 text-sm"
              />
            ) : null}
          </form>
          {error ? <p className="text-sm text-danger">{error}</p> : null}
          <div className="space-y-2">
            {catalog.map((group) => (
              <details key={group.name} open={group.extensions.some((item) => item.custom)} className="rounded-xl border border-line bg-paper">
                <summary className="cursor-pointer px-3 py-2 text-sm font-medium">
                  {group.name}
                  <span className="ml-2 font-normal text-muted">{group.extensions.length}</span>
                </summary>
                <div className="flex flex-wrap gap-1.5 px-3 pb-3">
                  {group.extensions.map((item) => (
                    <span key={item.ext} className={"inline-flex items-center gap-1 rounded-full px-2 py-0.5 text-xs " + (item.custom ? "bg-brass-soft text-ink" : "bg-mist text-pine")}>
                      .{item.ext}
                      {item.custom ? (
                        <button
                          type="button"
                          className="inline-flex size-5 items-center justify-center rounded-full"
                          aria-label={`移除 .${item.ext}`}
                          onClick={() => onChange(rules.filter((rule) => rule.ext !== item.ext))}
                        >
                          <X className="size-3" aria-hidden="true" />
                        </button>
                      ) : null}
                    </span>
                  ))}
                </div>
              </details>
            ))}
          </div>
          <div className="flex flex-wrap gap-2">
            <button type="button" className="h-11 rounded-xl bg-pine px-4 text-sm font-medium text-card" onClick={onApply}>
              按这些规则整理
            </button>
            {rules.length > 0 ? (
              <button type="button" className="h-11 rounded-xl border border-line px-4 text-sm" onClick={() => onChange([])}>
                清空手动添加
              </button>
            ) : null}
          </div>
        </section>
      <SettingsExtra matchRules={matchRules} onRules={onRules} />
      </div>
    </div>
  );
}
