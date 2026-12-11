import type { UsageCase, UsageStatus } from "@/lib/usages/model";
import { BEFORE_TEST, EXIT, goesOn, type MoveTarget } from "@/lib/usages/moves";

/**
 * Where a case stands in the pipeline of U1.1 to U1.4: brought up, qualified,
 * developed, tested, in place.
 *
 * Each phase is a status the case is moved to, so a card dropped on a column
 * lands there and stays. « Gardé » and « Recommandé » share « En place », and
 * a case qualification keeps for adoption alone is in place too.
 */
export type Phase = "reported" | "qualification" | "development" | "test" | "in_place";

export const PHASES: readonly { id: Phase; label: string; dot: string }[] = [
  { id: "reported", label: "Remonté", dot: "bg-slate-400" },
  { id: "qualification", label: "Qualification", dot: "bg-[#6265EE]" },
  { id: "development", label: "En développement", dot: "bg-[#2533EC]" },
  { id: "test", label: "Test", dot: "bg-amber-500" },
  { id: "in_place", label: "En place", dot: "bg-[#2BE9A3]" },
];

/** The status a card dropped on a phase is moved to. */
const ENTERED_BY: Record<Phase, UsageStatus | null> = {
  reported: null,
  qualification: "qualifying",
  development: "in_development",
  test: "testing",
  in_place: "kept",
};

export function phaseOf(one: UsageCase): Phase | typeof EXIT {
  if (
    one.qualification.inPlaceDecision === "adoption_only" &&
    BEFORE_TEST.includes(one.status)
  )
    return "in_place";
  switch (one.status) {
    case "need":
    case "reported":
      return "reported";
    case "qualifying":
      return "qualification";
    case "in_development":
      return "development";
    case "testing":
      return "test";
    case "kept":
    case "recommended":
      return "in_place";
    default:
      return EXIT;
  }
}

/** What a card adds to its column: which way a case in place went, or a hold. */
export function cardMark(one: UsageCase): { label: string; dot: string } | null {
  if (one.status === "kept") return { label: "Gardé", dot: "bg-[#2BE9A3]" };
  if (one.status === "recommended")
    return { label: "Recommandé", dot: "bg-emerald-600" };
  if (one.qualification.needDecision === "waiting")
    return { label: "En attente", dot: "bg-slate-400" };
  return null;
}

/**
 * The move a card dropped on a phase asks for, or null when there is none: it
 * stays in its phase, or would go back to « Remonté ». `moveStep` says what
 * the move needs before it is made.
 */
export function dropOn(one: UsageCase, phase: Phase | typeof EXIT): MoveTarget | null {
  if (phaseOf(one) === phase) return null;
  return phase === EXIT ? EXIT : ENTERED_BY[phase];
}

/**
 * Where a saved qualification sends a case that has not reached its test:
 * into development when it says to go on, abandoned on a no, into
 * qualification while it waits. Null when the case is already there.
 */
export function statusAfterQualification(one: UsageCase): UsageStatus | null {
  if (!BEFORE_TEST.includes(one.status)) return null;
  const q = one.qualification;
  const next: UsageStatus = goesOn(q)
    ? "in_development"
    : q.needDecision === "no"
      ? "abandoned"
      : "qualifying";
  return next === one.status ? null : next;
}
