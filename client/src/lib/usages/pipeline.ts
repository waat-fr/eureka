import type { Qualification, UsageCase } from "@/lib/usages/model";
import { EXIT, type MoveTarget } from "@/lib/usages/moves";

/**
 * Where a case stands in the pipeline of U1.1 to U1.4: brought up, qualified,
 * through the checkpoint, tested, in place.
 *
 * The board is read phase by phase rather than status by status: a status is
 * the trace of a decision, while a phase says what is being done on the case
 * now. Qualifying and the checkpoint change no status, so they are read off
 * what the sheet holds.
 */
export type Phase = "reported" | "qualification" | "checkpoint" | "test" | "in_place";

export const PHASES: readonly { id: Phase; label: string; dot: string }[] = [
  { id: "reported", label: "Remonté", dot: "bg-slate-400" },
  { id: "qualification", label: "Qualification", dot: "bg-[#6265EE]" },
  { id: "checkpoint", label: "Point de passage", dot: "bg-[#2533EC]" },
  { id: "test", label: "Test", dot: "bg-amber-500" },
  { id: "in_place", label: "En place", dot: "bg-[#2BE9A3]" },
];

const GOING_ON = new Set(["go", "tracked", "tracked_and_shared"]);

/** Whether the super champion has put anything into the qualification yet. */
function begun(q: Qualification): boolean {
  const { qualityStake, reason, presumed, ...answers } = q;
  return (
    qualityStake ||
    reason.trim() !== "" ||
    Object.values(presumed).some((answer) => answer) ||
    Object.values(answers).some((answer) => answer !== null)
  );
}

export function phaseOf(one: UsageCase): Phase | typeof EXIT {
  switch (one.status) {
    case "testing":
      return "test";
    case "kept":
    case "recommended":
      return "in_place";
    case "need":
    case "reported": {
      const q = one.qualification;
      const decision = q.needDecision ?? q.inPlaceDecision;
      if (decision === "adoption_only") return "in_place";
      if (decision && GOING_ON.has(decision)) return "checkpoint";
      return begun(q) ? "qualification" : "reported";
    }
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

export type Drop =
  | { kind: "none" }
  | { kind: "open"; tab: "qualification" }
  | { kind: "move"; to: MoveTarget };

/**
 * What dropping a card on a phase asks for. A case reaches the checkpoint by
 * the decision its qualification ends on, so both drops open the
 * qualification; the test, its end and the way out are decisions of their
 * own, so the drop asks for them (`moveStep` says what each needs).
 */
export function dropOn(one: UsageCase, phase: Phase | typeof EXIT): Drop {
  const from = phaseOf(one);
  if (from === phase) return { kind: "none" };
  switch (phase) {
    case "reported":
      return { kind: "none" };
    case "qualification":
      return { kind: "open", tab: "qualification" };
    case "checkpoint":
      return from === "reported" || from === "qualification"
        ? { kind: "open", tab: "qualification" }
        : { kind: "none" };
    case "test":
      return { kind: "move", to: "testing" };
    case "in_place":
      return { kind: "move", to: "kept" };
    default:
      return { kind: "move", to: EXIT };
  }
}
