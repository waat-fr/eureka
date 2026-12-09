import { describe, expect, it } from "vitest";

import { DEMO_CASES } from "@/lib/usages/demo-cases";
import { EXIT, awaitsConfirmation, moveStep } from "@/lib/usages/moves";

const byId = (id: string) => DEMO_CASES.find((one) => one.id === id)!;

describe("moveStep", () => {
  it("asks for the end-of-test decision when a card leaves « En test »", () => {
    expect(moveStep(byId("CU-2027-008"), "kept")).toEqual({ kind: "end_test" });
  });

  it("holds a test back until the checkpoint is answered", () => {
    expect(moveStep(byId("CU-2027-012"), "testing")).toMatchObject({
      kind: "launch_test",
      ready: false,
    });
  });

  it("never tests a N0, which is kept straight away", () => {
    expect(moveStep(byId("CU-2027-011"), "testing").kind).toBe("refused");
    expect(moveStep(byId("CU-2027-011"), "kept")).toEqual({ kind: "reason" });
  });

  it("asks for the four conditions of diffusion to recommend a kept case", () => {
    expect(moveStep(byId("CU-2027-005"), "recommended")).toEqual({ kind: "recommend" });
  });

  it("starts a qualification straight away", () => {
    expect(moveStep(byId("CU-2027-014"), "qualifying")).toEqual({
      kind: "direct",
      reason: "Qualification commencée",
    });
  });

  it("moves a case into development once qualification says to go on", () => {
    const one = byId("CU-2027-012");
    const decided = {
      ...one,
      qualification: { ...one.qualification, needDecision: "go" as const },
    };
    expect(moveStep(decided, "in_development")).toMatchObject({ kind: "direct" });
    expect(moveStep(one, "in_development")).toEqual({ kind: "reason" });
  });

  it("asks for a level before a case is kept", () => {
    const unlevelled = { ...byId("CU-2027-014"), level: null };
    const step = moveStep(
      { ...unlevelled, qualification: { ...unlevelled.qualification, level: null } },
      "kept",
    );
    expect(step).toMatchObject({ kind: "refused" });
    expect(step.kind === "refused" && step.why).toMatch(/niveau/);
  });

  it("asks which way out when a card is dropped on the exits", () => {
    expect(moveStep(byId("CU-2027-014"), EXIT)).toEqual({ kind: "exit" });
  });
});

describe("awaitsConfirmation", () => {
  it("holds a card in its new column while its move only waits for a yes", () => {
    expect(awaitsConfirmation({ kind: "reason" })).toBe(true);
    expect(awaitsConfirmation({ kind: "end_test" })).toBe(true);
    expect(
      awaitsConfirmation({ kind: "launch_test", ready: true, missing: null }),
    ).toBe(true);
  });

  it("sends it back when the move cannot be made yet", () => {
    expect(awaitsConfirmation({ kind: "refused", why: "N0" })).toBe(false);
    expect(
      awaitsConfirmation({ kind: "launch_test", ready: false, missing: "Le niveau" }),
    ).toBe(false);
  });
});
