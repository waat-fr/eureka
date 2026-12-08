import { render, screen } from "@testing-library/react";
import { describe, expect, it } from "vitest";

import { AuditLogRow } from "./AuditLogRow";
import type { AuditLogEntryResponse } from "@/lib/api/generated/model";

const LIN = { id: 1, display_name: "Lin Chen", initials: "LC" };

function entry(over: Partial<AuditLogEntryResponse> = {}): AuditLogEntryResponse {
  return {
    id: 1,
    at: "2026-09-17T12:05:00Z",
    action: "user.create",
    actor: LIN,
    target_user: null,
    field: null,
    usage_case: null,
    old_value: null,
    new_value: null,
    ...over,
  };
}

function row(over: Partial<AuditLogEntryResponse> = {}) {
  render(
    <ul>
      <AuditLogRow entry={entry(over)} />
    </ul>,
  );
}

describe("AuditLogRow", () => {
  it("says who did what, and at what time", () => {
    row();

    expect(screen.getByText("Lin Chen")).toBeInTheDocument();
    expect(screen.getByText("a rejoint l'outil")).toBeInTheDocument();
    expect(screen.getByText("14:05")).toBeInTheDocument();
  });

  it("tells the hour on the Paris clock, not the one the API counted in", () => {
    row({ at: "2026-09-17T21:40:00Z" });

    expect(screen.getByText("23:40")).toBeInTheDocument();
  });

  it("shows both ends of a change", () => {
    row({
      action: "api_key.update",
      old_value: "Skill BPU",
      new_value: "Skill BPU Tertiaire",
    });

    expect(screen.getByText("a modifié une clé d'API")).toBeInTheDocument();
    expect(screen.getByText("Skill BPU")).toBeInTheDocument();
    expect(screen.getByText("Skill BPU Tertiaire")).toBeInTheDocument();
  });

  it("signs a gesture whose account was removed", () => {
    row({ actor: null });

    expect(screen.getByText("Compte supprimé")).toBeInTheDocument();
  });
});
