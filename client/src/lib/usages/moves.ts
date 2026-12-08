import { isComplete } from "@/lib/usages/category";
import type { UsageCase, UsageStatus } from "@/lib/usages/model";

/**
 * What dragging a card to a column asks for before the case may move.
 *
 * A status is the trace of a decision, so the board never moves a card on its
 * own: it opens the step the decision is taken in, and the case moves when
 * that step is done.
 */
export type MoveStep =
  | { kind: "launch_test"; ready: boolean; missing: string | null }
  | { kind: "end_test" }
  | { kind: "recommend" }
  | { kind: "project"; ready: boolean }
  | { kind: "exit" }
  | { kind: "reason" }
  | { kind: "refused"; why: string };

export const EXIT = "exit";
export type MoveTarget = UsageStatus | typeof EXIT;

export function moveStep(one: UsageCase, to: MoveTarget): MoveStep {
  const level = one.level ?? one.qualification.level;

  if (to === EXIT) return { kind: "exit" };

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
        why: "Un N3 passe par le comité, puis en « Passé en projet ».",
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

  if (to === "project") return { kind: "project", ready: level === "N3" };

  if (to === "recommended" && one.status === "kept") return { kind: "recommend" };

  if (
    (to === "kept" || to === "recommended") &&
    ["need", "reported"].includes(one.status) &&
    level !== "N0"
  )
    return {
      kind: "refused",
      why: "Un cas N1 ou N2 passe d'abord en test, avec un critère écrit avant.",
    };

  return { kind: "reason" };
}
