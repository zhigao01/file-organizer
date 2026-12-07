import type { WorkFile } from "@/lib/demo-library";
import { formatSize, formatTime } from "@/lib/organizer";
import { RenamePanel } from "./rename-panel";
import { SettingsPanel } from "./settings-panel";
import type { OrganizerApi } from "./chrome";
import { GroupCheck } from "./widgets";

export function OrganizerList({ api }: { api: OrganizerApi }) {
  const {
    visibleIds, files, checkedOnly, sections, checked, setMany, byId, toggleOne, preview, showTime, hiddenByLimit, setLimit,
  } = api;
  return (
        <section className="overflow-hidden rounded-xl border border-line bg-card">
          {visibleIds.length === 0 ? (
            <div className="px-6 py-16 text-center">
              <div className="mx-auto mb-4 h-14 w-11 rounded-md border border-line bg-paper" aria-hidden="true" />
              <p className="font-medium">{files.length === 0 ? "还没有文件" : checkedOnly ? "没有已勾选的文件" : "没有匹配的文件"}</p>
              <p className="mt-1 text-sm text-muted">
                {files.length === 0 ? "选择一个文件夹，或先打开示例书库。" : checkedOnly ? "关掉「只看已勾选」，或先勾选一些文件。" : "换一个关键词，或清空搜索。"}
              </p>
            </div>
          ) : (
            <ul>
              {sections.map((group) => (
                <li key={group.id}>
                  {group.label ? (
                    <div className="flex items-center gap-3 border-b border-line bg-paper px-3 py-2 sm:px-4">
                      <GroupCheck
                        ids={group.fileIds}
                        checked={checked}
                        onToggle={setMany}
                      />
                      <div className="min-w-0 flex-1">
                        <p className="truncate text-sm font-medium">{group.label}</p>
                        <p className="text-xs tabular-nums text-muted">{group.total} 个</p>
                      </div>
                    </div>
                  ) : null}
                  <ul>
                    {group.fileIds.map((id) => {
                      const file = byId.get(id);
                      if (!file) return null;
                      const keep = group.keepIds.includes(id);
                      const on = checked.has(id);
                      return (
                        <li key={id} className="row-vis border-b border-line last:border-b-0">
                          <label className={"flex min-h-11 cursor-pointer items-start gap-3 px-3 py-3 sm:px-4 " + (on ? "bg-mist" : keep ? "bg-brass-soft" : "bg-card")}>
                            <input
                              type="checkbox"
                              className="mt-1 size-5 shrink-0 accent-pine"
                              checked={on}
                              onChange={() => toggleOne(id)}
                              aria-label={`选择 ${file.name}`}
                            />
                            <span className="min-w-0 flex-1">
                              <span className="flex items-center gap-2">
                                <span className="truncate font-medium">{file.name}</span>
                                {keep ? <span className="shrink-0 rounded-full bg-card px-2 py-0.5 text-xs text-brass">保留</span> : null}
                              </span>
                              <span className="mt-0.5 block truncate text-sm text-muted">{file.path}</span>
                              {preview?.id === id ? <span className="mt-1 block whitespace-pre-wrap text-sm text-ink">{preview.text}</span> : null}
                              <span className="mt-0.5 block text-sm tabular-nums text-muted">
                                {formatSize(file.size)}
                                <span aria-hidden="true"> · </span>
                                {file.ext ? `.${file.ext}` : "无扩展名"}
                                {showTime ? (
                                  <>
                                    <span aria-hidden="true"> · </span>
                                    {formatTime(file.mtime)}
                                  </>
                                ) : null}
                              </span>
                            </span>
                          </label>
                        </li>
                      );
                    })}
                  </ul>
                </li>
              ))}
            </ul>
          )}
          {hiddenByLimit > 0 ? (
            <div className="border-t border-line p-3">
              <button type="button" className="h-11 w-full rounded-xl border border-line text-sm font-medium" onClick={() => setLimit((value) => value + 240)}>
                还有 {hiddenByLimit} 个，继续显示
              </button>
            </div>
          ) : null}
        </section>
  );
}

export function OrganizerFooter({ api }: { api: OrganizerApi }) {
  const { busy, note, progress, percent, abortRef } = api;
  return (
        <footer className="flex flex-col gap-2 pb-8">
          <p className="text-sm text-pretty text-muted">{busy ? `${busy}…` : note}</p>
          {progress ? (
            <div>
              <div className="h-2 overflow-hidden rounded-full bg-line" aria-hidden="true">
                <div className="h-full bg-pine" style={{ width: `${percent}%` }} />
              </div>
              <p className="mt-1 text-xs tabular-nums text-muted">
                {progress.done}/{progress.total}
                {busy === "正在比对内容" ? (
                  <button type="button" className="ml-3 text-pine" onClick={() => abortRef.current?.abort()}>
                    取消
                  </button>
                ) : null}
              </p>
            </div>
          ) : null}
        </footer>
  );
}

export function OrganizerDialog({ api }: { api: OrganizerApi }) {
  const {
    dialog, setDialog, showTime, setShowTime, customTypes, rules, setRules, unknownExts, setCustomTypes,
    classifyType, selected, byId, filtered, eligible, applyRename,
  } = api;
  return (
    <>
      {dialog ? (
        <div className="fixed inset-0 z-20 flex items-end justify-center bg-ink/40 p-4 sm:items-center" role="presentation" onClick={() => setDialog(null)}>
          <div
            role="dialog"
            aria-modal="true"
            className={
              "flex min-h-0 max-h-[min(42rem,calc(100dvh-2rem))] w-full flex-col overflow-hidden rounded-xl border border-line bg-card p-5 text-ink " +
              (dialog.kind === "settings" ? "max-w-xl" : "max-w-lg")
            }
            onClick={(event) => event.stopPropagation()}
          >
            {dialog.kind === "settings" ? (
              <SettingsPanel
                showTime={showTime}
                onShowTime={setShowTime}
                rules={customTypes}
                matchRules={rules}
                onRules={setRules}
                unknown={unknownExts}
                onChange={setCustomTypes}
                onApply={() => {
                  setDialog(null);
                  classifyType();
                }}
                onClose={() => setDialog(null)}
              />
            ) : dialog.kind === "rename" ? (
              <RenamePanel
                files={selected.length > 0 ? selected.map((id) => byId.get(id)).filter((file): file is WorkFile => Boolean(file)) : filtered}
                library={eligible}
                stripTags={rules.cleanTags}
                onClose={() => setDialog(null)}
                onApply={(plans) => {
                  setDialog(null);
                  applyRename(plans);
                }}
              />
            ) : (
              <>
                <h2 className="font-serif text-2xl">{dialog.title}</h2>
                <p className="mt-2 text-sm text-pretty text-muted">{dialog.body}</p>
                <div className="mt-5 flex justify-end gap-2">
                  <button type="button" className="h-11 rounded-xl border border-line px-4 text-sm" onClick={() => setDialog(null)}>
                    取消
                  </button>
                  <button
                    type="button"
                    className={"h-11 rounded-xl px-4 text-sm font-medium text-card " + (dialog.danger ? "bg-danger" : "bg-pine")}
                    onClick={() => {
                      const run = dialog.run;
                      setDialog(null);
                      run();
                    }}
                  >
                    {dialog.confirmLabel}
                  </button>
                </div>
              </>
            )}
          </div>
        </div>
      ) : null}
    </>
  );
}
