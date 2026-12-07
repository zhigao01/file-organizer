import { useState } from "react";
import { normalizeExt } from "@/lib/file-types";
import { linesToList, type OrganizerRules } from "@/lib/rules";

function moveItem(list: string[], index: number, delta: number): string[] {
  const next = [...list];
  const target = index + delta;
  if (target < 0 || target >= next.length) return next;
  const [item] = next.splice(index, 1);
  next.splice(target, 0, item ?? "");
  return next.filter(Boolean);
}

export function SettingsExtra({
  matchRules,
  onRules,
}: {
  matchRules: OrganizerRules;
  onRules: (rules: OrganizerRules) => void;
}) {
  const [keepExt, setKeepExt] = useState("");
  const [excludeText, setExcludeText] = useState(() => matchRules.excludeDirs.join("\n"));
  const [ignoreText, setIgnoreText] = useState(() => matchRules.ignoreNames.join("\n"));
  const [referenceText, setReferenceText] = useState(() => matchRules.referencePaths.join("\n"));

  return (
    <>
        <section className="space-y-3">
          <h3 className="text-sm font-medium">整理规则</h3>
          <label className="flex min-h-11 items-center gap-3 text-sm">
            <input type="checkbox" className="size-5 accent-pine" checked={matchRules.cleanCopies} onChange={(event) => onRules({ ...matchRules, cleanCopies: event.target.checked })} />
            比较名称时去掉「副本」「copy」和末尾的 (1)
          </label>
          <label className="flex min-h-11 items-center gap-3 text-sm">
            <input type="checkbox" className="size-5 accent-pine" checked={matchRules.cleanTags} onChange={(event) => onRules({ ...matchRules, cleanTags: event.target.checked })} />
            再去掉末尾括号标签，例如「报告【终稿】」
          </label>
          <label className="flex min-h-11 items-center gap-3 text-sm">
            <input type="checkbox" className="size-5 accent-pine" checked={matchRules.typeWithYear} onChange={(event) => onRules({ ...matchRules, typeWithYear: event.target.checked })} />
            按类型分组时，再按修改年份分一层
          </label>
          <div>
            <p className="text-sm text-muted">同名文件优先保留的扩展名。越靠前越优先；同一种格式留更大的一份。</p>
            <ol className="mt-2 space-y-1">
              {matchRules.keepOrder.map((ext, index) => (
                <li key={ext} className="flex items-center gap-2 text-sm">
                  <span className="w-16">.{ext}</span>
                  <button type="button" className="rounded-lg border border-line px-2 py-1" disabled={index === 0} onClick={() => onRules({ ...matchRules, keepOrder: moveItem(matchRules.keepOrder, index, -1) })}>上移</button>
                  <button type="button" className="rounded-lg border border-line px-2 py-1" disabled={index === matchRules.keepOrder.length - 1} onClick={() => onRules({ ...matchRules, keepOrder: moveItem(matchRules.keepOrder, index, 1) })}>下移</button>
                  <button type="button" className="rounded-lg border border-line px-2 py-1" onClick={() => onRules({ ...matchRules, keepOrder: matchRules.keepOrder.filter((item) => item !== ext) })}>移除</button>
                </li>
              ))}
            </ol>
            <form
              className="mt-2 flex gap-2"
              onSubmit={(event) => {
                event.preventDefault();
                const ext = normalizeExt(keepExt);
                if (!ext || matchRules.keepOrder.includes(ext)) return;
                onRules({ ...matchRules, keepOrder: [...matchRules.keepOrder, ext] });
                setKeepExt("");
              }}
            >
              <input value={keepExt} onChange={(event) => setKeepExt(event.target.value)} placeholder="扩展名，如 docx" aria-label="优先保留的扩展名" className="h-11 min-w-0 flex-1 rounded-xl border border-line bg-paper px-3 text-sm" />
              <button type="submit" className="h-11 rounded-xl border border-line px-3 text-sm">加入顺序</button>
            </form>
          </div>
          <label className="block text-sm">
            扫描时排除这些文件夹，一行一个
            <textarea value={excludeText} onChange={(event) => setExcludeText(event.target.value)} onBlur={() => onRules({ ...matchRules, excludeDirs: linesToList(excludeText) })} rows={4} className="mt-1 w-full rounded-xl border border-line bg-paper px-3 py-2 text-sm" />
          </label>
          <label className="block text-sm">
            忽略这些文件名，一行一个。默认跳过系统垃圾文件
            <textarea value={ignoreText} onChange={(event) => setIgnoreText(event.target.value)} onBlur={() => onRules({ ...matchRules, ignoreNames: linesToList(ignoreText) })} rows={3} className="mt-1 w-full rounded-xl border border-line bg-paper px-3 py-2 text-sm" />
          </label>
          <label className="block text-sm">
            参考路径。这些文件夹里的文件在同名分组中不勾选，一行一个
            <textarea value={referenceText} onChange={(event) => setReferenceText(event.target.value)} onBlur={() => onRules({ ...matchRules, referencePaths: linesToList(referenceText) })} rows={3} className="mt-1 w-full rounded-xl border border-line bg-paper px-3 py-2 text-sm" />
          </label>
          <div className="flex flex-wrap gap-3">
            <label className="text-sm">
              忽略小于（KB）
              <input type="number" min={0} value={Math.round(matchRules.minBytes / 1024)} onChange={(event) => onRules({ ...matchRules, minBytes: Math.max(0, Number(event.target.value) || 0) * 1024 })} className="mt-1 block h-11 w-28 rounded-xl border border-line bg-paper px-3 text-sm" />
            </label>
            <label className="text-sm">
              大文件门槛（MB）
              <input type="number" min={1} value={Math.max(1, Math.round(matchRules.largeBytes / 1024 / 1024))} onChange={(event) => onRules({ ...matchRules, largeBytes: Math.max(1, Number(event.target.value) || 1) * 1024 * 1024 })} className="mt-1 block h-11 w-28 rounded-xl border border-line bg-paper px-3 text-sm" />
            </label>
          </div>
        </section>
        <section className="space-y-3 text-sm text-pretty text-muted">
          <h3 className="font-medium text-ink">怎么用</h3>
          <p>未勾选时，分类会用当前列表里的全部文件；勾选了，就只处理勾选的那些。</p>
          <p>类型按扩展名收成文档、图片、视频等。同名会把去掉扩展名后一样的文件放在一起，并按上面的顺序建议保留一份。参考路径里的文件不会被勾选。</p>
          <p>全名要求文件名完全相同。内容先比大小和首尾，再算完整哈希。空文件和大文件单独列出来。隔离打包只是把勾选的文件放进压缩包里的 _Duplicates，不删除原文件。</p>
          <p>改名可以替换文字、用正则、按修改日期，或加前后缀和编号。模板里可以写 {"{date}"}\u3001{"{year}"}\u3001{"{stem}"}\u3001{"{n}"}\u3002浏览器里只改列表和压缩包里的名字；桌面版才会改磁盘，并且可以撤销。</p>
          <p>标成「保留」的文件默认不勾选。按分组打包时，只有勾选的文件会进入以组名命名的文件夹。</p>
          <p>要移动、删除进回收站、清空空文件夹或把重复项隔离到磁盘上的 _Duplicates，请下载桌面版并解压，然后在那个文件夹里运行：</p>
          <p className="rounded-xl bg-paper px-3 py-2 text-xs text-ink">python file-organizer.py</p>
          <p>
            可选依赖：pypinyin（拼音排序）、xxhash（更快的内容比对）、send2trash（删除进回收站）。Linux 还需要系统里的 Tk，例如 Fedora 的 python3-tkinter。
            <a href="/file-organizer-requirements.txt" download className="ml-2 text-pine">
              下载依赖清单
            </a>
            <a href="/file-organizer-project.zip" download className="ml-2 text-pine">
              下载项目源码
            </a>
          </p>
        </section>
    </>
  );
}
