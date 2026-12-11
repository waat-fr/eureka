import { describe, expect, it } from "vitest";

import {
  FREQUENCIES,
  answerOf,
  hoursFromEntry,
  quadrant,
  valueClass,
} from "@/lib/usages/qualification";

describe("valueClass", () => {
  it("leaves a case under 2 hours a month below the tracking threshold", () => {
    expect(valueClass(1.5)).toBe("below");
  });

  it("reads 2 to 20 hours as moderate and beyond as high", () => {
    expect(valueClass(2)).toBe("moderate");
    expect(valueClass(20)).toBe("moderate");
    expect(valueClass(21)).toBe("high");
  });

  it("says nothing while the value is not estimated", () => {
    expect(valueClass(null)).toBeNull();
  });
});

describe("quadrant", () => {
  it("sends a high value with a high effort to the committee", () => {
    expect(quadrant(60, "high", "ready")).toBe("Dossier projet dev pour le comité");
  });

  it("puts any need on hold when its data is not ready", () => {
    expect(quadrant(60, "low", "not_ready")).toMatch(/^En attente/);
  });

  it("waits for both value and effort", () => {
    expect(quadrant(12, null, "ready")).toBeNull();
  });
});

describe("hoursFromEntry", () => {
  it("multiplies the middle of each range", () => {
    // chaque jour (21) × 15 min à 1 h (30 min) × l'équipe (6) = 63 h
    expect(
      hoursFromEntry({
        origin: "",
        description: "",
        frequency: 1,
        duration: 2,
        who: 1,
        tools: [],
        sensitiveData: "no",
      }),
    ).toBe(63);
  });

  /** A sheet brought up second-hand does not know its ranges: nothing is guessed. */
  it("estimates nothing while a range is unanswered", () => {
    const entry = {
      origin: "",
      description: "",
      frequency: 1,
      duration: 2,
      who: null,
      tools: [],
      sensitiveData: "no" as const,
    };
    expect(hoursFromEntry(entry)).toBeNull();
  });
});

describe("answerOf", () => {
  it("reads an answer off its scale", () => {
    expect(answerOf(FREQUENCIES, 1)).toBe("chaque jour");
  });

  it("reads no answer as none, never as the first of the scale", () => {
    expect(answerOf(FREQUENCIES, null)).toBeNull();
    expect(answerOf(FREQUENCIES, undefined)).toBeNull();
  });
});
