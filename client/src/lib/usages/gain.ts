import { CONFIDENCE, type Target, type UsageCase } from "@/lib/usages/model";

/** Working days and weeks in a month, as the data dictionary counts them. */
const PER_MONTH = { day: 21, week: 4.33, month: 1 } as const;

function perMonth(target: Target, frequency: number): number {
  const scale = PER_MONTH[target.period];
  return frequency * scale * (target.perPerson ? target.people : 1);
}

/** Uses in a month: this month's counter when one is read, the estimate otherwise. */
export function monthlyUses(target: Target): number {
  return target.counter ?? perMonth(target, target.frequency);
}

/**
 * Hours given back in a month by one target.
 *
 * uses × minutes saved ÷ 60 × completion rate × confidence. The confidence
 * discounts what was only estimated or declared: a measured hour counts
 * whole, a declared one half.
 */
export function targetGain(target: Target): number {
  const saved = Math.max(0, target.minutesBefore - target.minutesAfter);
  return (
    (monthlyUses(target) *
      saved *
      target.completionRate *
      CONFIDENCE[target.confidence].weight) /
    60
  );
}

/** The same formula, read on the values fixed at the qualification. */
export function expectedTargetGain(target: Target): number {
  return (
    (perMonth(target, target.expectedFrequency) *
      target.expectedMinutesSaved *
      target.completionRate *
      CONFIDENCE[target.confidence].weight) /
    60
  );
}

export const caseGain = (one: UsageCase) =>
  one.targets.reduce((sum, target) => sum + targetGain(target), 0);

export const expectedCaseGain = (one: UsageCase) =>
  one.targets.reduce((sum, target) => sum + expectedTargetGain(target), 0);

/** « 12,6 », the way the screens print hours. */
export const hours = (value: number) =>
  value.toLocaleString("fr-FR", { minimumFractionDigits: 1, maximumFractionDigits: 1 });
