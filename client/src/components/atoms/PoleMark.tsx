import { poleOf, type Pole } from "@/lib/usages/model";

interface PoleMarkProps {
  pole: Pole;
}

/** The pole a case comes from: a square bullet, as a category reads elsewhere. */
export function PoleMark({ pole }: PoleMarkProps) {
  const { label, bullet } = poleOf(pole);
  return (
    <span className="flex items-center gap-1.5 text-slate-700">
      <span className={`size-2.5 shrink-0 rounded-[3px] ${bullet}`} aria-hidden />
      {label}
    </span>
  );
}
