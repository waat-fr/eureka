import type { AuditAction } from "@/lib/api/generated/model";

/**
 * What a reader narrowed the register down to.
 *
 * The criteria are what make the register answerable: a gesture, a person,
 * a period.
 */
export interface AuditFilters {
  /** The gestures kept. Empty is every gesture, as an empty criterion is. */
  actions: AuditAction[];
  /** Whose gestures, by id. Empty is everyone's. */
  actorIds: string[];
  /** Days, both included. Empty is « since always » and « until now ». */
  fromDay: string;
  toDay: string;
}

export const NO_FILTER: AuditFilters = {
  actions: [],
  actorIds: [],
  fromDay: "",
  toDay: "",
};

export function hasAnyFilter(filters: AuditFilters): boolean {
  return (
    filters.actions.length > 0 ||
    filters.actorIds.length > 0 ||
    filters.fromDay !== "" ||
    filters.toDay !== ""
  );
}

/** One family of gestures, as the picker offers them. */
export interface ActionFamily {
  label: string;
  actions: { value: AuditAction; label: string }[];
}

export const ACTION_FAMILIES: ActionFamily[] = [
  {
    label: "Comptes",
    actions: [
      { value: "user.create", label: "Arrivée" },
      { value: "user.role_change", label: "Changement de rôle" },
      { value: "user.identity_update", label: "Fiche modifiée" },
      { value: "user.deactivate", label: "Désactivation" },
      { value: "user.activate", label: "Réactivation" },
    ],
  },
  {
    label: "Clés d'API",
    actions: [
      { value: "api_key.create", label: "Création" },
      { value: "api_key.update", label: "Modification" },
      { value: "api_key.revoke", label: "Révocation" },
    ],
  },
  {
    label: "Cas d'usage",
    actions: [
      { value: "usage.create", label: "Dépôt d'une fiche" },
      { value: "usage.update", label: "Modification" },
      { value: "usage.status_change", label: "Changement de statut" },
      { value: "usage.targets_update", label: "Cibles modifiées" },
      { value: "usage.time_declare", label: "Temps déclaré" },
    ],
  },
  {
    label: "Questionnaire",
    actions: [{ value: "automation_share.answer", label: "Réponse du mois" }],
  },
];

/** Every gesture the picker offers, families flattened. */
export function everyOfferedAction(): AuditAction[] {
  return ACTION_FAMILIES.flatMap((family) =>
    family.actions.map((action) => action.value),
  );
}
