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
