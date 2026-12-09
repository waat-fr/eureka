import type { AuditLogEntryResponse, Role } from "@/lib/api/generated/model";
import { parisDay } from "@/lib/instants";
import { roleLabel } from "@/lib/roles";
import { STATUSES, type UsageStatus } from "@/lib/usages/model";

/**
 * One line of the log, said in French.
 *
 * The server writes what happened in the vocabulary of the domain —
 * `user.role_change`, `api_key.revoke` — and never in the one the reader uses.
 * Turning the one into the other is the interface's business, and it happens
 * here rather than in the component so that every wording is under test.
 */

export interface AuditSentence {
  /** What was done, read straight after the name of who did it. */
  action: string;
  /** The before, when showing it says more than the action alone. */
  from?: string;
  /** The after, always alongside a `from`. */
  to?: string;
}

/** Nothing recorded on that side. */
const NOTHING = "—";

const roleWording = (raw: string | null) =>
  raw === null ? NOTHING : roleLabel(raw as Role);

/** « 2026-12 » → « décembre 2026 ». */
const monthWords = (month: string) =>
  `${new Intl.DateTimeFormat("fr-FR", { month: "long", timeZone: "UTC" }).format(new Date(`${month}-01T00:00:00Z`))} ${month.slice(0, 4)}`;

const statusWording = (raw: string | null) =>
  raw === null ? NOTHING : (STATUSES[raw as UsageStatus]?.label ?? raw);

/** The part of a case a change touched, read straight after « a modifié ». */
const USAGE_FIELDS: Record<string, string> = {
  name: "le nom",
  owner: "le propriétaire",
  level: "le niveau",
  champion_id: "le champion",
  qualification: "la qualification",
  checkpoint: "le point de passage",
  test: "le test",
  next_review: "la date de revue",
  possible_duplicate_of: "le doublon signalé",
};

/** One line of the log, said in French. */
export function auditSentence(entry: AuditLogEntryResponse): AuditSentence {
  const { old_value: before, new_value: after } = entry;
  const who = entry.target_user?.display_name ?? "quelqu'un";

  switch (entry.action) {
    case "user.create":
      return { action: "a rejoint l'outil" };
    case "user.role_change":
      return {
        action: `a changé le rôle de ${who}`,
        from: roleWording(before),
        to: roleWording(after),
      };
    case "user.deactivate":
      return { action: `a désactivé le compte de ${who}` };
    case "user.activate":
      return { action: `a réactivé le compte de ${who}` };
    case "user.identity_update":
      return { action: `a modifié la fiche de ${who}` };
    // A key is named by its masked public part — the only piece of it the
    // register holds, the secret having never been written anywhere.
    case "api_key.create":
      return { action: `a créé la clé d'API ${after ?? ""}`.trimEnd() };
    case "api_key.revoke":
      return { action: `a révoqué la clé d'API ${before ?? ""}`.trimEnd() };
    case "api_key.update":
      return {
        action: "a modifié une clé d'API",
        from: before ?? NOTHING,
        to: after ?? NOTHING,
      };
    case "usage.create":
      return { action: "a déposé une fiche" };
    case "usage.update":
      return { action: `a modifié ${USAGE_FIELDS[entry.field ?? ""] ?? "le cas"}` };
    case "usage.status_change":
      return {
        action: "a changé le statut",
        from: statusWording(before),
        to: statusWording(after),
      };
    case "usage.targets_update":
      return { action: "a modifié les cibles" };
    case "usage.time_declare":
      return {
        action: `a déclaré ${after?.replace(".", ",") ?? "du"} h de temps passé${entry.field ? ` en ${monthWords(entry.field)}` : ""}`,
      };
    // The share itself is read on « Chiffres IA », champion by champion.
    case "automation_share.answer":
      return { action: "a répondu à la question du mois" };
    default:
      return { action: "a effectué une action" };
  }
}

/** One day of the log, and the gestures made that day. */
export interface AuditDay {
  /** The day itself, in ISO form, so the caller decides how to spell it. */
  day: string;
  entries: AuditLogEntryResponse[];
}

/**
 * The log cut into days, in the order the server served it — most recent
 * first: a page that reordered what it was given would no longer stack onto
 * the next.
 */
export function groupAuditByDay(entries: AuditLogEntryResponse[]): AuditDay[] {
  const days: AuditDay[] = [];
  for (const entry of entries) {
    const day = parisDay(entry.at);
    const current = days.at(-1);
    if (current?.day === day) current.entries.push(entry);
    else days.push({ day, entries: [entry] });
  }
  return days;
}
