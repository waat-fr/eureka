import { describe, expect, it } from "vitest";

import {
  executionsUrl,
  isApiSource,
  powershellCall,
  pythonCall,
} from "@/lib/usages/connection";

describe("the address an automation calls", () => {
  it("names the case by its code", () => {
    expect(executionsUrl("CU-2026-008", "https://api.example")).toBe(
      "https://api.example/api/v1/usages/CU-2026-008/executions",
    );
  });
});

describe("the call, ready to paste", () => {
  it("sends one run by default, the key in a bearer header", () => {
    const call = powershellCall("CU-2026-008");
    expect(call).toContain('Authorization = "Bearer $key"');
    expect(call).toContain(`'{"count":1}'`);
  });

  it("names the target when the key does not carry one", () => {
    expect(pythonCall("CU-2026-003", "ADV / CSM Tertiaire")).toContain(
      '"target_name": "ADV / CSM Tertiaire"',
    );
  });
});

describe("isApiSource", () => {
  it("reads both the old and the new wording of the run log", () => {
    expect(isApiSource("Journal d'exécution")).toBe(true);
    expect(isApiSource("Journal d'exécution (API)")).toBe(true);
    expect(isApiSource("Estimation revue tous les 3 mois")).toBe(false);
  });
});
