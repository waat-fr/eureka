import { describe, expect, it } from "vitest";

import { caseCategory, isComplete, securityCategory } from "@/lib/usages/category";
import { DEMO_CASES } from "@/lib/usages/demo-cases";
import type { SecurityAnswers, UsageCase } from "@/lib/usages/model";

/** Allowed data, nobody judged, kept in the team, read every time, a few results. */
const quiet: Required<SecurityAnswers> = {
  dataAllowed: "yes",
  person: "no",
  destination: "team",
  review: "always",
  volume: "few",
  externalContent: "no",
};

const category = (answers: SecurityAnswers) => securityCategory(answers).category;

describe("securityCategory (S1.1 v1)", () => {
  it("reads everything else as A", () => {
    expect(category(quiet)).toBe("A");
  });

  it("holds a case in D at either gate", () => {
    expect(category({ ...quiet, dataAllowed: "no" })).toBe("D");
    expect(category({ ...quiet, person: "yes" })).toBe("D");
  });

  it("puts in D a result for a client, or a commitment, not read every time", () => {
    expect(category({ ...quiet, destination: "client", review: "sample" })).toBe("D");
    expect(category({ ...quiet, destination: "commitment", review: "never" })).toBe(
      "D",
    );
  });

  it("puts in D outside content acted on without reading each result", () => {
    expect(category({ ...quiet, externalContent: "yes", review: "sample" })).toBe("D");
  });

  it("puts in C a write into a tool of reference, even read every time", () => {
    expect(category({ ...quiet, destination: "system" })).toBe("C");
  });

  it("puts in C outside content acted on, read every time", () => {
    expect(category({ ...quiet, externalContent: "yes" })).toBe("C");
  });

  it("puts in C tens of results and more, not read every time", () => {
    expect(category({ ...quiet, volume: "many", review: "sample" })).toBe("C");
  });

  it("keeps in B a client result or a commitment read every time", () => {
    expect(category({ ...quiet, destination: "client" })).toBe("B");
    expect(category({ ...quiet, destination: "commitment" })).toBe("B");
  });

  it("keeps in B what stays with me or the team, not read every time", () => {
    expect(category({ ...quiet, destination: "user", review: "sample" })).toBe("B");
    expect(category({ ...quiet, review: "never" })).toBe("B");
  });

  it("keeps in B tens of results and more, read every time", () => {
    expect(category({ ...quiet, volume: "many" })).toBe("B");
  });

  it("lets the most exposed situation win and says only why it won", () => {
    const reading = securityCategory({
      ...quiet,
      destination: "system",
      person: "yes",
    });
    expect(reading.category).toBe("D");
    expect(reading.because).toEqual(["Évalue ou trie une personne"]);
  });
});

describe("caseCategory", () => {
  const withAnswers = (answers: SecurityAnswers, override = null): UsageCase => ({
    ...DEMO_CASES[0],
    checkpoint: { ...DEMO_CASES[0].checkpoint, answers, override },
  });

  it("reads no category while the grid is half answered", () => {
    expect(isComplete({ dataAllowed: "yes" })).toBe(false);
    expect(caseCategory(withAnswers({ dataAllowed: "yes" }))).toBeNull();
  });

  it("reads D as soon as a gate is closed, without waiting for the rest", () => {
    expect(caseCategory(withAnswers({ person: "yes" }))).toBe("D");
  });

  it("reads the category of a grid fully answered", () => {
    expect(caseCategory(withAnswers({ ...quiet, destination: "system" }))).toBe("C");
  });

  it("lets the super champion's correction win", () => {
    expect(
      caseCategory({
        ...withAnswers(quiet),
        checkpoint: { ...withAnswers(quiet).checkpoint, override: "B" },
      }),
    ).toBe("B");
  });
});
