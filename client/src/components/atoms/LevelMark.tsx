import { LEVEL_NAMES, type Level } from "@/lib/usages/model";

interface LevelMarkProps {
  level: Level | null;
}

/** What is built, in words: written, never coloured — the colour is the category's. */
export function LevelMark({ level }: LevelMarkProps) {
  if (!level) return null;
  return (
    <span className="whitespace-nowrap rounded border border-slate-300 px-1 text-[11px] font-medium text-slate-600">
      {LEVEL_NAMES[level]}
    </span>
  );
}
