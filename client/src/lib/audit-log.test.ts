import { describe, expect, it } from "vitest";

import type { AuditLogEntryResponse } from "@/lib/api/generated/model";
import { auditSentence, groupAuditByDay } from "@/lib/audit-log";

const entry = (overrides: Partial<AuditLogEntryResponse>): AuditLogEntryResponse => ({
  id: 1,
  at: "2027-05-17T08:00:00Z",
  action: "user.create",
  actor: { id: 1, display_name: "Super champion", initials: "SC" },
  target_user: null,
  field: null,
  usage_case: null,
  old_value: null,
  new_value: null,
  ...overrides,
});

describe("auditSentence", () => {
  it("says a role change with both ends, in the words the picker uses", () => {
    const sentence = auditSentence(
      entry({
        action: "user.role_change",
        target_user: { id: 2, display_name: "Champion Tertiaire", initials: "CT" },
        old_value: "GUEST",
        new_value: "TEAMMATE",
      }),
    );
    expect(sentence.action).toBe("a changé le rôle de Champion Tertiaire");
    expect(sentence.from).not.toBe("GUEST");
  });

  it("names a key by its masked part, never more", () => {
    expect(
      auditSentence(entry({ action: "api_key.create", new_value: "usg_ab12…" })).action,
    ).toBe("a créé la clé d'API usg_ab12…");
  });
});

describe("groupAuditByDay", () => {
  it("keeps the served order and cuts it into days", () => {
    const days = groupAuditByDay([
      entry({ id: 3, at: "2027-05-17T10:00:00Z" }),
      entry({ id: 2, at: "2027-05-17T08:00:00Z" }),
      entry({ id: 1, at: "2027-05-16T08:00:00Z" }),
    ]);
    expect(days.map((day) => day.entries.map((one) => one.id))).toEqual([[3, 2], [1]]);
  });
});

describe("the gestures on a case", () => {
  it("says the status change in the board's words", () => {
    const sentence = auditSentence(
      entry({
        action: "usage.status_change",
        old_value: "reported",
        new_value: "testing",
      }),
    );
    expect(sentence).toEqual({
      action: "a changé le statut",
      from: "Signalé",
      to: "En test",
    });
  });

  it("says the hours and the month a declaration was for", () => {
    expect(
      auditSentence(
        entry({ action: "usage.time_declare", field: "2026-12", new_value: "2.5" }),
      ).action,
    ).toBe("a déclaré 2,5 h de temps passé en décembre 2026");
  });
});
