import { useEffect, useRef, type ReactNode } from "react";
import { FolderTree } from "lucide-react";

export function ToolGroup({ title, children }: { title: string; children: ReactNode }) {
return (
  <div className="min-w-0">
    <p className="mb-1.5 text-xs text-muted">{title}</p>
    <div className="flex flex-wrap gap-2">{children}</div>
  </div>
);
}

export function ToolButton({
  icon: Icon,
  label,
  onClick,
  disabled,
  danger,
  active,
}: {
  icon: typeof FolderTree;
  label: string;
  onClick: () => void;
  disabled?: boolean;
  danger?: boolean;
  active?: boolean;
}) {
  return (
    <button
      type="button"
      disabled={disabled}
      aria-pressed={active}
      onClick={onClick}
      className={
        "inline-flex h-11 shrink-0 items-center gap-2 rounded-xl border px-3 text-sm font-medium disabled:opacity-50 " +
        (danger ? "border-danger-soft bg-danger-soft text-danger" : active ? "border-pine bg-pine text-card" : "border-line bg-card text-ink")
      }
    >
      <Icon className="size-4" aria-hidden="true" />
      {label}
    </button>
  );
}

export function GroupCheck({
  ids,
  checked,
  onToggle,
}: {
  ids: string[];
  checked: Set<string>;
  onToggle: (ids: string[], on: boolean) => void;
}) {
  const ref = useRef<HTMLInputElement>(null);
  let count = 0;
  for (const id of ids) if (checked.has(id)) count += 1;
  const state = count === 0 ? "none" : count === ids.length ? "all" : "some";
  useEffect(() => {
    if (ref.current) ref.current.indeterminate = state === "some";
  }, [state]);
  return (
    <input
      ref={ref}
      type="checkbox"
      className="size-5 shrink-0 accent-pine"
      checked={state === "all"}
      onChange={() => onToggle(ids, state !== "all")}
      aria-label="勾选这一组"
    />
  );
}
