import { describe, expect, it } from "vitest";

import { SCREENS, bandsFor, screensFor } from "@/lib/navigation";

describe("screensFor", () => {
  it("shows a champion their sheets and nothing else", () => {
    expect(screensFor("TEAMMATE").map((screen) => screen.href)).toEqual([
      "/usages/cases",
    ]);
  });

  it("shows every screen to the super champion", () => {
    expect(screensFor("MANAGER")).toHaveLength(SCREENS.length);
  });
});

describe("bandsFor", () => {
  it("opens on the use cases, under no heading", () => {
    const first = bandsFor("MANAGER")[0];

    expect(first.band).toBe("usages");
    expect(first.label).toBeNull();
    expect(first.screens.map((screen) => screen.href)).toEqual([
      "/usages",
      "/usages/cases",
      "/usages/figures",
    ]);
  });

  it("names the platform band, which holds access, the journal and the keys", () => {
    const platform = bandsFor("ADMIN").find((band) => band.band === "platform");

    expect(platform?.label).toBe("Plateforme");
    expect(platform?.screens.map((screen) => screen.href)).toEqual([
      "/users",
      "/logs",
      "/api-keys",
    ]);
  });

  it("draws each band once", () => {
    const drawn = bandsFor("ADMIN").map((band) => band.band);

    expect(new Set(drawn).size).toBe(drawn.length);
  });
});
