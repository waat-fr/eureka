import { describe, expect, it } from "vitest";

import { securityCategory } from "@/lib/usages/category";
import type { SecurityAnswers } from "@/lib/usages/model";

const quiet: SecurityAnswers = {
  destination: "internal",
  review: "always",
  correction: "easy",
  volume: "one",
  data: "green",
  commitment: "none",
};

describe("securityCategory", () => {
  it("reads a reviewed, internal, single result as assisted", () => {
    expect(securityCategory(quiet).category).toBe("A");
  });

  it("keeps a client deliverable reviewed every time in B", () => {
    // Pré-remplissage de BPU, relu par le commercial.
    const reading = securityCategory({
      ...quiet,
      destination: "client",
      commitment: "commitment",
    });
    expect(reading.category).toBe("B");
  });

  it("puts a write into a system of record in C, even reviewed", () => {
    expect(securityCategory({ ...quiet, destination: "system" }).category).toBe("C");
  });

  it("puts red data in C whatever else is said", () => {
    expect(securityCategory({ ...quiet, data: "red" }).category).toBe("C");
  });

  it("sends a client result nobody reads first to D", () => {
    const reading = securityCategory({
      ...quiet,
      destination: "client",
      review: "never",
    });
    expect(reading.category).toBe("D");
    expect(reading.because).toContain("Envoyé à un client sans relecture unitaire");
  });

  it("always puts a judgement on a person in D", () => {
    expect(securityCategory({ ...quiet, commitment: "person" }).category).toBe("D");
  });

  it("lets the highest situation win and says only why it won", () => {
    const reading = securityCategory({
      ...quiet,
      volume: "tens",
      destination: "system",
    });
    expect(reading.category).toBe("C");
    expect(reading.because).toEqual(["Écrit dans un système de référence"]);
  });

  it("presumes a review when only the three questions of the qualification are known", () => {
    expect(
      securityCategory(
        { destination: "client", data: "orange", commitment: "none" },
        true,
      ).category,
    ).toBe("B");
  });
});
