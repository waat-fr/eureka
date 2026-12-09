import type { Qualification, UsageStatus } from "@/lib/usages/model";

/**
 * Where a dropped card goes. A card moves as it is dropped, with no reason
 * asked and no step to fill first: the board follows the work rather than
 * guard it. Only the exits ask which way out, since three statuses share them.
 */
export const EXIT = "exit";

export type MoveTarget = UsageStatus | typeof EXIT;

/** The statuses a case holds before its test. */
export const BEFORE_TEST: readonly UsageStatus[] = [
  "need",
  "reported",
  "qualifying",
  "in_development",
];

/** Whether qualification ended on going on with the case. */
export const goesOn = (q: Qualification) =>
  q.needDecision === "go" ||
  q.inPlaceDecision === "tracked" ||
  q.inPlaceDecision === "tracked_and_shared";

/** A case kept or recommended is looked at again a month later (U1.4). */
export const REVIEW_AFTER_DAYS = 30;
