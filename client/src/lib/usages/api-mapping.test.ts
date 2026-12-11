import { describe, expect, it } from "vitest";

import type { UsageCaseResponse } from "@/lib/api/generated/model";
import { fromApi, qualificationToApi, targetToApi } from "@/lib/usages/api-mapping";
import { DEMO_CASES } from "@/lib/usages/demo-cases";

const served = {
  id: 8,
  code: "CU-2026-008",
  name: "Relevé de recharges en note de frais",
  kind: "need",
  pole: "support",
  status: "testing",
  level: "N2",
  champion_id: 10,
  champion: { id: 10, display_name: "Champion Support", initials: "CS" },
  owner: "Super champion",
  created_by_id: 10,
  created_by: { id: 10, display_name: "Champion Support", initials: "CS" },
  created_at: "2026-09-15T22:30:00Z",
  entry: {
    description: "Relever les recharges",
    frequency: 2,
    duration: 2,
    who: 1,
    tools: [],
    sensitive_data: "yes",
  },
  qualification: { hours_at_stake: 12, need_decision: "go", presumed: {} },
  checkpoint: {
    answers: {},
    measures: [],
    points: [],
    measure_source: "",
    owner: "",
    override: null,
    override_reason: "",
  },
  test: {
    start: "2026-10-21",
    end: "2026-12-15",
    criteria_met: [],
    recommend_checks: [],
  },
  targets: [
    {
      name: "Techniciens support",
      people: 4,
      frequency: 30,
      period: "month",
      per_person: false,
      minutes_before: 20,
      minutes_after: 2,
      completion_rate: 0.9,
      confidence: "measured",
      expected_frequency: 40,
      expected_minutes_saved: 18,
      counter: 28,
    },
  ],
  next_review: "2026-12-15",
  possible_duplicate_of: null,
  merged_into: null,
  interested: 0,
  history: [
    {
      at: "2026-09-15T22:30:00Z",
      status: "need",
      by: { id: 10, display_name: "Champion Support", initials: "CS" },
      reason: "",
    },
  ],
  executions_by_month: { "2026-12": 28 },
  time_spent_hours: 18,
  time_spent_by_month: { "2026-09": 18 },
} as unknown as UsageCaseResponse;

describe("fromApi", () => {
  it("names the case by its code, as every screen does", () => {
    expect(fromApi(served).id).toBe("CU-2026-008");
  });

  it("reads days on the Paris clock, not the API's", () => {
    // 22:30 UTC on the 15th is already the 16th in Paris.
    expect(fromApi(served).createdOn).toBe("2026-09-16");
    expect(fromApi(served).history[0]).toMatchObject({
      date: "2026-09-16",
      by: "Champion Support",
    });
  });

  it("renames the sheets and the targets field by field", () => {
    const read = fromApi(served);
    expect(read.qualification.hoursAtStake).toBe(12);
    expect(read.targets[0]).toMatchObject({
      minutesBefore: 20,
      counter: 28,
      perPerson: false,
    });
  });
});

describe("toward the API", () => {
  it("writes the sheets back in snake_case", () => {
    expect(qualificationToApi(DEMO_CASES[0].qualification)).toHaveProperty(
      "hours_at_stake",
      15,
    );
  });

  it("never sends a counter, which the execution log owns", () => {
    expect(targetToApi(DEMO_CASES[0].targets[0])).not.toHaveProperty("counter");
  });
});

describe("what the server leaves blank", () => {
  it("reads an answer filled with null as no answer", () => {
    const blank = {
      ...served,
      checkpoint: {
        ...served.checkpoint,
        answers: { destination: null, data_allowed: "yes" },
      },
    } as unknown as UsageCaseResponse;
    expect(fromApi(blank).checkpoint.answers).toEqual({ dataAllowed: "yes" });
  });

  it("counts zero, not the estimate, for a logged case silent this month", () => {
    const silent = {
      ...served,
      executions_by_month: { "2026-08": 20 },
      targets: [{ ...served.targets[0], counter: null }],
    } as unknown as UsageCaseResponse;
    expect(fromApi(silent).targets[0].counter).toBe(0);
  });
});
