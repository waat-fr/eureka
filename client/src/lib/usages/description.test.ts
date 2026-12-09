import { describe, expect, it } from "vitest";

import { blocksOf } from "@/lib/usages/description";

describe("blocksOf", () => {
  it("reads a line closed by a colon as the heading of a part", () => {
    expect(blocksOf("Le problème :\nOn recopie les prix.")).toEqual([
      { kind: "heading", text: "Le problème" },
      { kind: "text", text: "On recopie les prix." },
    ]);
  });

  it("gathers the dashed lines into one list", () => {
    expect(blocksOf("Solutions envisagées :\n– un skill\n- un script")).toEqual([
      { kind: "heading", text: "Solutions envisagées" },
      { kind: "list", items: ["un skill", "un script"] },
    ]);
  });

  it("skips the blank lines between parts", () => {
    expect(blocksOf("Une phrase.\n\n\nUne autre.")).toEqual([
      { kind: "text", text: "Une phrase." },
      { kind: "text", text: "Une autre." },
    ]);
  });

  /** What a champion types in one go stays one paragraph. */
  it("leaves a plain description as it was written", () => {
    expect(blocksOf("On recopie les prix à la main.")).toEqual([
      { kind: "text", text: "On recopie les prix à la main." },
    ]);
  });
});
