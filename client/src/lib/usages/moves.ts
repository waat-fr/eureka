import { isComplete } from "@/lib/usages/category";
import type { Qualification, UsageCase, UsageStatus } from "@/lib/usages/model";

/**
 * What dragging a card to a column asks for before the case may move.
 *
 * A status is the trace of a decision, so the board never moves a card on its
 * own: it opens the step the decision is taken in, and the case moves when
 * that step is done.
 */
export type MoveStep =
  | { kind: "direct"; reason: string }
  | { kind: "launch_test"; ready: boolean; missing: string | null }
  | { kind: "end_test" }
  | { kind: "recommend" }
  | { kind: "exit" }
  | { kind: "reason" }
  | { kind: "refused"; why: string };

export const EXIT = "exit";

/**
 * Whether a move only waits for the user's yes: its card then shows in its
 * new column while the step is open, and goes back if it is cancelled. A move
 * refused, or held back by what is missing, leaves the card where it was.
 */
export const awaitsConfirmation = (step: MoveStep) =>
  step.kind === "launch_test" ? step.ready : step.kind !== "refused";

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
export type MoveTarget = UsageStatus | typeof EXIT;

export function moveStep(one: UsageCase, to: MoveTarget): MoveStep {
  const level = one.level ?? one.qualification.level;

  if (to === EXIT) return { kind: "exit" };

  if (to === "qualifying") return { kind: "direct", reason: "Qualification commencée" };

  if (to === "in_development")
    return goesOn(one.qualification)
      ? {
          kind: "direct",
          reason: `Qualification : ${one.qualification.reason || "on y va"}`,
        }
      : { kind: "reason" };

  if (one.status === "testing" && ["kept", "recommended", "abandoned"].includes(to))
    return { kind: "end_test" };

  if (to === "testing") {
    if (level === "N0")
      return {
        kind: "refused",
        why: "Un N0 n'a pas de test formel : il passe directement en « Gardé ».",
      };
    if (level === "N3")
      return {
        kind: "refused",
        why: "Un N3 passe par le comité IA, puis chez Engineering : il ne se teste pas ici.",
      };
    if (!level)
      return {
        kind: "launch_test",
        ready: false,
        missing: "Fixer le niveau dans la qualification.",
      };
    if (!isComplete(one.checkpoint.answers))
      return {
        kind: "launch_test",
        ready: false,
        missing: "Répondre aux 6 questions du point de passage.",
      };
    return { kind: "launch_test", ready: true, missing: null };
  }

  if (to === "recommended" && one.status === "kept") return { kind: "recommend" };

  if ((to === "kept" || to === "recommended") && !level)
    return {
      kind: "refused",
      why: "Fixez d'abord le niveau dans la qualification : il dit si le cas passe en test.",
    };

  if (
    (to === "kept" || to === "recommended") &&
    BEFORE_TEST.includes(one.status) &&
    level !== "N0"
  )
    return {
      kind: "refused",
      why: "Un cas N1 ou N2 passe d'abord en test, avec un critère écrit avant.",
    };

  return { kind: "reason" };
}
