import { describe, expect, it } from "vitest";

import { DEMO_CASES } from "@/lib/usages/demo-cases";
import type { UsageCase } from "@/lib/usages/model";
import { nextDue, testProgress } from "@/lib/usages/schedule";

const TODAY = "2027-05-17";
const base = DEMO_CASES.find((one) => one.id === "CU-2027-008")!;
const variant = (overrides: Partial<UsageCase>): UsageCase => ({
  ...base,
  ...overrides,
});

describe("nextDue", () => {
  it("reads the end of the test while a case is in test", () => {
    expect(nextDue(base)).toEqual({ label: "Fin de test", date: "2027-05-31" });
  });

  it("names the point with Engineering once a case became a project", () => {
    expect(
      nextDue(variant({ status: "project", nextReview: "2027-06-04" }))?.label,
    ).toBe("Point Engineering");
  });

  it("waits for nothing once a case has left the board", () => {
    expect(
      nextDue(variant({ status: "abandoned", nextReview: "2027-01-01" })),
    ).toBeNull();
  });
});

describe("testProgress", () => {
  it("counts the days elapsed against the length of the test", () => {
    // Du 06/04 au 31/05 : 55 jours, dont 41 écoulés.
    expect(testProgress(base, TODAY)).toMatchObject({ elapsed: 41, total: 55 });
  });
});
