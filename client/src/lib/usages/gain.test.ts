import { describe, expect, it } from "vitest";

import { expectedTargetGain, monthlyUses, targetGain } from "@/lib/usages/gain";
import type { Target } from "@/lib/usages/model";

const target = (overrides: Partial<Target> = {}): Target => ({
  name: "Chargés d'affaires",
  people: 8,
  frequency: 2,
  period: "day",
  perPerson: false,
  minutesBefore: 30,
  minutesAfter: 10,
  completionRate: 0.9,
  confidence: "estimated",
  expectedFrequency: 2,
  expectedMinutesSaved: 20,
  counter: null,
  ...overrides,
});

describe("monthlyUses", () => {
  it("counts a daily frequency over 21 working days", () => {
    expect(monthlyUses(target())).toBe(42);
  });

  it("multiplies by the people only when the frequency is per person", () => {
    expect(
      monthlyUses(target({ period: "week", frequency: 1, perPerson: true, people: 3 })),
    ).toBeCloseTo(12.99);
  });

  it("prefers this month's counter to the estimate", () => {
    expect(monthlyUses(target({ counter: 0 }))).toBe(0);
  });
});

describe("targetGain", () => {
  it("reads the worked example of the data dictionary", () => {
    // 42 uses × 20 min ÷ 60 × 90 % × 0,75 = 9,45 h
    expect(targetGain(target())).toBeCloseTo(9.45);
  });

  it("halves what was only declared", () => {
    expect(targetGain(target({ confidence: "declared" }))).toBeCloseTo(6.3);
  });

  it("gives nothing back when the tool is slower than the hand", () => {
    expect(targetGain(target({ minutesAfter: 40 }))).toBe(0);
  });
});

describe("expectedTargetGain", () => {
  it("applies the same formula to the values fixed at the qualification", () => {
    expect(
      expectedTargetGain(target({ expectedFrequency: 3, counter: 0 })),
    ).toBeCloseTo(14.175);
  });
});
