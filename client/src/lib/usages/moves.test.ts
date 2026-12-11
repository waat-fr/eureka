import { describe, expect, it } from "vitest";

import { DEMO_CASES } from "@/lib/usages/demo-cases";
import { goesOn } from "@/lib/usages/moves";

const aCase = () => DEMO_CASES[0];

describe("goesOn", () => {
  it("goes on with a need qualification says to go with", () => {
    const one = aCase();
    expect(goesOn({ ...one.qualification, needDecision: "go" })).toBe(true);
  });

  it("goes on with a case in place qualification keeps tracking", () => {
    const one = aCase();
    expect(goesOn({ ...one.qualification, inPlaceDecision: "tracked" })).toBe(true);
  });

  it("stops at a need left waiting", () => {
    const one = aCase();
    expect(
      goesOn({
        ...one.qualification,
        needDecision: "waiting",
        inPlaceDecision: null,
      }),
    ).toBe(false);
  });
});
