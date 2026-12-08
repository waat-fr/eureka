import type { Level } from "@/lib/usages/model";

interface LevelMarkProps {
  level: Level | null;
}

const NAMES: Record<Level, string> = {
  N0: "Usage autonome",
  N1: "Usage partagé",
  N2: "Petit outil",
  N3: "Projet dev",
};

/** What is built: written, never coloured — the colour is the category's. */
export function LevelMark({ level }: LevelMarkProps) {
  if (!level) return null;
  return (
    <span
      title={NAMES[level]}
      className="rounded border border-slate-300 px-1 text-[11px] font-semibold tabular-nums text-slate-600"
    >
      {level}
    </span>
  );
}
