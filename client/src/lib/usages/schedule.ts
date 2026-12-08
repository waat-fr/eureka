import { daysBetween } from "@/lib/usages/dates";
import type { UsageCase } from "@/lib/usages/model";

export interface Due {
  label: string;
  date: string;
}

/** The next date a case is waited for on, if it has one. */
export function nextDue(one: UsageCase): Due | null {
  if (one.status === "testing" && one.test.end)
    return { label: "Fin de test", date: one.test.end };
  if (["abandoned", "merged", "withdrawn"].includes(one.status) || !one.nextReview)
    return null;
  const label = one.status === "project" ? "Point Engineering" : "Revue";
  return { label, date: one.nextReview };
}

export interface TestProgress {
  elapsed: number;
  total: number;
  ratio: number;
}

/** How far a bounded test has run, in days. */
export function testProgress(one: UsageCase, today: string): TestProgress | null {
  const { start, end } = one.test;
  if (one.status !== "testing" || !start || !end) return null;
  const total = Math.max(1, daysBetween(start, end));
  const elapsed = Math.min(total, Math.max(0, daysBetween(start, today)));
  return { elapsed, total, ratio: elapsed / total };
}
