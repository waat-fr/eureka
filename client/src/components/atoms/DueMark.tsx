import { Clock } from "lucide-react";

import type { Due } from "@/lib/usages/schedule";
import { shortDate } from "@/lib/usages/dates";

interface DueMarkProps {
  due: Due;
}

/** The next date a case is waited for on. */
export function DueMark({ due }: DueMarkProps) {
  return (
    <span className="flex items-center gap-1 text-xs tabular-nums text-slate-500">
      <Clock className="size-3.5 shrink-0" aria-hidden />
      {due.label} {shortDate(due.date)}
    </span>
  );
}
