import { describe, expect, it } from "vitest";

import { DEMO_CASES } from "@/lib/usages/demo-cases";
import {
  crossTeamCases,
  deployedByPole,
  hoursGivenBack,
  leadTime,
  peopleReached,
  quarterOf,
  returnOnCost,
} from "@/lib/usages/figures";

describe("COMEX figures", () => {
  it("counts only kept and recommended cases in the hours given back (X1)", () => {
    // BPU 12,5 h + disjoncteur 5,1 h ; Hiveo, à zéro ce mois-ci, ne rend rien.
    expect(hoursGivenBack(DEMO_CASES)).toBeCloseTo(17.7, 1);
  });

  it("compares what was given back to what the programme and its cases cost (X2)", () => {
    const { ratio, cost } = returnOnCost([10, 10], DEMO_CASES, 420, 1000);
    expect(cost).toBeGreaterThan(2000);
    expect(ratio).toBeCloseTo((20 * 60) / cost);
  });

  it("spreads the deployed cases over the six poles (X3)", () => {
    const poles = deployedByPole(DEMO_CASES);
    expect(poles).toHaveLength(6);
    expect(poles.find((one) => one.pole === "operations")?.count).toBe(2);
  });

  it("keeps the largest target of each team, never a double count (X4)", () => {
    expect(peopleReached(DEMO_CASES).reduce((sum, one) => sum + one.people, 0)).toBe(
      16,
    );
  });

  it("finds the cases used by two teams at least (X5)", () => {
    expect(crossTeamCases(DEMO_CASES).map((one) => one.id)).toEqual(["CU-2027-003"]);
  });

  it("reads the lead time off the history, quarter by quarter (X6)", () => {
    expect(quarterOf("2027-05-17")).toBe("T2 2027");
    expect(leadTime(DEMO_CASES, "T2 2027")).toEqual({ median: null, count: 0 });
    expect(leadTime(DEMO_CASES, "T1 2027").count).toBe(4);
  });
});
