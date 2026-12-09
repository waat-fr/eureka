import { describe, expect, it } from "vitest";

import { DEMO_CASES } from "@/lib/usages/demo-cases";
import type { Qualification, UsageCase } from "@/lib/usages/model";
import { EXIT } from "@/lib/usages/moves";
import { cardMark, dropOn, phaseOf } from "@/lib/usages/pipeline";

const base = DEMO_CASES[0];
const blank: Qualification = {
  risk: null,
  presumed: {},
  exists: null,
  hoursAtStake: null,
  effort: null,
  maturity: null,
  qualityStake: false,
  level: null,
  needDecision: null,
  inPlaceDecision: null,
  reusable: null,
  reason: "",
};
const filed = (
  overrides: Partial<UsageCase>,
  qualification: Partial<Qualification> = {},
): UsageCase => ({
  ...base,
  status: "need",
  kind: "need",
  ...overrides,
  qualification: { ...blank, ...qualification },
});

describe("phaseOf", () => {
  it("leaves a sheet nobody has qualified yet in « Remonté »", () => {
    expect(phaseOf(filed({}))).toBe("reported");
    expect(phaseOf(filed({ status: "reported", kind: "in_place" }))).toBe("reported");
  });

  it("puts a case in qualification as soon as its qualification is begun", () => {
    expect(phaseOf(filed({}, { effort: "low" }))).toBe("qualification");
    expect(phaseOf(filed({}, { reason: "À revoir avec le pôle" }))).toBe(
      "qualification",
    );
  });

  /** The waiting list is part of qualification: the case is re-rated, not done. */
  it("keeps a need on hold in qualification", () => {
    expect(phaseOf(filed({}, { needDecision: "waiting" }))).toBe("qualification");
  });

  it("sends a case to the checkpoint once qualification says to go on", () => {
    expect(phaseOf(filed({}, { needDecision: "go" }))).toBe("checkpoint");
    expect(
      phaseOf(
        filed({ status: "reported", kind: "in_place" }, { inPlaceDecision: "tracked" }),
      ),
    ).toBe("checkpoint");
  });

  it("counts a case kept for adoption alone as in place", () => {
    expect(
      phaseOf(
        filed(
          { status: "reported", kind: "in_place" },
          { inPlaceDecision: "adoption_only" },
        ),
      ),
    ).toBe("in_place");
  });

  it("reads the test, then what is kept or recommended, off the status", () => {
    expect(phaseOf(filed({ status: "testing" }, { needDecision: "go" }))).toBe("test");
    expect(phaseOf(filed({ status: "kept" }))).toBe("in_place");
    expect(phaseOf(filed({ status: "recommended" }))).toBe("in_place");
  });

  /** « Passé en projet » is no column any more: such a case has left the board. */
  it("lets every way out leave the board, a case handed to Engineering included", () => {
    for (const status of ["abandoned", "merged", "withdrawn", "project"] as const)
      expect(phaseOf(filed({ status }))).toBe("exit");
  });
});

describe("cardMark", () => {
  it("says which of kept and recommended a case in place is", () => {
    expect(cardMark(filed({ status: "kept" }))?.label).toBe("Gardé");
    expect(cardMark(filed({ status: "recommended" }))?.label).toBe("Recommandé");
  });

  it("marks a need on hold", () => {
    expect(cardMark(filed({}, { needDecision: "waiting" }))?.label).toBe("En attente");
  });

  it("adds nothing the column already says", () => {
    expect(cardMark(filed({}))).toBeNull();
    expect(cardMark(filed({ status: "testing" }))).toBeNull();
  });
});

describe("dropOn", () => {
  it("opens the qualification, where a case is qualified and sent on", () => {
    expect(dropOn(filed({}), "qualification")).toEqual({
      kind: "open",
      tab: "qualification",
    });
    expect(dropOn(filed({}, { effort: "low" }), "checkpoint")).toEqual({
      kind: "open",
      tab: "qualification",
    });
  });

  it("never sends a tested case back to the checkpoint", () => {
    expect(dropOn(filed({ status: "testing" }), "checkpoint")).toEqual({
      kind: "none",
    });
  });

  it("asks for the move the test, its end or a way out stands for", () => {
    const ready = filed({}, { needDecision: "go" });
    expect(dropOn(ready, "test")).toEqual({ kind: "move", to: "testing" });
    expect(dropOn(filed({ status: "testing" }), "in_place")).toEqual({
      kind: "move",
      to: "kept",
    });
    expect(dropOn(ready, "exit")).toEqual({ kind: "move", to: EXIT });
  });

  it("does nothing when the card stays in its phase, or goes back to « Remonté »", () => {
    expect(dropOn(filed({ status: "testing" }), "test")).toEqual({ kind: "none" });
    expect(dropOn(filed({}, { needDecision: "go" }), "reported")).toEqual({
      kind: "none",
    });
  });
});
