import { caseGain } from "@/lib/usages/gain";
import { daysBetween, endOfMonth, lastMonths, monthOf } from "@/lib/usages/dates";
import { POLES, type Pole, type UsageCase } from "@/lib/usages/model";

/**
 * The seven indicators of the COMEX page (référentiel KPI v2, section 2).
 *
 * The référentiel counts the cases « Déployé »; the tool follows U1.4, where
 * that status is called « Gardé ». Deployed therefore reads kept or
 * recommended.
 */
export const isDeployed = (one: UsageCase) =>
  one.status === "kept" || one.status === "recommended";

/** X1 — hours given back this month, by the deployed cases. */
export const hoursGivenBack = (cases: UsageCase[]) =>
  cases.filter(isDeployed).reduce((sum, one) => sum + caseGain(one), 0);

/** Euros = hours × daily rate ÷ 7. */
export const euros = (hours: number, dailyRate: number) => (hours * dailyRate) / 7;

/** Whether a case stood kept or recommended at the end of a month, read off its history. */
function deployedAt(one: UsageCase, month: string): boolean {
  const end = endOfMonth(month);
  const last = [...one.history].reverse().find((line) => line.date <= end);
  return last?.status === "kept" || last?.status === "recommended";
}

/**
 * What a case gave back in a given month. The current month reads the
 * counters as the server serves them; a past month reads the case's runs
 * when it has a single target to put them on, and the estimate otherwise.
 */
function gainIn(one: UsageCase, month: string, current: boolean): number {
  if (current) return caseGain(one);
  const runs = one.executionsByMonth[month];
  const counted = runs !== undefined && one.targets.length === 1;
  return caseGain({
    ...one,
    targets: one.targets.map((target) => ({
      ...target,
      counter: counted ? runs : null,
    })),
  });
}

/** X1 month by month: the `count` months ending with the current one, oldest first. */
export function monthlySeries(
  cases: UsageCase[],
  today: string,
  count: number,
): { month: string; hours: number }[] {
  const current = monthOf(today);
  return lastMonths(today, count).map((month) => ({
    month,
    hours: cases
      .filter((one) => (month === current ? isDeployed(one) : deployedAt(one, month)))
      .reduce((sum, one) => sum + gainIn(one, month, month === current), 0),
  }));
}

/**
 * X2 — euros given back over the months read, against what the programme and
 * the time spent on the cases cost.
 */
export function returnOnCost(
  series: number[],
  cases: UsageCase[],
  dailyRate: number,
  programmeCostPerMonth: number,
): { ratio: number; given: number; cost: number } {
  const given = euros(
    series.reduce((sum, value) => sum + value, 0),
    dailyRate,
  );
  const buildCost = euros(
    cases.reduce((sum, one) => sum + one.timeSpentHours, 0),
    dailyRate,
  );
  const cost = programmeCostPerMonth * series.length + buildCost;
  return { ratio: cost === 0 ? 0 : given / cost, given, cost };
}

/** X3 — deployed cases, pole by pole. */
export function deployedByPole(cases: UsageCase[]): { pole: Pole; count: number }[] {
  return POLES.map(({ value }) => ({
    pole: value,
    count: cases.filter((one) => isDeployed(one) && one.pole === value).length,
  }));
}

/**
 * X4 — people reached: for each team, the largest target among the deployed
 * cases, then summed. A floor, never a double count.
 */
export function peopleReached(cases: UsageCase[]): { team: string; people: number }[] {
  const teams = new Map<string, number>();
  for (const one of cases.filter(isDeployed))
    for (const target of one.targets)
      teams.set(target.name, Math.max(teams.get(target.name) ?? 0, target.people));
  return [...teams].map(([team, people]) => ({ team, people }));
}

/** X5 — deployed cases used by at least two teams. */
export const crossTeamCases = (cases: UsageCase[]) =>
  cases.filter(
    (one) => isDeployed(one) && new Set(one.targets.map((t) => t.name)).size >= 2,
  );

/** The quarter a day falls in, « T2 2027 ». */
export const quarterOf = (day: string) =>
  `T${Math.floor((+day.slice(5, 7) - 1) / 3) + 1} ${day.slice(0, 4)}`;

/**
 * X6 — days from the entry sheet to the first « Gardé », median of the cases
 * deployed in the quarter. Read off the history, never typed in.
 */
export function leadTime(
  cases: UsageCase[],
  quarter: string,
): { median: number | null; count: number } {
  const days = cases
    .map((one) => {
      const kept = one.history.find((line) => line.status === "kept");
      return kept && quarterOf(kept.date) === quarter
        ? daysBetween(one.createdOn, kept.date)
        : null;
    })
    .filter((value): value is number => value !== null)
    .sort((a, b) => a - b);
  if (days.length === 0) return { median: null, count: 0 };
  const middle = Math.floor(days.length / 2);
  const median = days.length % 2 ? days[middle] : (days[middle - 1] + days[middle]) / 2;
  return { median: Math.round(median), count: days.length };
}
