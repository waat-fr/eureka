import { STATUSES, type UsageStatus } from "@/lib/usages/model";

interface UsageStatusMarkProps {
  status: UsageStatus;
}

/** A status of a use case: a round dot, as a phase reads on the board. */
export function UsageStatusMark({ status }: UsageStatusMarkProps) {
  const { label, dot } = STATUSES[status];
  return (
    <span className="flex items-center gap-1.5 text-slate-700">
      <span className={`size-2.5 shrink-0 rounded-full ${dot}`} aria-hidden />
      {label}
    </span>
  );
}
