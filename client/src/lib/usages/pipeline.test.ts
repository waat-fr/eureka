import { describe, expect, it } from "vitest";

import { DEMO_CASES } from "@/lib/usages/demo-cases";
import type { Qualification, UsageCase } from "@/lib/usages/model";
import { EXIT } from "@/lib/usages/moves";
import {
  cardMark,
  dropOn,
  phaseOf,
  statusAfterQualification,
} from "@/lib/usages/pipeline";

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
  it("reads each phase off the status the case was moved to", () => {
    expect(phaseOf(filed({}))).toBe("reported");
    expect(phaseOf(filed({ status: "reported", kind: "in_place" }))).toBe("reported");
    expect(phaseOf(filed({ status: "qualifying" }))).toBe("qualification");
    expect(phaseOf(filed({ status: "in_development" }))).toBe("development");
    expect(phaseOf(filed({ status: "testing" }))).toBe("test");
    expect(phaseOf(filed({ status: "kept" }))).toBe("in_place");
    expect(phaseOf(filed({ status: "recommended" }))).toBe("in_place");
  });

  it("counts a case kept for adoption alone as in place", () => {
    expect(
      phaseOf(
        filed(
          { status: "qualifying", kind: "in_place" },
          { inPlaceDecision: "adoption_only" },
        ),
      ),
    ).toBe("in_place");
  });

  /** « Passé en projet » is no column any more: such a case has left the board. */
  it("lets every way out leave the board, a case handed to Engineering included", () => {
    for (const status of ["abandoned", "merged", "withdrawn", "project"] as const)
      expect(phaseOf(filed({ status }))).toBe(EXIT);
  });
});

describe("cardMark", () => {
  it("says which of kept and recommended a case in place is", () => {
    expect(cardMark(filed({ status: "kept" }))?.label).toBe("Gardé");
    expect(cardMark(filed({ status: "recommended" }))?.label).toBe("Recommandé");
  });

  it("marks a need on hold", () => {
    expect(
      cardMark(filed({ status: "qualifying" }, { needDecision: "waiting" }))?.label,
    ).toBe("En attente");
  });

  it("adds nothing the column already says", () => {
    expect(cardMark(filed({}))).toBeNull();
    expect(cardMark(filed({ status: "testing" }))).toBeNull();
  });
});

describe("dropOn", () => {
  it("asks for the status each phase stands for", () => {
    const one = filed({});
    expect(dropOn(one, "qualification")).toBe("qualifying");
    expect(dropOn(one, "development")).toBe("in_development");
    expect(dropOn(one, "test")).toBe("testing");
    expect(dropOn(filed({ status: "testing" }), "in_place")).toBe("kept");
    expect(dropOn(one, EXIT)).toBe(EXIT);
  });

  it("does nothing when the card stays in its phase, or goes back to « Remonté »", () => {
    expect(dropOn(filed({ status: "testing" }), "test")).toBeNull();
    expect(dropOn(filed({ status: "qualifying" }), "reported")).toBeNull();
  });
});

describe("statusAfterQualification", () => {
  it("sends a case qualification says to go on with into development", () => {
    const need = filed({ status: "qualifying" }, { needDecision: "go" });
    expect(statusAfterQualification(need)).toBe("in_development");
    const inPlace = filed(
      { status: "reported", kind: "in_place" },
      { inPlaceDecision: "tracked_and_shared" },
    );
    expect(statusAfterQualification(inPlace)).toBe("in_development");
  });

  it("keeps a case on hold, or kept for adoption alone, in qualification", () => {
    expect(statusAfterQualification(filed({}, { needDecision: "waiting" }))).toBe(
      "qualifying",
    );
    expect(
      statusAfterQualification(
        filed({ status: "qualifying" }, { needDecision: "waiting" }),
      ),
    ).toBeNull();
  });

  it("abandons a need qualification says no to", () => {
    expect(statusAfterQualification(filed({}, { needDecision: "no" }))).toBe(
      "abandoned",
    );
  });

  /** A case already further on is not sent back by a new reading of its qualification. */
  it("leaves a case already past qualification where it is", () => {
    expect(
      statusAfterQualification(filed({ status: "testing" }, { needDecision: "go" })),
    ).toBeNull();
  });
});
