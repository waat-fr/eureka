import { describe, expect, it } from "vitest";

import { DEMO_CASES } from "@/lib/usages/demo-cases";
import { EXIT, moveStep } from "@/lib/usages/moves";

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

  it("only lets a N3 become a project", () => {
    expect(moveStep(byId("CU-2027-013"), "project")).toEqual({
      kind: "project",
      ready: true,
    });
    expect(moveStep(byId("CU-2027-014"), "project")).toEqual({
      kind: "project",
      ready: false,
    });
  });

  it("asks which way out when a card is dropped on the exits", () => {
    expect(moveStep(byId("CU-2027-014"), EXIT)).toEqual({ kind: "exit" });
  });
});
