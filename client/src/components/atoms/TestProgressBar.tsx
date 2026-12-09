import type { TestProgress } from "@/lib/usages/schedule";

interface TestProgressBarProps {
  progress: TestProgress;
  adjusted?: boolean;
}

/** How far a bounded test has run, in days. */
export function TestProgressBar({ progress, adjusted }: TestProgressBarProps) {
  const { elapsed, total, ratio } = progress;
  return (
    <div className="flex flex-col gap-1">
      <div className="h-1.5 overflow-hidden rounded-full bg-slate-100">
        <div
          role="meter"
          aria-label="Avancement du test"
          aria-valuenow={elapsed}
          aria-valuemin={0}
          aria-valuemax={total}
          style={{ width: `${ratio * 100}%` }}
          className="h-full rounded-full bg-[#6265EE]"
        />
      </div>
      <p className="flex justify-between text-[11px] tabular-nums text-slate-500">
        <span>
          Test{adjusted ? " (2e tour)" : ""} · J{elapsed} / {total}
        </span>
        <span>{Math.round(ratio * 100)} %</span>
      </p>
    </div>
  );
}
